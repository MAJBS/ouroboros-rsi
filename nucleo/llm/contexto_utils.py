import os
import logging

def generar_contexto_string(lista_archivos: list) -> str:
    """
    Lee archivos y los formatea para el prompt.
    Maneja rutas relativas desde la raíz del proyecto.
    """
    contexto = ""
    # Asumimos que el script se ejecuta desde la raíz del proyecto
    root_dir = os.getcwd() 

    for filepath in lista_archivos:
        full_path = os.path.join(root_dir, filepath)
        try:
            if os.path.exists(full_path):
                with open(full_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                contexto += f"// Archivo: {filepath}\n```python\n{content}\n```\n\n"
            else:
                logging.warning(f"[Contexto] Archivo no encontrado: {filepath}")
        except Exception as e:
            logging.error(f"[Contexto] Error leyendo {filepath}: {e}")
            
    return contexto