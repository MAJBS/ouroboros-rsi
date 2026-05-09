# aplicador_parches.py (v3.0 - Final con Historial)

import logging
import os
import re
import subprocess
import sys
import importlib.util
from collections import defaultdict
import pytest
import time     
import difflib  
import shutil
import json
import psutil 


class AplicadorDeParches:
    def __init__(self):
        self.history_dir = "architecture_history"
        os.makedirs(self.history_dir, exist_ok=True)

    def aplicar(self, respuesta_llm: str, meta_icr: dict) -> tuple[bool, list, str | None]:
        summary_logger = logging.getLogger('resumen')
        summary_logger.info("[Aplicador] Iniciando proceso de aplicación de parches transaccional.")
        
        parches = self._parsear_parches(respuesta_llm)
        if not parches:
            summary_logger.warning("[Aplicador] No se encontraron bloques de parche válidos."); return False, []

        logging.info(f"  -> Se aplicarán {len(parches)} parches en orden secuencial.")

        archivos_a_modificar = defaultdict(list)
        for p in parches:
            archivos_a_modificar[p['archivo']].append(p)
        
        backups_creados = []
        contenidos_en_memoria = {}

        try:
            # --- FASE 1: PREPARACIÓN (Crear backups y leer en memoria) ---
            for archivo in archivos_a_modificar.keys():
                backup_path = f"{archivo}.bak"
                if os.path.exists(archivo):
                    # Creamos el backup antes de cualquier modificación
                    shutil.copy(archivo, backup_path)
                    backups_creados.append(archivo)
                    logging.info(f"  -> Backup creado para '{archivo}' en '{backup_path}'")
                    with open(archivo, 'r', encoding='utf-8') as f:
                        contenidos_en_memoria[archivo] = f.read()
                else:
                    # Si el archivo no existe, no podemos parchearlo.
                    raise FileNotFoundError(f"Archivo a parchear no encontrado: {archivo}")

            # --- FASE 2: APLICACIÓN (en Memoria) ---
            for archivo, lista_parches in archivos_a_modificar.items():
                contenido_modificado = contenidos_en_memoria[archivo]
                for parche in lista_parches:
                    if parche['search'] not in contenido_modificado:
                        raise ValueError(f"Bloque SEARCH no encontrado en '{archivo}' para un parche.")
                    contenido_modificado = contenido_modificado.replace(parche['search'], parche['replace'])
                contenidos_en_memoria[archivo] = contenido_modificado
            logging.info("  -> Todos los parches han sido aplicados en memoria.")

            # --- FASE 3: ESCRITURA (Commit) ---
            for archivo, contenido_nuevo in contenidos_en_memoria.items():
                with open(archivo, 'w', encoding='utf-8') as f:
                    f.write(contenido_nuevo)
            logging.info("  -> Todos los archivos modificados han sido escritos en disco.")

            # --- FASE 4: VERIFICACIÓN ---
            for archivo in archivos_a_modificar.keys():
                if not self._verificar_sintaxis(archivo):
                    raise Exception(f"Verificación de sintaxis (Nivel 1) fallida para '{archivo}'")
            
            if not self._verificar_integridad_funcional():
                raise Exception("La suite de meta-regresión (Nivel 2) falló.")
            
            # --- FASE 5: FINALIZACIÓN (Éxito) ---
            summary_logger.info(f"[Aplicador] Todos los {len(parches)} parches se aplicaron y verificaron con éxito.")
            
            # Pasamos el meta_icr para que se guarde en el historial
            self._registrar_cambio_exitoso(backups_creados, contenidos_en_memoria, respuesta_llm, meta_icr)

            # Limpiamos los backups temporales solo si todo fue exitoso
            for archivo in backups_creados:
                os.remove(f"{archivo}.bak")
                
            return True, list(archivos_a_modificar.keys())

        except Exception as e:
            summary_logger.error(f"[Aplicador] Falló el proceso de aplicación de parches: {e}")
            logging.error("Detalles del error:", exc_info=True)
            self._revertir_cambios(backups_creados)
            return False, [], str(e)
    

    def _parsear_parches(self, texto: str) -> list:
        # (Sin cambios)
        parches = []
        pattern = re.compile(r"\[PARCHE\]\s*archivo:\s*(.*?)\s*<<<<<<< SEARCH\s*(.*?)\s*=======\s*(.*?)\s*>>>>>>> REPLACE\s*\[/PARCHE\]", re.DOTALL)
        for match in pattern.finditer(texto):
            parches.append({"archivo": match.group(1).strip(), "search": match.group(2).strip(), "replace": match.group(3).strip()})
        logging.info(f"[Aplicador] Se encontraron {len(parches)} bloques de parche.")
        return parches


    def _verificar_sintaxis(self, archivo: str) -> bool:
        # (Sin cambios)
        logging.info(f"  -> Verificando sintaxis (Nivel 1) para '{archivo}'...")
        resultado = subprocess.run([sys.executable, '-m', 'py_compile', archivo], capture_output=True, text=True, check=False)
        if resultado.returncode != 0:
            logging.error(f"  [FALLO] Error de sintaxis en '{archivo}':\n{resultado.stderr}")
            return False
        logging.info(f"  -> Verificación de sintaxis para '{archivo}': OK.")
        return True

    def _verificar_integridad_funcional(self) -> bool:
        summary_logger = logging.getLogger('resumen')
        
        # --- Nivel 1: Pruebas de Contrato (Rápidas) ---
        summary_logger.info("  -> Ejecutando pruebas de contrato de meta-regresión (Nivel 1) con pytest...")
        result = pytest.main(['-q', '--tb=short', 'meta_tests/'])
        
        if result == pytest.ExitCode.OK:
            summary_logger.info("  -> Pruebas de contrato (Nivel 1): OK.")
            return True
        
        summary_logger.warning(f"  [!] Las pruebas de contrato (Nivel 1) fallaron. Iniciando Suite de Certificación de Arquitectura...")

        # --- Nivel 2: Suite de Certificación por "Dry Run" ---
        
        # Etapa 1: Test de Integridad
        summary_logger.info("  -> [Etapa 1/3] Ejecutando Test de Integridad (Smoke Test)...")
        if not self._ejecutar_dry_run_stage('--dry-run-integrity', 'Test de Integridad', timeout=60):
            return False

        # Etapa 2: Desafío del Gauntlet
        summary_logger.info("  -> [Etapa 2/3] Ejecutando Desafío del Gauntlet (Stress Test)...")
        if not self._ejecutar_dry_run_stage('--dry-run-gauntlet', 'Desafío del Gauntlet', timeout=180):
            return False

        # Etapa 3: Prueba de Resistencia
        summary_logger.info("  -> [Etapa 3/3] Ejecutando Prueba de Resistencia (Endurance Test)...")
        if not self._ejecutar_dry_run_stage('--dry-run-endurance', 'Prueba de Resistencia', timeout=300, check_memory=True):
            return False

        summary_logger.info("  -> [ÉXITO] La nueva arquitectura ha pasado toda la Suite de Certificación.")
        return True

    
    
    def _ejecutar_dry_run_stage(self, flag: str, stage_name: str, timeout: int, check_memory: bool = False) -> bool:
        summary_logger = logging.getLogger('resumen')
        
        mem_before = 0
        if check_memory:
            try:
                import psutil
                mem_before = psutil.Process(os.getpid()).memory_info().rss
            except ImportError:
                summary_logger.warning("  [!] psutil no instalado. Saltando verificación de memoria.")
                check_memory = False

        process = None
        try:
            # Usamos Popen para tener control total del ciclo de vida del proceso
            cmd = [sys.executable, '-m', 'nucleo.orquestador', '--dry-run']
            
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding='utf-8'
            )

            # Esperamos con timeout explícito
            stdout, stderr = process.communicate(timeout=timeout)

            if process.returncode != 0:
                summary_logger.error(f"  -> [FALLO] El '{stage_name}' falló con código de salida {process.returncode}.")
                logging.error(f"     Salida de Error:\n{stderr}")
                return False

            if check_memory:
                import psutil
                mem_after = psutil.Process(os.getpid()).memory_info().rss
                mem_increase_mb = (mem_after - mem_before) / (1024 * 1024)
                
                if mem_increase_mb > 50:
                    summary_logger.error(f"  -> [FALLO] El '{stage_name}' detectó fuga de memoria. Aumento: {mem_increase_mb:.2f} MB.")
                    return False
                logging.info(f"     -> Verificación de memoria OK. Aumento: {mem_increase_mb:.2f} MB.")

            summary_logger.info(f"  -> [ÉXITO] El '{stage_name}' se completó correctamente.")
            return True

        except subprocess.TimeoutExpired:
            summary_logger.error(f"  -> [FALLO] El '{stage_name}' excedió el tiempo límite de {timeout}s.")
            return False
            
        except Exception as e:
            summary_logger.error(f"  -> [FALLO] Ocurrió un error inesperado durante el '{stage_name}': {e}")
            return False
            
        finally:
            # LIMPIEZA DE PROCESOS ZOMBIS (El Botón de Pánico)
            if process:
                try:
                    # Si el proceso sigue vivo, lo matamos
                    if process.poll() is None:
                        process.terminate()
                        # Damos un respiro y si no muere, kill forzado
                        try:
                            process.wait(timeout=2)
                        except subprocess.TimeoutExpired:
                            process.kill()
                            process.wait()
                except Exception as e:
                    logging.error(f"  [!] Error intentando limpiar proceso huérfano: {e}")
  

    def _revertir_cambios(self, archivos_con_backup: list):
        logging.warning("[Aplicador] Revirtiendo todos los cambios debido a un fallo.")
        for archivo in archivos_con_backup:
            backup_path = f"{archivo}.bak"
            if os.path.exists(backup_path):
                try:
                    # --- INICIO DE LA CORRECCIÓN ---
                    # En Windows, os.rename no puede sobrescribir.
                    # La solución robusta es eliminar el archivo corrupto primero.
                    if os.path.exists(archivo):
                        os.remove(archivo)
                    os.rename(backup_path, archivo)
                    # --- FIN DE LA CORRECCIÓN ---
                    logging.info(f"  -> Archivo '{archivo}' restaurado desde backup.")
                except Exception as e:
                    logging.critical(f"  [¡FALLO CRÍTICO DE REVERSIÓN!] No se pudo restaurar '{archivo}' desde '{backup_path}': {e}")
                    logging.critical("  [!] El sistema puede estar en un estado inestable. Se recomienda una revisión manual.")


    def _registrar_cambio_exitoso(self, archivos_modificados, contenidos_nuevos, respuesta_llm_original, meta_icr):
        """
        Guarda un registro detallado de la auto-modificación, incluyendo el contexto de rendimiento,
        un diff y una copia completa de los archivos originales.
        """
        try:
            # 1. Crear una carpeta única para este evento de cambio
            timestamp = time.strftime("%Y%m%d-%H%M%S")
            change_dir = os.path.join(self.history_dir, f"change_{timestamp}")
            backup_subdir = os.path.join(change_dir, "backup_before_change")
            os.makedirs(backup_subdir, exist_ok=True)

            # 2. Guardar el contexto de rendimiento (el meta-ICR) como un archivo JSON
            performance_context_path = os.path.join(change_dir, "performance_context.json")
            with open(performance_context_path, 'w', encoding='utf-8') as f:
                json.dump(meta_icr, f, indent=2)

            # 3. Guardar el archivo de diff con el razonamiento del LLM
            diff_filepath = os.path.join(change_dir, "changes.diff")
            with open(diff_filepath, 'w', encoding='utf-8') as f:
                f.write(f"=== Auto-Modificación Arquitectónica: {timestamp} ===\n\n")
                
                razonamiento_match = re.search(r"\[RAZONAMIENTO\](.*?)\[/RAZONAMIENTO\]", respuesta_llm_original, re.DOTALL)
                if razonamiento_match:
                    f.write("--- RAZONAMIENTO DEL LLM ---\n")
                    f.write(razonamiento_match.group(1).strip())
                    f.write("\n\n")

                f.write("--- CAMBIOS (DIFF) APLICADOS ---\n")
                for archivo in archivos_modificados:
                    backup_path = f"{archivo}.bak"
                    # Leemos el contenido antiguo desde el backup
                    with open(backup_path, 'r', encoding='utf-8') as f_old:
                        contenido_antiguo = f_old.readlines()
                    
                    # Preparamos el contenido nuevo para el diff
                    contenido_nuevo_str = contenidos_nuevos[archivo]
                    contenido_nuevo_list = [line + '\n' for line in contenido_nuevo_str.splitlines()]

                    # Generamos el diff en formato unificado
                    diff = difflib.unified_diff(
                        contenido_antiguo,
                        contenido_nuevo_list,
                        fromfile=f"a/{archivo}",
                        tofile=f"b/{archivo}",
                    )
                    f.write(f"\n--- Archivo: {archivo} ---\n")
                    f.writelines(diff)
            
            # 4. Copiar los archivos .bak a la carpeta de backup
            for archivo in archivos_modificados:
                backup_path = f"{archivo}.bak"
                # El nombre del archivo dentro de la carpeta de backup será el original (ej. 'maestro.py')
                shutil.copy(backup_path, os.path.join(backup_subdir, os.path.basename(archivo)))

            logging.info(f"  -> Historial completo de la auto-modificación guardado en '{change_dir}'")

        except Exception as e:
            logging.error(f"[Aplicador] No se pudo guardar el historial de cambios: {e}", exc_info=True)