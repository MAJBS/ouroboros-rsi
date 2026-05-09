import sys
import logging
import os

# Lista de módulos en orden de dependencia (de menor a mayor)
# ACTUALIZADO PARA ESTRUCTURA OUROBOROS
MODULOS_NUCLEO = [
    "nucleo.interfaz_dominio",
    "nucleo.memoria.geometra",
    "nucleo.memoria.rag_engine",
    "nucleo.llm.prompts",
    "nucleo.llm.contexto_utils",
    "nucleo.llm.generador",
    "nucleo.meta_guia",
    "nucleo.aplicador_parches",
    "nucleo.maestro",
    "nucleo.orquestador"
]

def recargar_modulos_nucleo(archivos_modificados: list):
    """
    Realiza una recarga profunda de los módulos del núcleo.
    """
    logger = logging.getLogger('recarga')
    logger.info("[Recarga] Iniciando recarga de arquitectura...")

    # Convertir rutas de archivo a nombres de módulo aproximados para detectar cambios
    # Ej: "nucleo/maestro.py" -> "nucleo.maestro"
    nombres_modificados = set()
    for f in archivos_modificados:
        nombre = f.replace(".py", "").replace("/", ".").replace("\\", ".")
        nombres_modificados.add(nombre)

    modulos_a_recargar = set()
    recarga_activada = False
    
    for modulo in MODULOS_NUCLEO:
        # Si el módulo está en la lista de modificados O si ya activamos la cascada
        if any(m in modulo for m in nombres_modificados):
            recarga_activada = True
        
        if recarga_activada:
            modulos_a_recargar.add(modulo)

    if not modulos_a_recargar:
        logger.warning("[Recarga] No se identificaron módulos del núcleo para recargar.")
        return

    # Eliminar de sys.modules en orden inverso
    modulos_para_eliminar = [m for m in reversed(MODULOS_NUCLEO) if m in modulos_a_recargar]
    
    for module_name in modulos_para_eliminar:
        if module_name in sys.modules:
            del sys.modules[module_name]
            logger.info(f"  -> Módulo '{module_name}' eliminado de caché.")

    logger.info("[Recarga] Módulos eliminados. La re-importación ocurrirá automáticamente.")