import logging
import sys
import os
from datetime import datetime
import warnings

# Suprimir warnings de librerías externas
warnings.filterwarnings("ignore", category=FutureWarning)

_LOGGING_CONFIGURADO = False

def setup_logging():
    global _LOGGING_CONFIGURADO
    if _LOGGING_CONFIGURADO:
        return

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    os.makedirs("logs", exist_ok=True)

    # --- 1. Logger de Depuración (La Caja Negra - Todo) ---
    log_filename_debug = f"logs/entrenamiento_debug_{timestamp}.log"
    debug_formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    
    debug_handler = logging.FileHandler(log_filename_debug, encoding='utf-8')
    debug_handler.setFormatter(debug_formatter)
    debug_handler.setLevel(logging.DEBUG)
    
    # Configurar Root Logger para capturar todo en el archivo de debug
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    root_logger.addHandler(debug_handler)

    # --- 2. Logger de Resumen (Los Logros - Hitos) ---
    log_filename_summary = f"logs/resumen_aprendizaje_{timestamp}.log"
    summary_formatter = logging.Formatter('%(asctime)s - %(message)s') # Formato limpio para lectura humana
    
    summary_file_handler = logging.FileHandler(log_filename_summary, encoding='utf-8')
    summary_file_handler.setFormatter(summary_formatter)
    summary_file_handler.setLevel(logging.INFO)
    
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(summary_formatter)
    console_handler.setLevel(logging.INFO)
    
    # Logger específico para hitos
    summary_logger = logging.getLogger('resumen')
    summary_logger.setLevel(logging.INFO)
    summary_logger.addHandler(summary_file_handler)
    summary_logger.addHandler(console_handler)
    summary_logger.propagate = False # No duplicar en root

    # --- 3. Silenciar Ruidosos ---
    logging.getLogger('huggingface_hub').setLevel(logging.WARNING)
    logging.getLogger('sentence_transformers').setLevel(logging.WARNING)
    logging.getLogger('transformers').setLevel(logging.WARNING)
    logging.getLogger('torch').setLevel(logging.WARNING)
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    
    _LOGGING_CONFIGURADO = True
    
    # Mensaje inicial en ambos logs
    root_logger.info(f"Logging iniciado. Debug: {log_filename_debug}")
    summary_logger.info(f"=== BITÁCORA DE VUELO OUROBOROS: {timestamp} ===")
    summary_logger.info(f"Log de Hitos Críticos: HoF, Contenders, Estrategias y Auto-Reparación.\n")