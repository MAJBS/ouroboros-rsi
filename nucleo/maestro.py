import os
import json
import time
import logging
import hashlib
import random
import numpy as np
from typing import List, Optional, Dict, Any, Tuple

# Importaciones del Núcleo
from nucleo.interfaz_dominio import DominioCartucho, ResultadoEvaluacion
from nucleo.memoria.rag_engine import MallaDeConocimiento, NodoEpisodio, NodoEstrategia
from nucleo.llm.generador import GeneradorCodigoLLM

class Maestro:
    def __init__(self, dominio: DominioCartucho):
        self.logger = logging.getLogger('maestro')
        self.dominio = dominio
        
        # 1. Cargar Configuración del Dominio
        self.config_tarea = dominio.obtener_configuracion_tarea()
        raw_curriculum = self.config_tarea.get("curriculum", [])
        
        # --- DEBUG LOG ---
        self.logger.info(f"[Maestro] Raw Curriculum Type: {type(raw_curriculum)}")
        if isinstance(raw_curriculum, list):
            self.logger.info(f"[Maestro] Items en lista: {len(raw_curriculum)}")
        elif isinstance(raw_curriculum, dict):
            self.logger.info(f"[Maestro] Keys en dict: {list(raw_curriculum.keys())}")
        # -----------------

        # --- ADAPTADOR DE FORMATO DE CURRÍCULO (ROBUSTEZ) ---
        if isinstance(raw_curriculum, list):
            self.curriculum = raw_curriculum
        elif isinstance(raw_curriculum, dict) and "niveles" in raw_curriculum:
            self.logger.info("[Maestro] Detectado formato de currículo 'Génesis'. Adaptando estructura...")
            self.curriculum = []
            default_threshold = raw_curriculum.get("criterio_superacion", 0.95)
            
            for nivel in raw_curriculum["niveles"]:
                leccion = {
                    "leccion_id": nivel.get("nombre", "nivel_generado"),
                    "descripcion": nivel.get("descripcion", "Sin descripción"),
                    "configuracion_entorno": nivel.get("parametros", {}),
                    "criterio_graduacion": {
                        "metrica": "score", 
                        "umbral": default_threshold,
                        "optimizacion": "maximizar" 
                    },
                    "pruebas_regresion": [] 
                }
                self.curriculum.append(leccion)
        else:
            self.logger.error(f"[Maestro] Formato de currículo desconocido o vacío: {type(raw_curriculum)}. El sistema podría terminar prematuramente.")
            self.curriculum = []
        # -----------------------------------------------------

        # --- INYECCIÓN DE EMERGENCIA (BLINDAJE) ---
        if not self.curriculum:
            self.logger.warning("[Maestro] ¡Currículo vacío detectado! Inyectando lección de emergencia.")
            self.curriculum = [{
                "leccion_id": "emergencia_vacio",
                "descripcion": "Lección generada automáticamente por fallo de carga del currículo.",
                "configuracion_entorno": {
                    "n_items": 10, 
                    "capacidad": 50,
                    "array_size": 10, 
                    "rango_numeros": [0, 100]
                },
                "criterio_graduacion": {
                    "metrica": "score", 
                    "umbral": 0.0, 
                    "optimizacion": "maximizar"
                },
                "pruebas_regresion": []
            }]
        # ------------------------------------------

        self.leccion_actual_idx = 0
        
        # 2. Inicializar Memoria (Cerebro)
        self.malla_conocimiento = MallaDeConocimiento()
        self.malla_conocimiento.cargar_memoria()

        # 3. Configurar Directorios de Persistencia del Dominio
        # CORRECCIÓN: Usar inspect para obtener la ruta real del archivo del cartucho
        import inspect
        try:
            archivo_dominio = inspect.getfile(dominio.__class__)
            self.dominio_base_path = os.path.dirname(os.path.abspath(archivo_dominio))
        except Exception as e:
            self.logger.error(f"[Maestro] Error detectando ruta del dominio: {e}. Usando fallback.")
            self.dominio_base_path = os.path.join(os.getcwd(), "dominios", "fallback")

        # --- DEBUG LOG ---
        self.logger.info(f"[Maestro] Ruta base del dominio detectada: {self.dominio_base_path}")
        # ------

        self.hall_of_fame_dir = os.path.join(self.dominio_base_path, "hall_of_fame")
        self.contenders_dir = os.path.join(self.dominio_base_path, "contenders")
        
        os.makedirs(self.hall_of_fame_dir, exist_ok=True)
        os.makedirs(self.contenders_dir, exist_ok=True)
        
        self.logger.info(f"[Maestro] Inicializado para dominio: {dominio.obtener_nombre()}")

    # --- MÉTODOS PÚBLICOS (API DEL MAESTRO) ---

    def obtener_leccion_actual(self) -> Dict[str, Any]:
        """Devuelve la configuración de la lección activa del currículo."""
        # Como self.curriculum ya está blindado en __init__, esto es seguro.
        if self.leccion_actual_idx < len(self.curriculum):
            return self.curriculum[self.leccion_actual_idx]
        
        # Si se acabó (o idx se pasó), devolver la última
        return self.curriculum[-1]
    
    def ha_terminado_curriculo(self) -> bool:
        """Indica si se han superado todas las lecciones."""
        return self.leccion_actual_idx >= len(self.curriculum)

    def obtener_mejor_codigo_actual(self) -> str:
        """
        Busca el MEJOR código disponible en el Hall of Fame basándose en el score del nombre.
        """
        archivos = [f for f in os.listdir(self.hall_of_fame_dir) if f.endswith('.py')]
        
        if not archivos:
            self.logger.info("[Maestro] No hay campeones previos. Usando código base del dominio.")
            return self.dominio.obtener_codigo_base()

        # Parsear scores para encontrar el verdadero mejor
        mejor_archivo = None
        mejor_score = float('inf') 
        
        es_mejor_menor = True
        leccion = self.obtener_leccion_actual()
        if leccion.get("criterio_graduacion", {}).get("metrica") not in ["tiempo_ms", "delta_vs_campeon"]:
            es_mejor_menor = False
            mejor_score = float('-inf')

        for f in archivos:
            try:
                partes = f.split('_')
                score_str = "inf"
                for p in partes:
                    if 'p' in p and p.replace('p', '').isdigit():
                        score_str = p.replace('p', '.')
                        break
                score = float(score_str)
                
                if es_mejor_menor:
                    if score < mejor_score:
                        mejor_score = score
                        mejor_archivo = f
                else:
                    if score > mejor_score:
                        mejor_score = score
                        mejor_archivo = f
            except:
                continue

        if not mejor_archivo:
            archivos.sort()
            mejor_archivo = archivos[-1]

        ruta_campeon = os.path.join(self.hall_of_fame_dir, mejor_archivo)
        try:
            with open(ruta_campeon, 'r', encoding='utf-8') as f:
                self.logger.info(f"[Maestro] Usando MEJOR campeón: {mejor_archivo} (Score: {mejor_score})")
                return f.read()
        except Exception as e:
            self.logger.error(f"[Maestro] Error leyendo campeón {ruta_campeon}: {e}")
            return self.dominio.obtener_codigo_base()

    def seleccionar_padres_para_crossover(self) -> Optional[Tuple[str, str]]:
        """
        Selecciona dos padres. 
        Estrategia Híbrida:
        - 70% Probabilidad: Dos Campeones del HoF (Estabilidad).
        - 30% Probabilidad: Un Campeón + Un Contendiente (Velocidad agresiva).
        """
        hof_files = [os.path.join(self.hall_of_fame_dir, f) for f in os.listdir(self.hall_of_fame_dir) if f.endswith('.py')]
        contender_files = [os.path.join(self.contenders_dir, f) for f in os.listdir(self.contenders_dir) if f.endswith('.py')]

        if len(hof_files) < 1:
            self.logger.info("[Maestro] No hay campeones para Crossover.")
            return None

        # Estrategia Híbrida (HoF + Contender)
        if len(hof_files) >= 1 and len(contender_files) >= 1 and random.random() < 0.30:
            padre1 = random.choice(hof_files)
            padre2 = random.choice(contender_files)
            self.logger.info(f"[Maestro] Crossover Híbrido seleccionado: {os.path.basename(padre1)} (HoF) + {os.path.basename(padre2)} (Contender)")
            return padre1, padre2

        # Estrategia Pura (HoF + HoF)
        if len(hof_files) >= 2:
            return tuple(random.sample(hof_files, 2))
            
        return None

    def evaluar_y_gestionar(self, codigo_candidato: str, razonamiento: str) -> ResultadoEvaluacion:
        """
        Orquesta la evaluación, decide promociones y gestiona la memoria episódica.
        """
        leccion = self.obtener_leccion_actual()
        
        # 1. Delegar evaluación al Dominio
        resultado = self.dominio.evaluar_codigo(codigo_candidato, leccion)
        
        # 2. Análisis de Progreso (Graduación y Contendientes)
        if resultado.es_valido and resultado.correctitud == 1.0:
            criterio = leccion.get("criterio_graduacion", {})
            umbral = criterio.get("umbral")
            
            exito_graduacion = False
            es_prometedor = False
            
            # Lógica de comparación
            if resultado.es_mejor_menor: # Tiempo (menor es mejor)
                if resultado.rendimiento <= umbral:
                    exito_graduacion = True
                # Umbral de tolerancia para Contendientes (ej. hasta 500ms más lento que el objetivo)
                elif resultado.rendimiento < (umbral + 500): 
                    es_prometedor = True
            else: # Score (mayor es mejor)
                if resultado.rendimiento >= umbral:
                    exito_graduacion = True
                elif resultado.rendimiento > (umbral * 0.8): 
                    es_prometedor = True
            
            # A. CAMINO DE GLORIA (Hall of Fame)
            if exito_graduacion:
                self.logger.info("[Maestro] El candidato cumple el criterio. Verificando regresión...")
                if self.dominio.verificar_regresion(codigo_candidato):
                    self.logger.info("[Maestro] ¡Regresión superada! Promoviendo al Hall of Fame.")
                    self._promover_al_hall_of_fame(codigo_candidato, resultado, razonamiento)
                    
                    if self.leccion_actual_idx < len(self.curriculum) - 1:
                        self.leccion_actual_idx += 1
                        self.logger.info(f"[Maestro] ¡NIVEL COMPLETADO! Avanzando a lección {self.leccion_actual_idx}")
                else:
                    self.logger.warning("[Maestro] Candidato rechazado por fallo en pruebas de regresión.")
                    # Si falla regresión pero era rápido, es un contendiente valioso
                    self._promover_a_contendiente(codigo_candidato, resultado, razonamiento)
                    exito_graduacion = False
                    resultado.error = "Fallo en Regresión"

            # B. CAMINO DE PROMESA (Contenders)
            elif es_prometedor:
                self.logger.info(f"[Maestro] Candidato prometedor (Rendimiento: {resultado.rendimiento:.2f}). Guardando en Contenders.")
                self._promover_a_contendiente(codigo_candidato, resultado, razonamiento)

        # 3. Registrar en Memoria (Episodio)
        self._recordar_episodio(leccion["leccion_id"], resultado, razonamiento)

        return resultado

    def obtener_consejos_estrategicos(self, feedback_actual: str) -> List[NodoEstrategia]:
        """
        Consulta la Malla de Conocimiento usando el feedback actual.
        """
        if not feedback_actual:
            return []
            
        try:
            embedding_problema = self.malla_conocimiento.geometra.proyectar(feedback_actual)
            ids_estrategias = self.malla_conocimiento.buscar_estrategias_similares(embedding_problema, k=3)
            
            consejos = []
            for strat_id in ids_estrategias:
                if strat_id in self.malla_conocimiento.estrategias:
                    consejos.append(self.malla_conocimiento.estrategias[strat_id])
            
            return consejos
        except Exception as e:
            self.logger.error(f"[Maestro] Error recuperando consejos: {e}")
            return []

    def penalizar_estrategias_ineficaces(self, consejos_usados: List[NodoEstrategia]):
        """
        Reduce la importancia de las estrategias que llevaron a un fallo.
        """
        if not consejos_usados: return

        self.logger.info(f"[Maestro] Penalizando {len(consejos_usados)} estrategias ineficaces...")
        
        for consejo in consejos_usados:
            if consejo.id in self.malla_conocimiento.estrategias:
                estrategia = self.malla_conocimiento.estrategias[consejo.id]
                estrategia.importancia -= 0.2 
                
                if estrategia.importancia <= 0.1:
                    self.logger.warning(f"[Maestro] Estrategia '{estrategia.nombre}' ha quedado obsoleta. Podando.")
                    self.malla_conocimiento.podar_estrategia(consejo.id)
                else:
                    self.logger.debug(f"[Maestro] Estrategia '{estrategia.nombre}' degradada a {estrategia.importancia:.2f}")
        
        self.malla_conocimiento.guardar_memoria()

    def consolidar_aprendizaje(self, generador_llm: GeneradorCodigoLLM):
        """
        Analiza episodios recientes para abstraer nuevas estrategias.
        """
        self.logger.info("[Maestro] Iniciando consolidación de sabiduría...")
        
        leccion_actual = self.obtener_leccion_actual()
        leccion_id = leccion_actual["leccion_id"]

        self._analizar_cumulos_de_fallos(generador_llm, leccion_id)
        self._cristalizar_exito_reciente(generador_llm, leccion_id)

    # --- MÉTODOS PRIVADOS DE GESTIÓN ---

    def _generar_cabecera_informativa(self, resultado: ResultadoEvaluacion, razonamiento: str, tipo: str) -> str:
        """Genera un bloque de comentarios con el historial médico del código."""
        icr = resultado.metadata.get("icr", {})
        diagnostico = icr.get("diagnostico", "N/A") if icr else "Sin diagnóstico específico"
        
        cabecera = f'"""\n'
        cabecera += f"--- HISTORIAL DE RENDIMIENTO ({tipo}) ---\n"
        cabecera += f"ESTADO: {'CAMPEÓN' if tipo == 'HOF' else 'CONTENDIENTE'}\n"
        cabecera += f"METRICA PRINCIPAL: {resultado.metrica_principal} = {resultado.rendimiento:.4f}\n"
        cabecera += f"DIAGNÓSTICO PREVIO: {diagnostico}\n"
        cabecera += f"RAZONAMIENTO ORIGINAL:\n{razonamiento}\n"
        cabecera += f'"""\n\n'
        return cabecera

    def _gestionar_ranking(self, directorio: str, nuevo_archivo: str, score_nuevo: float, es_mejor_menor: bool, top_k: int = 5):
        """Mantiene solo los Top K archivos en el directorio."""
        archivos = [f for f in os.listdir(directorio) if f.endswith('.py')]
        ranking = []
        for f in archivos:
            try:
                partes = f.split('_')
                score_str = "inf"
                for p in partes:
                    if 'p' in p and p.replace('p', '').isdigit():
                        score_str = p.replace('p', '.')
                        break
                score = float(score_str)
                ranking.append((score, f))
            except: continue

        if nuevo_archivo not in [r[1] for r in ranking]:
            ranking.append((score_nuevo, nuevo_archivo))

        ranking.sort(key=lambda x: x[0], reverse=not es_mejor_menor)

        if len(ranking) > top_k:
            peores = ranking[top_k:]
            ranking = ranking[:top_k]
            for _, archivo_a_borrar in peores:
                ruta_borrar = os.path.join(directorio, archivo_a_borrar)
                try:
                    if os.path.exists(ruta_borrar):
                        os.remove(ruta_borrar)
                        self.logger.info(f"[Maestro] Poda de Ranking: Eliminado {archivo_a_borrar}")
                except Exception as e:
                    self.logger.error(f"[Maestro] Error podando {archivo_a_borrar}: {e}")

    def _promover_al_hall_of_fame(self, codigo: str, resultado: ResultadoEvaluacion, razonamiento: str):
        timestamp = time.strftime("%Y%m%d-%H%M%S")
        rendimiento_str = f"{resultado.rendimiento:.4f}".replace('.', 'p')
        nombre_archivo = f"v{self.leccion_actual_idx}_{resultado.metrica_principal}_{rendimiento_str}_{timestamp}.py"
        
        ruta_completa = os.path.join(self.hall_of_fame_dir, nombre_archivo)
        
        try:
            cabecera = self._generar_cabecera_informativa(resultado, razonamiento, "HOF")
            with open(ruta_completa, 'w', encoding='utf-8') as f:
                f.write(cabecera)
                f.write(codigo)
            
            self.logger.info(f"[Maestro] Guardado en HoF: {nombre_archivo}")
            
            # Log de Resumen
            summary_logger = logging.getLogger('resumen')
            summary_logger.info(f"🏆 [HALL OF FAME] Nuevo Campeón en Lección {self.leccion_actual_idx}!")
            summary_logger.info(f"   Archivo: {nombre_archivo}")
            summary_logger.info(f"   Rendimiento: {resultado.rendimiento:.4f} ({resultado.metrica_principal})")

            self._gestionar_ranking(self.hall_of_fame_dir, nombre_archivo, resultado.rendimiento, resultado.es_mejor_menor)
            
        except Exception as e:
            self.logger.error(f"[Maestro] Error escribiendo en HoF: {e}")

    def _promover_a_contendiente(self, codigo: str, resultado: ResultadoEvaluacion, razonamiento: str):
        timestamp = time.strftime("%Y%m%d-%H%M%S")
        rendimiento_str = f"{resultado.rendimiento:.4f}".replace('.', 'p')
        nombre_archivo = f"contender_v{self.leccion_actual_idx}_{resultado.metrica_principal}_{rendimiento_str}_{timestamp}.py"
        
        ruta_completa = os.path.join(self.contenders_dir, nombre_archivo)
        try:
            cabecera = self._generar_cabecera_informativa(resultado, razonamiento, "CONTENDIENTE")
            with open(ruta_completa, 'w', encoding='utf-8') as f:
                f.write(cabecera)
                f.write(codigo)
            
            self.logger.info(f"[Maestro] Guardado en Contenders: {nombre_archivo}")

            # Log de Resumen
            summary_logger = logging.getLogger('resumen')
            summary_logger.info(f"⚔️ [CONTENDER] Candidato rápido pero imperfecto detectado.")
            summary_logger.info(f"   Archivo: {nombre_archivo}")
            summary_logger.info(f"   Rendimiento: {resultado.rendimiento:.4f}")
            
            self._gestionar_ranking(self.contenders_dir, nombre_archivo, resultado.rendimiento, resultado.es_mejor_menor)
            
        except Exception as e:
            self.logger.error(f"[Maestro] Error guardando contendiente: {e}")

    def _recordar_episodio(self, leccion_id: str, resultado: ResultadoEvaluacion, razonamiento: str):
        estado = "EXITO" if resultado.es_valido and not resultado.error else "FALLO"
        texto_contextual = f"Leccion: {leccion_id}. Estado: {estado}. Error: {resultado.error}. Razonamiento: {razonamiento}"
        
        embedding = self.malla_conocimiento.geometra.proyectar(texto_contextual)
        id_episodio = hashlib.sha256(f"{time.time()}{texto_contextual}".encode()).hexdigest()[:16]
        
        episodio = NodoEpisodio(
            id_episodio=id_episodio,
            leccion_id=leccion_id,
            agente_version="auto_gen",
            resultado_kpis={"rendimiento": resultado.rendimiento, "valid": resultado.es_valido},
            icr={"error": resultado.error, "raw": resultado.metadata.get("raw_result")},
            embedding_contextual=embedding
        )
        
        self.malla_conocimiento.agregar_episodio(episodio)
        self.malla_conocimiento.guardar_memoria()

    # --- LÓGICA DE CLUSTERING Y META-APRENDIZAJE ---

    def _analizar_cumulos_de_fallos(self, generador_llm: GeneradorCodigoLLM, leccion_id: str):
        episodios_fallo = [
            ep for ep in self.malla_conocimiento.episodios.values()
            if ep.leccion_id == leccion_id and ep.icr.get("error") is not None
        ]

        if len(episodios_fallo) < 5:
            return

        try:
            from sklearn.cluster import KMeans
            
            embeddings = np.array([ep.embedding for ep in episodios_fallo])
            num_clusters = min(5, max(2, len(episodios_fallo) // 3))

            kmeans = KMeans(n_clusters=num_clusters, random_state=0, n_init='auto').fit(embeddings)
            
            labels = kmeans.labels_
            counts = np.bincount(labels)
            cluster_mas_grande_idx = np.argmax(counts)
            
            icrs_del_cumulo = []
            evidencia_id = None
            for i, label in enumerate(labels):
                if label == cluster_mas_grande_idx:
                    icrs_del_cumulo.append(episodios_fallo[i].icr)
                    if evidencia_id is None: evidencia_id = episodios_fallo[i].id

            if len(icrs_del_cumulo) < 3: return

            self.logger.warning(f"[Maestro] ¡Patrón de fallo detectado! Cúmulo de {len(icrs_del_cumulo)} casos.")

            prompt = self._construir_prompt_abstraccion_cumulo(icrs_del_cumulo)
            respuesta_json_str = generador_llm._llamar_api(prompt)
            
            if respuesta_json_str:
                self._asimilar_meta_estrategia(respuesta_json_str, evidencia_id, tipo="CORRECTIVA")

        except ImportError:
            self.logger.warning("[Maestro] 'scikit-learn' no instalado. Omitiendo clustering.")
        except Exception as e:
            self.logger.error(f"[Maestro] Error en clustering: {e}", exc_info=True)

    def _cristalizar_exito_reciente(self, generador_llm: GeneradorCodigoLLM, leccion_id: str):
        episodios_exito = [
            ep for ep in self.malla_conocimiento.episodios.values()
            if ep.leccion_id == leccion_id 
            and ep.resultado_kpis.get("valid") is True
            and (ep.icr is None or not ep.icr)
        ]

        if not episodios_exito: return

        episodios_exito.sort(key=lambda x: x.resultado_kpis.get("rendimiento", float('inf')))
        mejor_episodio = episodios_exito[0] 
        
        self.logger.info(f"[Maestro] Cristalizando éxito: {mejor_episodio.id}")

        prompt = f"""
        Rol: Analista de Algoritmos Exitosos.
        Tarea: Analiza este caso de ÉXITO ROTUNDO y extrae la estrategia clave que lo hizo posible.
        
        Contexto del Éxito:
        - Lección: {leccion_id}
        - KPIs: {json.dumps(mejor_episodio.resultado_kpis)}
        - Razonamiento Original: {mejor_episodio.icr.get('raw', {}).get('razonamiento', 'No disponible') if mejor_episodio.icr else 'No disponible'}
        
        SALIDA ESPERADA (JSON ÚNICO):
        {{
            "nombre": "Nombre de la Técnica Ganadora",
            "descripcion": "Explicación técnica de por qué funcionó",
            "contexto_aplicacion": ["casos donde usar esto"],
            "fragmento_codigo_ejemplo": "Snippet clave del algoritmo"
        }}
        """
        
        respuesta_json_str = generador_llm._llamar_api(prompt)
        if respuesta_json_str:
            self._asimilar_meta_estrategia(respuesta_json_str, mejor_episodio.id, tipo="GANADORA")

    def _construir_prompt_abstraccion_cumulo(self, icrs_del_cumulo: list) -> str:
        muestra = icrs_del_cumulo[:5]
        for m in muestra:
            if "raw" in m: del m["raw"]

        return f"""
        Rol: Estratega de Algoritmos.
        Tarea: Se ha detectado un CÚMULO de fallos repetitivos. Analiza los patrones y abstrae una META-ESTRATEGIA para evitarlos.
        
        Contexto (Muestras de errores):
        {json.dumps(muestra, indent=2)}
        
        SALIDA ESPERADA (JSON ÚNICO):
        {{
            "nombre": "Nombre corto de la estrategia correctiva",
            "descripcion": "Principio a seguir para evitar este error",
            "contexto_aplicacion": ["cuando ocurre el error X"],
            "fragmento_codigo_ejemplo": "Código Python demostrativo de la solución"
        }}
        """

    def _asimilar_meta_estrategia(self, json_str: str, evidencia_id: str, tipo: str):
        try:
            json_limpio = json_str.strip()
            if "```json" in json_limpio:
                json_limpio = json_limpio.split("```json")[1].split("```")[0].strip()
            elif "```" in json_limpio:
                json_limpio = json_limpio.split("```")[1].split("```")[0].strip()

            data = json.loads(json_limpio)
            
            prefijo = "[META-CORRECTIVA]" if tipo == "CORRECTIVA" else "[META-GANADORA]"
            
            embedding_str = f"{data['nombre']}: {data['descripcion']}"
            embedding = self.malla_conocimiento.geometra.proyectar(embedding_str)
            
            nueva_estrategia = NodoEstrategia(
                id_estrategia=hashlib.sha256(embedding_str.encode()).hexdigest()[:16],
                nombre=f"{prefijo} {data['nombre']}",
                descripcion=data['descripcion'],
                contexto=data.get('contexto_aplicacion', []),
                fragmento_codigo=data.get('fragmento_codigo_ejemplo', ""),
                embedding=embedding,
                codigo_fuente_completo="",
                genealogia_icr={"origen": f"CLUSTERING_{tipo}"}
            )
            
            self.malla_conocimiento.agregar_estrategia(nueva_estrategia, evidencia_id)
            self.malla_conocimiento.guardar_memoria()
            
            self.logger.info(f"[Maestro] Estrategia {tipo} asimilada: {data['nombre']}")

            # Log de Resumen
            summary_logger = logging.getLogger('resumen')
            icon = "🧠" if tipo == "CORRECTIVA" else "💡"
            summary_logger.info(f"{icon} [NUEVA ESTRATEGIA] El sistema ha aprendido un concepto nuevo.")
            summary_logger.info(f"   Nombre: {data['nombre']}")
            summary_logger.info(f"   Tipo: {tipo}")
            
        except json.JSONDecodeError:
            self.logger.error(f"[Maestro] Error de sintaxis JSON en estrategia: {json_str[:50]}...")
        except Exception as e:
            self.logger.error(f"[Maestro] Error asimilando estrategia: {e}", exc_info=True)