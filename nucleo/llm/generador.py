import logging
import os
import re
import json
import time
import google.generativeai as genai
from dotenv import load_dotenv
from google.api_core import exceptions as google_exceptions
from typing import Optional, Tuple, List



# Importamos los prompts y utilidades
from .prompts import (
    PROMPT_AGENTE_GENERICO, 
    PROMPT_CROSSOVER, 
    PROMPT_MUTACION, 
    PROMPT_ARQUITECTO,
    PROMPT_GENESIS,
    PROMPT_GENESIS_REPAIR# <--- NUEVO IMPORT
)
from .contexto_utils import generar_contexto_string

load_dotenv()

class GeneradorCodigoLLM:
    def __init__(self):
        self.logger = logging.getLogger('oraculo_llm')
        self.api_keys = self._cargar_claves()
        self.clave_actual_idx = 0
        self.model = None
        
        # Configuración de Debugging Forense
        self.debug_dir = "logs/debug_prompts"
        os.makedirs(self.debug_dir, exist_ok=True)
        
        if not self.api_keys:
            self.logger.warning("[Oráculo] ADVERTENCIA: No se encontraron claves API.")
        else:
            self._configurar_modelo()

    def _cargar_claves(self) -> List[str]:
        keys_str = os.getenv("GOOGLE_API_KEYS")
        return [key.strip() for key in keys_str.split(',')] if keys_str else []

    def _configurar_modelo(self):
        if not self.api_keys: return
        try:
            key = self.api_keys[self.clave_actual_idx]
            genai.configure(api_key=key)
            self.model = genai.GenerativeModel('gemini-2.5-flash') 
            self.logger.info(f"[Oráculo] Modelo configurado con clave #{self.clave_actual_idx} (Gemini 2.5 flash)")
        except Exception as e:
            self.logger.error(f"[Oráculo] Error fatal configurando modelo: {e}")

    def _rotar_clave(self):
        self.clave_actual_idx = (self.clave_actual_idx + 1) % len(self.api_keys)
        self.logger.warning(f"[Oráculo] Límite alcanzado. Rotando a clave API #{self.clave_actual_idx}")
        self._configurar_modelo()

    def _registrar_caja_negra(self, prompt: str, response_text: Optional[str], error: Optional[str] = None):
        """
        Guarda la interacción completa en un archivo único para auditoría forense.
        """
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        filename = os.path.join(self.debug_dir, f"interaction_{timestamp}.txt")
        
        try:
            with open(filename, "w", encoding="utf-8") as f:
                f.write("=== PROMPT ENVIADO ===\n")
                f.write(prompt)
                f.write("\n\n=== RESPUESTA RECIBIDA ===\n")
                if response_text:
                    f.write(response_text)
                else:
                    f.write("[SIN RESPUESTA / NULL]")
                
                if error:
                    f.write(f"\n\n=== ERROR REGISTRADO ===\n{error}")
        except Exception as e:
            self.logger.error(f"No se pudo guardar log de caja negra: {e}")

    def _llamar_api(self, prompt: str) -> Optional[str]:
        """
        Ejecuta la llamada a la API con reintentos, manejo de cuotas y TELEMETRÍA TOTAL.
        """
        if not self.model: 
            self.logger.error("[Oráculo] Intento de llamada sin modelo configurado.")
            return None
            
        self._registrar_caja_negra(prompt, None) # Registro inicial
            
        intentos = 0
        max_intentos = 3
        start_time = time.time()
        
        self.logger.info(f"[Oráculo] Enviando solicitud al LLM ({len(prompt)} caracteres)...")
        
        while intentos < max_intentos:
            try:
                generation_config = genai.types.GenerationConfig(
                    candidate_count=1,
                    temperature=0.4,
                    top_p=0.95
                )
                
                response = self.model.generate_content(prompt, generation_config=generation_config)
                req_duration = time.time() - start_time
                
                # --- ESTRATEGIA HÍBRIDA ROBUSTA ---
                texto_final = None
                
                # 1. Intento Directo
                try:
                    if response.text:
                        texto_final = response.text
                except ValueError:
                    pass

                # 2. Inspección Forense (Plan B)
                if not texto_final and response.candidates:
                    candidate = response.candidates[0]
                    finish_reason = "Unknown"
                    if hasattr(candidate, 'finish_reason'):
                        finish_reason = candidate.finish_reason.name
                    
                    if finish_reason == "SAFETY":
                        self.logger.warning(f"[Oráculo] BLOQUEO DE SEGURIDAD. Razón: {finish_reason}")
                        self._registrar_caja_negra(prompt, None, error=f"SAFETY BLOCK: {finish_reason}")
                        return None
                    
                    if finish_reason == "STOP":
                        if candidate.content and candidate.content.parts:
                            try:
                                texto_final = candidate.content.parts[0].text
                            except: pass
                        
                        if texto_final is None:
                            texto_final = "" # Vacío válido
                            self.logger.warning("[Oráculo] Razón STOP pero contenido vacío.")
                    else:
                        self.logger.warning(f"[Oráculo] Respuesta incompleta. Razón: {finish_reason}")

                # --- ÉXITO ---
                if texto_final is not None:
                    preview = texto_final[:100].replace('\n', ' ')
                    self.logger.info(f"[Oráculo] Respuesta recibida en {req_duration:.2f}s. Preview: '{preview}...'")
                    self._registrar_caja_negra(prompt, texto_final)
                    return texto_final
                
                # Si llegamos aquí, falló la extracción
                self.logger.warning("[Oráculo] No se pudo extraer texto válido de la respuesta.")
                return None

            except google_exceptions.ResourceExhausted:
                self.logger.warning(f"[Oráculo] Quota Exceeded (Intento {intentos+1}). Rotando clave...")
                self._rotar_clave()
                time.sleep(2)
                intentos += 1
            except Exception as e:
                self.logger.error(f"[Oráculo] Error API (Intento {intentos+1}): {str(e)}")
                self._registrar_caja_negra(prompt, None, error=str(e))
                time.sleep(1)
                intentos += 1
        
        self.logger.error("[Oráculo] Fallo tras todos los reintentos.")
        return None

    def _procesar_respuesta(self, texto_raw: str) -> Tuple[str, str]:
        """Extrae (Código, Razonamiento) del texto crudo."""
        if not texto_raw:
            return "", "Error: Respuesta vacía"

        razonamiento = "No especificado"
        codigo = texto_raw

        # 1. Buscar bloque de razonamiento explícito [RAZONAMIENTO]...[/RAZONAMIENTO]
        match_razon = re.search(r"\[RAZONAMIENTO\](.*?)\[/RAZONAMIENTO\]", texto_raw, re.DOTALL)
        if match_razon:
            razonamiento = match_razon.group(1).strip()
            codigo = texto_raw.replace(match_razon.group(0), "")
        
        # 2. Buscar bloque de código Markdown ```python ... ```
        match_code = re.search(r"```python\n(.*?)```", codigo, re.DOTALL)
        if match_code:
            codigo = match_code.group(1).strip()
        else:
            codigo = codigo.replace("```python", "").replace("```", "").strip()

        return codigo, razonamiento

    def _cargar_contexto_fallos_arquitectonicos(self) -> str:
        path = "nucleo/memoria/memoria_arquitectonica.json"
        if not os.path.exists(path):
            return "No hay registros de fallos previos."
        try:
            with open(path, 'r', encoding='utf-8') as f:
                historial = json.load(f)
            if not historial: return "No hay registros de fallos previos."
            contexto = "### LECCIONES APRENDIDAS:\n"
            for i, fallo in enumerate(historial[-3:], 1): 
                contexto += f"--- Fallo #{i} ---\nError: {fallo.get('error_aplicacion')}\n\n"
            return contexto
        except Exception:
            return ""

    # --- MÉTODOS PÚBLICOS ---

    def generar_solucion(self, dominio_config: dict, archivos_contexto: list, feedback: str, consejos: list = None, codigo_referencia: str = None) -> Tuple[Optional[str], Optional[str]]:
        contexto_str = generar_contexto_string(archivos_contexto)
        
        consejos_str = ""
        if consejos:
            consejos_str = "TÉCNICAS RECOMENDADAS:\n"
            for c in consejos:
                consejos_str += f"- {c.nombre}: {c.descripcion}\n"
                if hasattr(c, 'fragmento_codigo') and c.fragmento_codigo:
                    codigo_ejemplo = c.fragmento_codigo
                    if len(codigo_ejemplo) > 500:
                        codigo_ejemplo = codigo_ejemplo[:500] + "\n... (código truncado) ..."
                    consejos_str += f"  Ejemplo Breve:\n```python\n{codigo_ejemplo}\n```\n"

        estado_actual_str = "Ver feedback adjunto."
        if codigo_referencia:
            estado_actual_str += "\n\n=== CÓDIGO DEL INTENTO ANTERIOR (REFERENCIA) ===\n"
            estado_actual_str += "Este es el código que generó el feedback actual. Úsalo para entender qué falló.\n"
            estado_actual_str += "```python\n" + codigo_referencia + "\n```"

        prompt = PROMPT_AGENTE_GENERICO.safe_substitute(
            nombre_dominio=dominio_config.get("nombre", "Desconocido"),
            descripcion_tarea=dominio_config.get("descripcion", "Optimizar código"),
            contexto_archivos=contexto_str,
            estado_actual=estado_actual_str,
            feedback_icr=feedback,
            seccion_consejos=consejos_str
        )

        raw_response = self._llamar_api(prompt)
        if not raw_response: return None, None
        return self._procesar_respuesta(raw_response)

    def generar_crossover(self, dominio_nombre: str, codigo_padre_a: str, codigo_padre_b: str) -> Tuple[Optional[str], Optional[str]]:
        self.logger.info("[Oráculo] Iniciando Crossover Genético...")
        prompt = PROMPT_CROSSOVER.safe_substitute(
            nombre_dominio=dominio_nombre,
            codigo_padre_a=codigo_padre_a,
            codigo_padre_b=codigo_padre_b
        )
        raw_response = self._llamar_api(prompt)
        if not raw_response: return None, None
        return self._procesar_respuesta(raw_response)

    def generar_mutacion(self, codigo_actual: str, feedback: str) -> Tuple[Optional[str], Optional[str]]:
        self.logger.info("[Oráculo] Iniciando Mutación Quirúrgica...")
        prompt = PROMPT_MUTACION.safe_substitute(
            codigo_actual=codigo_actual,
            feedback_icr=feedback
        )
        raw_response = self._llamar_api(prompt)
        if not raw_response: return None, None
        return self._procesar_respuesta(raw_response)

    def generar_parche_arquitectura(self, meta_icr: dict) -> Optional[str]:
        self.logger.critical("[Oráculo] ¡SOLICITUD DE ARQUITECTO RECIBIDA!")
        
        archivos_nucleo = [
            "nucleo/orquestador.py",
            "nucleo/maestro.py",
            "nucleo/meta_guia.py",
            "nucleo/llm/generador.py",
            "nucleo/interfaz_dominio.py"
        ]
        contexto_arq = generar_contexto_string(archivos_nucleo)
        contexto_fallos = self._cargar_contexto_fallos_arquitectonicos()

        prompt = PROMPT_ARQUITECTO.safe_substitute(
            meta_icr_json=json.dumps(meta_icr, indent=2),
            contexto_arquitectura=contexto_arq,
            contexto_fallos_arquitectonicos=contexto_fallos
        )

        return self._llamar_api(prompt)

    def generar_nuevo_dominio(self, descripcion_usuario: str, nombre_tecnico: str) -> str:
        """
        Genera el código fuente completo para un nuevo dominio.
        """
        self.logger.info(f"[Oráculo] Iniciando GÉNESIS para: {nombre_tecnico}")
        
        prompt = PROMPT_GENESIS.safe_substitute(
            descripcion_usuario=descripcion_usuario,
            nombre_tecnico=nombre_tecnico
        )
        
        # Llamada directa porque esperamos un formato multifile especial, no código+razonamiento estándar
        return self._llamar_api(prompt)
    

    def reparar_dominio(self, descripcion_usuario: str, nombre_tecnico: str, error_log: str, contexto_archivos: str) -> str:
        """
        Solicita al LLM que arregle un dominio roto basándose en el log de error.
        """
        self.logger.warning(f"[Oráculo] Iniciando REPARACIÓN DE GÉNESIS para: {nombre_tecnico}")
        
        prompt = PROMPT_GENESIS_REPAIR.safe_substitute(
            descripcion_usuario=descripcion_usuario,
            nombre_tecnico=nombre_tecnico,
            error_log=error_log,
            contexto_archivos=contexto_archivos # <--- INYECCIÓN
        )
        
        return self._llamar_api(prompt)