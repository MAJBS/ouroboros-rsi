import sys
import logging
import time
import traceback
import importlib
from typing import Optional, Tuple

from nucleo.genesis import Genesis
from nucleo.orquestador import Orquestador
from nucleo.utilidades.logging_config import setup_logging

class LanzadorAutomatico:
    MAX_INTENTOS_REPARACION = 10

    def __init__(self):
        setup_logging()
        self.logger = logging.getLogger('lanzador')
        self.genesis = Genesis()

    def desplegar_mision(self, descripcion_problema: str):
        """
        Ciclo completo: Génesis -> Validación -> (Reparación Loop) -> Orquestación.
        """
        self.logger.info(f"🚀 INICIANDO DESPLIEGUE DE MISIÓN: '{descripcion_problema}'")

        # 1. GÉNESIS (Creación Inicial)
        nombre_dominio = self.genesis.crear_dominio(descripcion_problema)
        
        if not nombre_dominio:
            self.logger.critical("❌ GÉNESIS FALLÓ. Abortando misión.")
            return

        self.logger.info(f"✅ Dominio '{nombre_dominio}' creado estructuralmente. Iniciando validación funcional...")

        # 2. BUCLE DE VALIDACIÓN Y REPARACIÓN
        dominio_valido = False
        intentos = 0
        
        while intentos <= self.MAX_INTENTOS_REPARACION:
            es_valido, error_log = self._validar_dominio_vivo(nombre_dominio)
            
            if es_valido:
                dominio_valido = True
                break
            
            # Si falló, intentamos reparar
            intentos += 1
            if intentos <= self.MAX_INTENTOS_REPARACION:
                self.logger.warning(f"⚠️ FALLO DE VALIDACIÓN (Intento {intentos}/{self.MAX_INTENTOS_REPARACION}).")
                self.logger.warning(f"   Diagnóstico: {error_log}")
                self.logger.info("   Solicitando reparación al Arquitecto...")
                
                exito_reparacion = self.genesis.reparar_dominio_existente(
                    nombre_dominio, 
                    descripcion_problema, 
                    error_log
                )
                
                if not exito_reparacion:
                    self.logger.error("   La reparación falló estructuralmente.")
                    break # Salir si no se pudo ni escribir los archivos
            else:
                self.logger.critical("❌ SE AGOTARON LOS INTENTOS DE REPARACIÓN.")

        if not dominio_valido:
            self.logger.critical(f"❌ EL DOMINIO '{nombre_dominio}' NO PUDO SER ESTABILIZADO.")
            return

        self.logger.info(f"✅ Dominio '{nombre_dominio}' funcional y vivo.")

        # 3. LANZAMIENTO (Orquestación)
        self.logger.info("TRANSFIRIENDO CONTROL AL ORQUESTADOR...")
        time.sleep(2) 
        
        try:
            # Importante: Forzar recarga de módulos por si hubo reparación
            if f"dominios.{nombre_dominio}" in sys.modules:
                del sys.modules[f"dominios.{nombre_dominio}"]
                
            orquestador = Orquestador(nombre_dominio)
            orquestador.ejecutar_bucle_infinito()
        except Exception as e:
            self.logger.critical(f"🔥 CRASH EN ORQUESTADOR: {e}", exc_info=True)

    
    def _validar_dominio_vivo(self, nombre_dominio: str) -> Tuple[bool, str]:
        """
        Intenta cargar el dominio y ejecutar una evaluación.
        Retorna (EsValido, MensajeError).
        """
        self.logger.info("Ejecutando prueba de humo (Smoke Test)...")
        
        # --- DESCONTAMINACIÓN PROFUNDA ---
        # 1. Eliminar módulos del dominio de sys.modules para forzar recarga real
        prefix = f"dominios.{nombre_dominio}"
        modulos_a_borrar = [m for m in sys.modules if m == prefix or m.startswith(prefix + ".")]
        for m in modulos_a_borrar:
            del sys.modules[m]
            
        # 2. Limpiar caché de importación global
        importlib.invalidate_caches()
        
        # 3. Limpiar __pycache__ en disco (opcional pero recomendado para evitar stale bytecode)
        import shutil
        pycache_path = os.path.join("dominios", nombre_dominio, "__pycache__")
        if os.path.exists(pycache_path):
            try: shutil.rmtree(pycache_path)
            except: pass
        # ---------------------------------

        try:
            # Importación dinámica limpia
            modulo = importlib.import_module(f"dominios.{nombre_dominio}")

            # Buscar clase
            clase_cartucho = None
            for attr in dir(modulo):
                val = getattr(modulo, attr)
                if hasattr(val, 'evaluar_codigo') and isinstance(val, type):
                    clase_cartucho = val
                    break
            
            if not clase_cartucho:
                return False, "No se encontró una clase con método 'evaluar_codigo' en __init__.py"

            # Instanciar
            try:
                cartucho = clase_cartucho()
            except Exception as e:
                return False, f"Error al instanciar el cartucho: {e}\n{traceback.format_exc()}"
            
            # Obtener código base
            try:
                codigo_base = cartucho.obtener_codigo_base()
            except Exception as e:
                return False, f"Error obteniendo código base: {e}"

            # Obtener configuración
            try:
                config = cartucho.obtener_configuracion_tarea()
                curriculum = config.get("curriculum", [])
                if not curriculum:
                    leccion_test = {
                        "leccion_id": "test_genesis",
                        "configuracion_entorno": {},
                        "criterio_graduacion": {"metrica": "score"},
                        "dry_run": True 
                    }
                else:
                    leccion_test = curriculum[0]
                    leccion_test["dry_run"] = True
            except Exception as e:
                return False, f"Error obteniendo configuración: {e}"

            # EJECUTAR EVALUACIÓN
            try:
                resultado = cartucho.evaluar_codigo(codigo_base, leccion_test)
            except TypeError as e:
                return False, f"Error de firma en evaluar_codigo (probablemente faltan argumentos): {e}"
            except Exception as e:
                return False, f"Excepción durante evaluar_codigo: {e}\n{traceback.format_exc()}"
            
            if not resultado.es_valido:
                return False, f"El dominio reportó evaluación inválida: {resultado.error}"
            
            self.logger.info(f"Resultado prueba: Rendimiento={resultado.rendimiento}")
            return True, "OK"

        except Exception as e:
            return False, f"Error fatal de importación o estructura: {e}\n{traceback.format_exc()}"

  

if __name__ == "__main__":
    if len(sys.argv) > 1:
        mision = " ".join(sys.argv[1:])
        lanzador = LanzadorAutomatico()
        lanzador.desplegar_mision(mision)
    else:
        print("Uso: python -m nucleo.lanzador 'Descripcion del problema'")