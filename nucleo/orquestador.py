import time
import logging
import sys
import os
import json
import random
import importlib
from typing import Optional

# --- IMPORTACIONES DEL NÚCLEO ---
from nucleo.interfaz_dominio import DominioCartucho, ResultadoEvaluacion
from nucleo.maestro import Maestro
from nucleo.llm.generador import GeneradorCodigoLLM
from nucleo.meta_guia import MetaGuia
from nucleo.aplicador_parches import AplicadorDeParches
from nucleo.utilidades.logging_config import setup_logging
from nucleo.utilidades.recarga import recargar_modulos_nucleo
from data_factory.recolector import DataFactory

class Orquestador:
    # Configuración de Paciencia y Ciclos
    MAX_INTENTOS_LOCALES = 5
    FRECUENCIA_CONSOLIDACION = 5

    def __init__(self, nombre_dominio: str, modo_dry_run: bool = False):
        # 1. Configuración Inicial
        setup_logging()
        self.logger = logging.getLogger('orquestador')
        self.nombre_dominio_objetivo = nombre_dominio
        self.modo_dry_run = modo_dry_run
        
        # Configuración de Snapshots (Auditoría de Código + Resultados)
        self.snapshot_dir = "logs/snapshots"
        os.makedirs(self.snapshot_dir, exist_ok=True)
        
        if self.modo_dry_run:
            self.logger.warning("--- MODO DRY RUN ACTIVADO: PRUEBAS RÁPIDAS ---")
            os.environ["RSI_DRY_RUN"] = "1"
        else:
            self.logger.info(f"--- INICIANDO ORQUESTADOR OUROBOROS (MODO PESADILLA) PARA: {nombre_dominio} ---")

        # 2. Cargar el Cartucho de Dominio Dinámicamente
        self.dominio = self._cargar_cartucho(nombre_dominio)
        if not self.dominio:
            self.logger.critical("No se pudo cargar el dominio. Abortando.")
            sys.exit(1)

        # 3. Inicializar Componentes Cognitivos
        self._inicializar_componentes()
        
        # 4. Componentes de Infraestructura (Persistentes)
        self.aplicador = AplicadorDeParches()
        self.data_factory = DataFactory()

        # Estado del Bucle Global
        self.ciclo_global = 0
        
        # Estado del Bucle Local (Paciencia y Telemetría)
        self.leccion_actual_id = None
        self.intentos_leccion_actual = 0
        self.rechazos_regresion_actuales = 0 
        self.feedback_ultimo_ciclo = "Inicio del proceso. No hay intentos previos."
        self.codigo_ultimo_intento = None # <--- NUEVO ESTADO
        
        # Limpieza inicial por si hubo un crash previo
        self._limpiar_temporales()

    def _inicializar_componentes(self):
        """Instancia o re-instancia los componentes tras una recarga."""
        self.logger.info("[Orquestador] Inicializando componentes cognitivos...")
        self.llm = GeneradorCodigoLLM()
        self.maestro = Maestro(self.dominio)
        self.meta_guia = MetaGuia()
        self.meta_guia.cargar_estado()

    
    def _cargar_cartucho(self, nombre_carpeta: str) -> Optional[DominioCartucho]:
        """Importa dinámicamente el módulo del dominio y devuelve la instancia."""
        try:
            ruta_import = f"dominios.{nombre_carpeta}"
            self.logger.info(f"[Orquestador] Importando cartucho: {ruta_import}")
            
            if ruta_import in sys.modules:
                modulo = importlib.reload(sys.modules[ruta_import])
            else:
                modulo = importlib.import_module(ruta_import)
            
            for nombre_attr in dir(modulo):
                attr = getattr(modulo, nombre_attr)
                # CORRECCIÓN: Usar Duck Typing en lugar de issubclass estricto
                # para evitar problemas de recarga de módulos.
                if isinstance(attr, type) and hasattr(attr, 'evaluar_codigo') and hasattr(attr, 'obtener_nombre'):
                    # Verificación extra para no instanciar la clase base abstracta si se importó
                    if nombre_attr != "DominioCartucho":
                        self.logger.info(f"[Orquestador] Cartucho encontrado: {nombre_attr}")
                        return attr() 
            
            self.logger.error(f"[Orquestador] No se encontró clase compatible en {ruta_import}")
            return None
        except Exception as e:
            self.logger.critical(f"[Orquestador] Error fatal cargando cartucho: {e}", exc_info=True)
            return None

  

    def _limpiar_temporales(self):
        """Elimina archivos temporales generados durante el proceso."""
        self.logger.info("[Orquestador] Realizando limpieza de archivos temporales...")
        
        # 1. Archivos del Dominio (Candidatos)
        if hasattr(self.dominio, 'base_path'):
            candidato = os.path.join(self.dominio.base_path, "algoritmo_candidato.py")
            if os.path.exists(candidato):
                try:
                    os.remove(candidato)
                    self.logger.debug(f"  -> Eliminado: {candidato}")
                except Exception as e:
                    self.logger.warning(f"  -> No se pudo eliminar {candidato}: {e}")

        # 2. Archivos de Backup del Aplicador (.bak)
        root_dir = os.getcwd()
        for root, dirs, files in os.walk(root_dir):
            if ".git" in root or "__pycache__" in root or "venv" in root:
                continue
            for file in files:
                if file.endswith(".bak"):
                    path = os.path.join(root, file)
                    try:
                        os.remove(path)
                        self.logger.debug(f"  -> Eliminado backup: {path}")
                    except Exception as e:
                        self.logger.warning(f"  -> No se pudo eliminar backup {path}: {e}")

    def _guardar_snapshot(self, codigo: str, estrategia: str, resultado: ResultadoEvaluacion):
        """
        Guarda el código generado Y los resultados de su ejecución para auditoría.
        """
        timestamp = time.strftime("%H%M%S")
        # Marcamos en el nombre si fue valido o fallo
        estado = "OK" if resultado.es_valido and not resultado.error else "FAIL"
        filename = f"ciclo_{self.ciclo_global}_{estrategia}_{estado}_{timestamp}.py"
        path = os.path.join(self.snapshot_dir, filename)
        
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(f"# CICLO: {self.ciclo_global} | ESTRATEGIA: {estrategia}\n")
                f.write(f"# CONTEXTO PREVIO: {self.feedback_ultimo_ciclo[:200]}...\n\n")
                
                f.write(codigo)
                
                f.write("\n\n" + "#" * 50 + "\n")
                f.write("# --- REPORTE DE EJECUCIÓN (OUROBOROS) ---\n")
                f.write(f"# ES VALIDO: {resultado.es_valido}\n")
                f.write(f"# RENDIMIENTO: {resultado.rendimiento}\n")
                f.write(f"# METRICA: {resultado.metrica_principal}\n")
                if resultado.error:
                    f.write(f"# ERROR: {resultado.error}\n")
                f.write(f"# METADATOS: {json.dumps(resultado.metadata, default=str)}\n")
                f.write("#" * 50 + "\n")
            
            self.logger.info(f"[Orquestador] Snapshot guardado: {filename}")
            
        except Exception as e:
            self.logger.error(f"No se pudo guardar snapshot: {e}")

    def ejecutar_bucle_infinito(self):
        """El Loop Principal de Auto-Mejora."""
        self.logger.info(">>> SISTEMA ONLINE. INICIANDO BUCLE DE APRENDIZAJE <<<")
        
        # Log inicial en resumen
        logging.getLogger('resumen').info(f"🚀 INICIO DE SESIÓN: {self.nombre_dominio_objetivo}")

        try:
            while True:
                # --- CONDICIÓN DE VICTORIA ---
                if self.maestro.ha_terminado_curriculo():
                    msg = "¡VICTORIA! EL SISTEMA HA COMPLETADO TODO EL CURRÍCULO."
                    self.logger.info(msg)
                    logging.getLogger('resumen').info(f"🎉🎉🎉 {msg} 🎉🎉🎉")
                    
                    self.maestro.consolidar_aprendizaje(self.llm)
                    self.maestro.malla_conocimiento.guardar_memoria()
                    self.meta_guia.guardar_estado()
                    sys.exit(0)
                # -----------------------------

                self.ciclo_global += 1
                
                # Gestión de Consolidación Periódica
                if self.ciclo_global % self.FRECUENCIA_CONSOLIDACION == 0:
                    self.maestro.consolidar_aprendizaje(self.llm)

                reinicio_solicitado = self._ejecutar_ciclo()
                
                if reinicio_solicitado:
                    self.logger.info("[Orquestador] Reiniciando ciclo inmediatamente tras auto-reparación.")
                    continue
                
                if self.modo_dry_run and self.ciclo_global >= 1:
                    self.logger.info("[Orquestador] Dry Run completado con éxito. Saliendo.")
                    sys.exit(0)

                time.sleep(5) 

        except KeyboardInterrupt:
            self.logger.info("\n[Orquestador] Señal de parada recibida. Guardando estado y saliendo...")
            logging.getLogger('resumen').info("🛑 SESIÓN DETENIDA POR USUARIO.")
            self.maestro.malla_conocimiento.guardar_memoria()
            self.meta_guia.guardar_estado()
            sys.exit(0)
        except Exception as e:
            self.logger.critical(f"[Orquestador] CRASH NO CONTROLADO: {e}", exc_info=True)
            logging.getLogger('resumen').critical(f"☠️ CRASH DEL SISTEMA: {e}")
            sys.exit(1)
        finally:
            # Limpieza final siempre, pase lo que pase
            self._limpiar_temporales()

    def _ejecutar_ciclo(self) -> bool:
        """Retorna True si se requiere un reinicio inmediato (hot reload)."""
        
        # 1. GESTIÓN DE ESTADO LOCAL (PACIENCIA)
        leccion_obj = self.maestro.obtener_leccion_actual()
        leccion_id_actual = leccion_obj["leccion_id"]

        if leccion_id_actual != self.leccion_actual_id:
            self.logger.info(f"[Orquestador] Nueva lección detectada: {leccion_id_actual}. Reseteando paciencia.")
            
            # --- CONSOLIDACIÓN JUST-IN-TIME ---
            if self.leccion_actual_id is not None: # No hacerlo en el primer arranque
                self.logger.info("[Orquestador] ¡Nivel superado! Forzando consolidación de aprendizaje inmediata.")
                self.maestro.consolidar_aprendizaje(self.llm)
            # ----------------------------------

            self.leccion_actual_id = leccion_id_actual
            self.intentos_leccion_actual = 0
            self.rechazos_regresion_actuales = 0
        
        # --- PROTOCOLO DE CRISIS (LÍMITE DE PACIENCIA) ---
        if self.intentos_leccion_actual >= self.MAX_INTENTOS_LOCALES:
            self.logger.warning(f"[Orquestador] Límite de paciencia ({self.MAX_INTENTOS_LOCALES}) excedido en '{leccion_id_actual}'.")
            self.logger.warning("[Orquestador] ACTIVANDO PROTOCOLO DE CRISIS: Reiniciando contexto y forzando estrategia nueva.")
            
            self.feedback_ultimo_ciclo = "Protocolo de Crisis activado. El enfoque anterior no funcionó tras múltiples intentos. Empieza de nuevo con una estrategia radicalmente diferente y más robusta."
            self.intentos_leccion_actual = 0 
        # -------------------------------------------------

        self.intentos_leccion_actual += 1
        self.logger.info(f"\n=== CICLO GLOBAL #{self.ciclo_global} | Lección: {leccion_id_actual} (Intento {self.intentos_leccion_actual}/{self.MAX_INTENTOS_LOCALES}) ===")
        
        # 2. PREPARACIÓN DEL CONTEXTO
        codigo_actual = self.maestro.obtener_mejor_codigo_actual()
        rutas_contexto = self.dominio.obtener_archivos_contexto()
        
        # --- CAPTURA DE CONTEXTO TÉCNICO PARA DATAFACTORY ---
        from nucleo.llm.contexto_utils import generar_contexto_string
        contexto_full_str = generar_contexto_string(rutas_contexto)
        # ----------------------------------------------------
        
        # Inyección de configuración Dry Run si aplica
        if self.modo_dry_run:
            leccion_obj["dry_run"] = True
            leccion_obj["configuracion_entorno"] = {"array_type": "integers", "array_size": 10, "rango_numeros": [0, 100]}

        config_dominio = {
            "nombre": self.dominio.obtener_nombre(),
            "descripcion": self.dominio.obtener_configuracion_tarea().get("descripcion_general", "Optimizar algoritmo"),
            "leccion": leccion_obj
        }

        # 3. SELECCIÓN DE ESTRATEGIA EVOLUTIVA
        prob_crossover = 0.25
        prob_mutacion = 0.25
        
        if self.intentos_leccion_actual > 3:
            self.logger.warning("[Orquestador] Frustración alta. Aumentando probabilidad de Mutación.")
            prob_mutacion = 0.50
            prob_crossover = 0.10

        dado = random.random()
        nuevo_codigo = None
        razonamiento = None
        tipo_estrategia = "ESTANDAR"
        consejos_usados = [] 

        if dado < prob_crossover: 
            padres = self.maestro.seleccionar_padres_para_crossover()
            if padres:
                self.logger.info(f"[Orquestador] Estrategia: CROSSOVER entre {os.path.basename(padres[0])} y {os.path.basename(padres[1])}")
                try:
                    with open(padres[0], 'r', encoding='utf-8') as f: p1 = f.read()
                    with open(padres[1], 'r', encoding='utf-8') as f: p2 = f.read()
                    nuevo_codigo, razonamiento = self.llm.generar_crossover(config_dominio["nombre"], p1, p2)
                    tipo_estrategia = "CROSSOVER"
                except Exception as e:
                    self.logger.error(f"[Orquestador] Fallo leyendo padres: {e}")

        elif dado < (prob_crossover + prob_mutacion): 
            self.logger.info("[Orquestador] Estrategia: MUTACIÓN")
            nuevo_codigo, razonamiento = self.llm.generar_mutacion(codigo_actual, self.feedback_ultimo_ciclo)
            tipo_estrategia = "MUTACION"

        if not nuevo_codigo: 
            self.logger.info("[Orquestador] Estrategia: MEJORA ESTÁNDAR")
            consejos_usados = self.maestro.obtener_consejos_estrategicos(self.feedback_ultimo_ciclo)
            nuevo_codigo, razonamiento = self.llm.generar_solucion(
                dominio_config=config_dominio,
                archivos_contexto=rutas_contexto,
                feedback=self.feedback_ultimo_ciclo,
                consejos=consejos_usados,
                codigo_referencia=self.codigo_ultimo_intento 
            )

        if not nuevo_codigo:
            self.logger.warning("[Orquestador] El LLM no generó código válido. Saltando ciclo.")
            return False

        # 4. FASE DE EVALUACIÓN
        self.logger.info("[Orquestador] Evaluando candidato...")
        resultado: ResultadoEvaluacion = self.maestro.evaluar_y_gestionar(nuevo_codigo, razonamiento)

        # --- SNAPSHOT: AUDITORÍA VISUAL CON RESULTADOS ---
        # Lo guardamos DESPUÉS de evaluar para incluir los resultados
        self._guardar_snapshot(nuevo_codigo, tipo_estrategia, resultado)
        # -------------------------------------------------

        # 5. PROCESAMIENTO DE RESULTADOS Y CASTIGO
        self._procesar_resultado(resultado, codigo_actual, nuevo_codigo, razonamiento, tipo_estrategia, consejos_usados, contexto_full_str)

        # 6. META-COGNICIÓN Y AUTO-REPARACIÓN
        return self._verificar_salud_sistema(resultado)


    def _procesar_resultado(self, resultado: ResultadoEvaluacion, codigo_anterior: str, codigo_nuevo: str, razonamiento: str, estrategia: str, consejos_usados: list, contexto_tecnico: str):
        metrica_fmt = f"{resultado.rendimiento:.4f} {resultado.metrica_principal}"
        
        # --- MEMORIA DE CORTO PLAZO ---
        # Guardamos el código generado en este ciclo para que, si falló,
        # el siguiente ciclo (Estrategia Estándar) pueda verlo como referencia.
        self.codigo_ultimo_intento = codigo_nuevo
        # ------------------------------

        if resultado.es_valido and not resultado.error:
            self.logger.info(f"[Orquestador] ÉXITO TÉCNICO ({estrategia}). Rendimiento: {metrica_fmt}")
            
            self.data_factory.registrar_experiencia(
                dominio=self.dominio.obtener_nombre(),
                instruccion=f"Estrategia: {estrategia}. Contexto previo: {self.feedback_ultimo_ciclo}",
                contexto_tecnico=contexto_tecnico,
                codigo_generado=codigo_nuevo,
                razonamiento=razonamiento,
                metricas={"score": resultado.rendimiento, "metrica": resultado.metrica_principal},
                estrategia=estrategia
            )
            
            self.feedback_ultimo_ciclo = (
                f"El intento anterior ({estrategia}) fue EXITOSO con rendimiento {metrica_fmt}. "
                "Analiza el código actual y busca optimizaciones adicionales."
            )
        else:
            # --- LOGGING ENRIQUECIDO DEL FALLO ---
            detalle_fallo = str(resultado.error)
            if resultado.rendimiento != 0 and resultado.rendimiento != float('inf'):
                detalle_fallo += f" (Rendimiento: {metrica_fmt})"
            
            self.logger.warning(f"[Orquestador] FALLO ({estrategia}). Detalle: {detalle_fallo}")
            # -------------------------------------
            
            if consejos_usados:
                self.logger.info("[Orquestador] Aplicando refuerzo negativo a los consejos usados.")
                self.maestro.penalizar_estrategias_ineficaces(consejos_usados)

            if resultado.error and "Regresión" in resultado.error:
                self.rechazos_regresion_actuales += 1
            
            self.feedback_ultimo_ciclo = (
                f"El intento anterior ({estrategia}) FALLÓ. Diagnóstico: {resultado.error}. "
                f"Metadatos del fallo: {resultado.metadata}. "
                "Corrige el error y asegura la robustez."
            )


    def _verificar_salud_sistema(self, resultado: ResultadoEvaluacion) -> bool:
        leccion_id = self.maestro.obtener_leccion_actual().get("leccion_id", "unknown")
        
        self.meta_guia.registrar_ciclo(
            self.ciclo_global, 
            leccion_id, 
            resultado.metrica_principal, 
            resultado.rendimiento
        )
        
        meta_analisis = self.meta_guia.analizar_progreso_global(
            leccion_id, 
            resultado.metrica_principal, 
            {
                "intentos_totales": self.intentos_leccion_actual,
                "mejoras_rechazadas_regresion": self.rechazos_regresion_actuales
            } 
        )

        if meta_analisis:
            self.logger.critical(f"[MetaGuia] ALERTA CRÍTICA: {meta_analisis['tipo_fallo']}")
            logging.getLogger('resumen').warning(f"⚠️ [META-GUIA] Problema detectado: {meta_analisis['tipo_fallo']}")
            
            self.logger.warning("[Orquestador] Iniciando Protocolo de Auto-Reparación (Arquitecto)...")
            
            parche_raw = self.llm.generar_parche_arquitectura(meta_analisis)
            
            if parche_raw:
                exito, archivos_modificados, error_app = self.aplicador.aplicar(parche_raw, meta_analisis)
                
                if exito:
                    self.logger.critical(f"[Orquestador] ¡AUTO-MODIFICACIÓN EXITOSA! Archivos: {archivos_modificados}")
                    logging.getLogger('resumen').info(f"🚑 [AUTO-REPARACIÓN] Sistema parcheado con éxito.")
                    
                    recargar_modulos_nucleo(archivos_modificados)
                    self._inicializar_componentes()
                    
                    self.dominio = self._cargar_cartucho(self.nombre_dominio_objetivo)
                    self.maestro.dominio = self.dominio 
                    
                    return True 
                else:
                    self.logger.error(f"[Orquestador] Falló la aplicación del parche: {error_app}")
                    logging.getLogger('resumen').error(f"❌ [AUTO-REPARACIÓN FALLIDA] No se pudo aplicar el parche.")
                    self._registrar_fallo_arquitectonico(meta_analisis, error_app, parche_raw)
            else:
                self.logger.error("[Orquestador] El Arquitecto no pudo generar un parche.")
            
            self.feedback_ultimo_ciclo += f"\n\n[ADVERTENCIA DEL SISTEMA]: {meta_analisis['diagnostico']}"

        return False

    def _registrar_fallo_arquitectonico(self, meta_icr, error, parche):
        entry = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "meta_icr": meta_icr,
            "error_aplicacion": error,
            "parche_propuesto": parche
        }
        try:
            path = "nucleo/memoria/memoria_arquitectonica.json"
            historial = []
            if os.path.exists(path):
                with open(path, 'r', encoding='utf-8') as f:
                    historial = json.load(f)
            historial.append(entry)
            historial = historial[-10:]
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(historial, f, indent=2)
        except Exception as e:
            self.logger.error(f"No se pudo guardar memoria arquitectónica: {e}")

# --- PUNTO DE ENTRADA ---
if __name__ == "__main__":
    dominio_target = "sorting"
    modo_dry_run = False
    
    if "--dry-run" in sys.argv:
        modo_dry_run = True
        sys.argv.remove("--dry-run")
        
    if len(sys.argv) > 1:
        dominio_target = sys.argv[1]
    
    app = Orquestador(dominio_target, modo_dry_run=modo_dry_run)
    app.ejecutar_bucle_infinito()