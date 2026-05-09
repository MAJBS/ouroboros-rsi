import os
import re
import logging
import shutil
import time
import importlib
import sys
from typing import Dict, Optional

from nucleo.llm.generador import GeneradorCodigoLLM
from nucleo.utilidades.logging_config import setup_logging
from nucleo.interfaz_dominio import DominioCartucho

class Genesis:
    def __init__(self):
        setup_logging()
        self.logger = logging.getLogger('genesis')
        self.llm = GeneradorCodigoLLM()
        self.base_dominios = "dominios"
        os.makedirs("logs", exist_ok=True)

    def crear_dominio(self, descripcion_usuario: str) -> Optional[str]:
        """
        Crea un nuevo dominio y lo valida.
        Retorna el nombre técnico incluso si la validación falla, para permitir reparación externa.
        """
        
        palabras = descripcion_usuario.lower().split()
        nombre_tecnico = "_".join(palabras[:3]) 
        nombre_tecnico = re.sub(r'[^a-z0-9_]', '', nombre_tecnico)[:30]
        
        self.logger.info(f"--- INICIANDO PROTOCOLO GÉNESIS v2.0: {nombre_tecnico} ---")

        # 1. Generación
        respuesta_raw = self.llm.generar_nuevo_dominio(descripcion_usuario, nombre_tecnico)
        if not respuesta_raw:
            self.logger.error("El Oráculo falló al generar.")
            return None

        # 2. Parseo
        archivos = self._parsear_respuesta_multifile(respuesta_raw)
        if "__init__.py" not in archivos:
            self.logger.error("Falta __init__.py en la respuesta.")
            self._guardar_debug_genesis(respuesta_raw, nombre_tecnico)
            # Intentamos devolver el nombre para que el lanzador intente reparar la estructura
            return nombre_tecnico

        # 3. Instalación
        ruta_destino = os.path.join(self.base_dominios, nombre_tecnico)
        if os.path.exists(ruta_destino):
            self.logger.warning(f"Sobrescribiendo dominio existente '{nombre_tecnico}'...")
            try: shutil.rmtree(ruta_destino)
            except: pass
        
        try:
            os.makedirs(ruta_destino)
            os.makedirs(os.path.join(ruta_destino, "hall_of_fame"), exist_ok=True)
            os.makedirs(os.path.join(ruta_destino, "contenders"), exist_ok=True)

            for nombre_archivo, contenido in archivos.items():
                with open(os.path.join(ruta_destino, nombre_archivo), "w", encoding="utf-8") as f:
                    f.write(contenido)
                self.logger.info(f"  -> Instalado: {nombre_archivo}")

        except Exception as e:
            self.logger.error(f"Error de disco: {e}")
            return None

        # 4. VALIDACIÓN DE INTEGRIDAD
        self.logger.info("Verificando integridad del cartucho generado...")
        if self._validar_cartucho(nombre_tecnico):
            self.logger.info(f"✅ Dominio '{nombre_tecnico}' validado y listo.")
        else:
            self.logger.warning("⚠️ El dominio generado tiene errores estructurales. Pasando al Lanzador para reparación.")
        
        return nombre_tecnico

    
    
    def reparar_dominio_existente(self, nombre_tecnico: str, descripcion_original: str, error_log: str) -> bool:
        """
        Intenta arreglar un dominio roto solicitando nuevos archivos al LLM.
        Incluye heurística de recuperación si el formato falla.
        """
        self.logger.info(f"--- INTENTO DE REPARACIÓN: {nombre_tecnico} ---")
        
        # Definir ruta destino al inicio para usarla en lectura y escritura
        ruta_dominio = os.path.join(self.base_dominios, nombre_tecnico)
        
        # 1. Leer contexto actual
        contexto_archivos = ""
        try:
            for archivo in os.listdir(ruta_dominio):
                if archivo.endswith(".py") or archivo.endswith(".json"):
                    with open(os.path.join(ruta_dominio, archivo), "r", encoding="utf-8") as f:
                        contexto_archivos += f"\n--- ARCHIVO ACTUAL: {archivo} ---\n{f.read()}\n"
        except: pass

        # 2. Generar Corrección
        respuesta_raw = self.llm.reparar_dominio(
            descripcion_original, 
            nombre_tecnico, 
            error_log,
            contexto_archivos
        )
        
        if not respuesta_raw:
            self.logger.error("El Oráculo no pudo generar una reparación.")
            return False

        # 3. Parsear (Plan A: Estándar)
        archivos = self._parsear_respuesta_multifile(respuesta_raw)
        
        # 4. Parseo (Plan B: Heurística de Emergencia)
        if not archivos:
            self.logger.warning("Formato estándar no detectado. Intentando extracción heurística de bloques de código...")
            bloques_codigo = re.findall(r"```python\n(.*?)```", respuesta_raw, re.DOTALL)
            
            for bloque in bloques_codigo:
                if "class Adaptador" in bloque or "class KnapsackCartucho" in bloque:
                    archivos["__init__.py"] = bloque
                    self.logger.info("  -> Heurística: Identificado __init__.py")
                elif "def resolver_mochila" in bloque:
                    archivos["algoritmo_base.py"] = bloque
                    self.logger.info("  -> Heurística: Identificado algoritmo_base.py")
                elif "def generar_caso_prueba" in bloque:
                    archivos["generador_datos.py"] = bloque
                    self.logger.info("  -> Heurística: Identificado generador_datos.py")
                elif "def evaluar" in bloque:
                    archivos["evaluador_interno.py"] = bloque
                    self.logger.info("  -> Heurística: Identificado evaluador_interno.py")

        if not archivos:
            self.logger.error("No se pudieron extraer archivos válidos de la respuesta de reparación.")
            self._guardar_debug_genesis(respuesta_raw, f"{nombre_tecnico}_REPAIR_FAIL")
            return False

        # 5. Sobrescribir Archivos
        try:
            for nombre_archivo, contenido in archivos.items():
                with open(os.path.join(ruta_dominio, nombre_archivo), "w", encoding="utf-8") as f:
                    f.write(contenido)
                self.logger.info(f"  -> Archivo reparado/sobrescrito: {nombre_archivo}")
            return True
        except Exception as e:
            self.logger.error(f"Error escribiendo reparación en disco: {e}")
            return False

  
  

    def _validar_cartucho(self, nombre_tecnico: str) -> bool:
        """Intenta importar y verificar la clase del cartucho."""
        try:
            # 1. Asegurar paquete
            if not os.path.exists(os.path.join("dominios", "__init__.py")):
                with open(os.path.join("dominios", "__init__.py"), "w") as f: pass

            # 2. Limpieza agresiva de caché
            nombre_modulo = f"dominios.{nombre_tecnico}"
            if nombre_modulo in sys.modules:
                del sys.modules[nombre_modulo]
            if "dominios" in sys.modules:
                importlib.reload(sys.modules["dominios"])

            # 3. Importación
            importlib.invalidate_caches()
            modulo = importlib.import_module(nombre_modulo)
            
            # 4. Inspección (Duck Typing)
            clase_encontrada = False
            for nombre_attr in dir(modulo):
                attr = getattr(modulo, nombre_attr)
                if isinstance(attr, type) and hasattr(attr, 'evaluar_codigo'):
                    clase_encontrada = True
                    break
            
            if not clase_encontrada:
                self.logger.error(f"No se encontró una clase con 'evaluar_codigo' en {nombre_modulo}")
                return False
                
            return True

        except Exception as e:
            self.logger.error(f"Excepción durante la validación del cartucho: {e}", exc_info=True)
            return False

    def _parsear_respuesta_multifile(self, texto: str) -> Dict[str, str]:
        archivos = {}
        # Regex robusto que acepta rutas con barras
        patron = r"@@@\s*([a-zA-Z0-9_./-]+)\s*@@@\s*(.*?)\s*@@@\s*FIN_ARCHIVO\s*@@@"
        matches = re.finditer(patron, texto, re.DOTALL)
        for match in matches:
            ruta_completa = match.group(1).strip()
            nombre_archivo = os.path.basename(ruta_completa)
            
            contenido = match.group(2).strip()
            contenido = re.sub(r"^```[a-zA-Z]*\n", "", contenido)
            contenido = re.sub(r"\n```$", "", contenido)
            archivos[nombre_archivo] = contenido
        return archivos

    def _guardar_debug_genesis(self, texto: str, nombre_tecnico: str):
        timestamp = time.strftime("%H%M%S")
        filename = f"logs/debug_genesis_FAIL_{nombre_tecnico}_{timestamp}.txt"
        try:
            with open(filename, "w", encoding="utf-8") as f:
                f.write(texto)
        except: pass

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        desc = " ".join(sys.argv[1:])
        genesis = Genesis()
        genesis.crear_dominio(desc)
    else:
        print("Uso: python -m nucleo.genesis 'Descripcion'")