import os
import shutil
from pathlib import Path

# --- CONFIGURACIÓN DE LIMPIEZA ---

# 1. Archivos de desarrollo/basura a eliminar por completo
ARCHIVOS_A_ELIMINAR = [
    "1.empty.py",
    "debug_imports.py",
    "debug_prompt.py",
    "fix_sorting_imports.py",
    "migrar_estructura.py",
    "MEJORAS PARA LLEGAR A V3.0.txt",
    "limpiar_todo.bat",
    "meta_guia_estado.pkl",
    "debug_last_prompt.txt"
]

# 2. Carpetas cuyo CONTENIDO debe borrarse (pero la carpeta debe existir)
CARPETAS_A_VACIAR = [
    "logs",
    "architecture_history",
    "data_factory/raw_logs",
    "data_factory/datasets",
    "nucleo/memoria"
]

# 3. Extensiones y nombres de carpetas a purgar recursivamente en todo el proyecto
EXTENSIONES_BASURA = [".pyc", ".bak", ".pkl", ".faiss", ".log"]
CARPETAS_BASURA = ["__pycache__"]
ARCHIVOS_GENERADOS = ["algoritmo_candidato.py"]

def limpiar_proyecto():
    print("🧹 INICIANDO LIMPIEZA PROFUNDA PARA GITHUB 🧹\n")
    base_dir = Path(".")

    # --- PASO 1: Proteger el .env ---
    env_path = base_dir / ".env"
    env_example_path = base_dir / ".env.example"
    if env_path.exists():
        print("[SEGURIDAD] Archivo .env detectado.")
        if not env_example_path.exists():
            with open(env_example_path, "w", encoding="utf-8") as f:
                f.write("GOOGLE_API_KEYS=tu_clave_aqui,tu_segunda_clave_aqui\n")
            print("  ✅ Creado .env.example de plantilla.")
        
        # Renombramos el .env temporalmente para que no se suba por error si falla el gitignore
        env_backup = base_dir / ".env.local_backup"
        env_path.rename(env_backup)
        print("  ✅ .env renombrado a .env.local_backup (¡NO LO SUBAS A GITHUB!).")
        print("  ⚠️  Recuerda volver a llamarlo .env cuando vayas a ejecutar el código localmente.\n")

    # --- PASO 2: Eliminar archivos específicos ---
    print("[LIMPIEZA] Eliminando scripts de desarrollo y notas...")
    for archivo in ARCHIVOS_A_ELIMINAR:
        ruta = base_dir / archivo
        if ruta.exists():
            ruta.unlink()
            print(f"  🗑️  Eliminado: {archivo}")

    # --- PASO 3: Vaciar carpetas de logs y memoria ---
    print("\n[LIMPIEZA] Vaciando historiales, logs y memoria del agente...")
    for carpeta in CARPETAS_A_VACIAR:
        ruta = base_dir / carpeta
        if ruta.exists() and ruta.is_dir():
            for item in ruta.iterdir():
                if item.is_file():
                    item.unlink()
                elif item.is_dir():
                    shutil.rmtree(item)
            # Crear un .gitkeep para que Git suba la carpeta vacía
            (ruta / ".gitkeep").touch()
            print(f"  🧹 Vaciada: {carpeta}/")

    # --- PASO 4: Limpiar Hall of Fame y Contenders en todos los dominios ---
    print("\n[LIMPIEZA] Reseteando Hall of Fame y Contenders de los dominios...")
    dominios_dir = base_dir / "dominios"
    if dominios_dir.exists():
        for dominio in dominios_dir.iterdir():
            if dominio.is_dir() and not dominio.name.startswith("__"):
                for subcarpeta in ["hall_of_fame", "contenders"]:
                    ruta_sub = dominio / subcarpeta
                    if ruta_sub.exists():
                        for item in ruta_sub.iterdir():
                            if item.is_file() and item.name != ".gitkeep":
                                item.unlink()
                        (ruta_sub / ".gitkeep").touch()
                        print(f"  🧹 Vaciada: dominios/{dominio.name}/{subcarpeta}/")

    # --- PASO 5: Purga recursiva (__pycache__, .bak, candidatos) ---
    print("\n[LIMPIEZA] Purgando cachés y archivos temporales en todo el proyecto...")
    for root, dirs, files in os.walk(base_dir):
        root_path = Path(root)
        
        # Ignorar carpeta .git si ya existe
        if ".git" in root_path.parts:
            continue

        # Borrar carpetas basura (__pycache__)
        for d in list(dirs): # Usar list() para poder modificar dirs mientras iteramos
            if d in CARPETAS_BASURA:
                shutil.rmtree(root_path / d)
                dirs.remove(d)
                print(f"  🔥 Eliminado: {root_path / d}")

        # Borrar archivos basura
        for f in files:
            file_path = root_path / f
            if file_path.suffix in EXTENSIONES_BASURA or f in ARCHIVOS_GENERADOS:
                file_path.unlink()
                print(f"  🗑️  Eliminado: {file_path}")

    print("\n✨ LIMPIEZA COMPLETADA. EL PROYECTO ESTÁ LISTO PARA GITHUB ✨")

if __name__ == "__main__":
    limpiar_proyecto()