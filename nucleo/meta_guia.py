# meta_guia.py (Versión Final con Lógica de Progreso)

import logging
import pickle
import os

class MetaGuia:
    def __init__(self, umbral_estancamiento=3):
        self.historial_rendimiento = {}
        self.umbral_estancamiento = umbral_estancamiento
        self.leccion_ciclo_anterior = None # Rastrear la lección del ciclo anterior
        logging.info(f"[MetaGuia] Inicializado con un umbral de estancamiento de {umbral_estancamiento} ciclos.")

    def registrar_ciclo(self, ciclo_global: int, leccion_id: str, metrica_nombre: str, mejor_puntuacion_ciclo: float):
        if leccion_id not in self.historial_rendimiento:
            self.historial_rendimiento[leccion_id] = {"rendimientos": [], "metrica": metrica_nombre}
        
        self.historial_rendimiento[leccion_id]["rendimientos"].append(mejor_puntuacion_ciclo)
        logging.info(f"[MetaGuia] Ciclo {ciclo_global} registrado para '{leccion_id}' con mejor puntuación: {mejor_puntuacion_ciclo}")

    def analizar_progreso_global(self, leccion_id_actual: str, metrica_actual: str, metadatos_ciclo: dict) -> dict | None:
        # --- Lógica de estancamiento basada en rendimiento ---
        if self.leccion_ciclo_anterior != leccion_id_actual:
            logging.info(f"[MetaGuia] Progreso detectado: Se ha avanzado a una nueva lección ('{self.leccion_ciclo_anterior}' -> '{leccion_id_actual}'). No se analizará estancamiento.")
            self.leccion_ciclo_anterior = leccion_id_actual
            return None
        
        self.leccion_ciclo_anterior = leccion_id_actual
        historial_leccion = self.historial_rendimiento.get(leccion_id_actual, [])
        
        if len(historial_leccion) < self.umbral_estancamiento:
            logging.info(f"[MetaGuia] No hay suficientes datos ({len(historial_leccion)}/{self.umbral_estancamiento}) para analizar estancamiento en '{leccion_id_actual}'.")
        else:
            ultimos_rendimientos = historial_leccion[-self.umbral_estancamiento:]
            
            # --- INICIO DE LA CORRECCIÓN ---
            # Actualizamos la lista de métricas donde "menor es mejor"
            is_higher_better = metrica_actual not in ["tiempo_ms", "delta_vs_campeon"]
            # --- FIN DE LA CORRECCIÓN ---

            estancamiento_detectado = False
            # Filtrar valores no numéricos antes de min/max para evitar errores
            rendimientos_validos = [r for r in ultimos_rendimientos if isinstance(r, (int, float))]

            if rendimientos_validos:
                if is_higher_better:
                    # Si el valor máximo de los últimos rendimientos no es mejor que el primero, hay estancamiento
                    if max(rendimientos_validos) <= rendimientos_validos[0]:
                        estancamiento_detectado = True
                else: # Menor es mejor
                    # Si el valor mínimo de los últimos rendimientos no es mejor que el primero, hay estancamiento
                    if min(rendimientos_validos) >= rendimientos_validos[0]:
                        estancamiento_detectado = True
            
            if estancamiento_detectado:
                logging.critical(f"[MetaGuia] ¡META-FALLO DETECTADO: ESTANCAMIENTO DE RENDIMIENTO en la lección '{leccion_id_actual}'!")
                diagnostico = (
                    f"El sistema no ha logrado una mejora significativa en la lección '{leccion_id_actual}' "
                    f"durante los últimos {self.umbral_estancamiento} ciclos. "
                    f"Historial de rendimiento: {ultimos_rendimientos}. "
                    f"La métrica '{metrica_actual}' no progresa."
                )
                return {
                    "tipo_fallo": "META_FALLO_ESTANCAMIENTO_RENDIMIENTO",
                    "diagnostico": diagnostico,
                    "datos_evidencia": {
                        "leccion_id": leccion_id_actual,
                        "historial_reciente": ultimos_rendimientos,
                        "metrica_observada": metrica_actual,
                        "metadatos_ultimo_ciclo": metadatos_ciclo
                    }
                }

        # --- Análisis de Metadatos del Proceso (sin cambios) ---
        intentos = metadatos_ciclo.get("intentos_totales", 1)
        rechazos = metadatos_ciclo.get("mejoras_rechazadas_regresion", 0)
        
        if intentos > 2 and (rechazos / intentos) >= 0.6:
            logging.critical(f"[MetaGuia] ¡META-FALLO DETECTADO: RECHAZO DE REGRESIÓN CRÓNICO!")
            diagnostico = (
                f"En el último ciclo, el {rechazos/intentos:.0%} de las mejoras propuestas ({rechazos}/{intentos}) "
                f"fueron rechazadas por la suite de regresión. El problema no es la falta de ideas, "
                f"sino la falta de robustez en las soluciones generadas. El prompt del LLM podría necesitar "
                f"enfatizar más la importancia de no romper funcionalidades pasadas."
            )
            return {
                "tipo_fallo": "META_FALLO_RECHAZO_REGRESION_CRONICO",
                "diagnostico": diagnostico,
                "datos_evidencia": {
                    "leccion_id": leccion_id_actual,
                    "metadatos_ultimo_ciclo": metadatos_ciclo
                }
            }
            
        logging.info(f"[MetaGuia] El progreso en la lección '{leccion_id_actual}' es satisfactorio.")
        return None

    def guardar_estado(self, ruta_archivo="meta_guia_estado.pkl"):
        """Guarda el estado completo del MetaGuia en un archivo."""
        try:
            # La estructura de historial_rendimiento ahora es más rica
            estado_a_guardar = {
                "historial_rendimiento": self.historial_rendimiento,
                "leccion_ciclo_anterior": self.leccion_ciclo_anterior
            }
            with open(ruta_archivo, 'wb') as f:
                pickle.dump(estado_a_guardar, f)
            logging.info(f"[MetaGuia] Estado guardado en '{ruta_archivo}'.")
        except Exception as e:
            logging.error(f"[MetaGuia] No se pudo guardar el estado: {e}", exc_info=True)

    def cargar_estado(self, ruta_archivo="meta_guia_estado.pkl"):
        """Carga el estado completo del MetaGuia desde un archivo."""
        if os.path.exists(ruta_archivo):
            try:
                with open(ruta_archivo, 'rb') as f:
                    data = pickle.load(f)
                
                if not isinstance(data, dict):
                    logging.warning(f"[MetaGuia] Archivo de estado '{ruta_archivo}' corrupto. Reiniciando estado.")
                    self.historial_rendimiento = {}
                    self.leccion_ciclo_anterior = None
                    return

                # Cargar y validar el historial de rendimiento
                historial_cargado = data.get("historial_rendimiento", {})
                historial_validado = {}
                if isinstance(historial_cargado, dict):
                    for key, value in historial_cargado.items():
                        if isinstance(key, str) and isinstance(value, list):
                            historial_validado[key] = [item for item in value if isinstance(item, (int, float))]
                self.historial_rendimiento = historial_validado
                
                # Cargar la lección del ciclo anterior
                self.leccion_ciclo_anterior = data.get("leccion_ciclo_anterior", None)
                
                logging.info(f"[MetaGuia] Estado cargado y validado desde '{ruta_archivo}'. {len(self.historial_rendimiento)} lecciones en historial.")

            except Exception as e:
                logging.error(f"[MetaGuia] No se pudo cargar o validar el estado: {e}. Reiniciando estado.", exc_info=True)
                self.historial_rendimiento = {}
                self.leccion_ciclo_anterior = None