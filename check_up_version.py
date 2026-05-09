# check_up_version.py
import unified_planning
import unified_planning.engines
import unified_planning.shortcuts

print("--- Verificando la versión y estructura de 'unified-planning' ---")

try:
    # 1. Imprimir la versión instalada
    print(f"Versión de unified-planning: {unified_planning.__version__}")

    # 2. Listar el contenido del módulo 'engines'
    print("\nContenido de 'unified_planning.engines':")
    engine_contents = [item for item in dir(unified_planning.engines) if not item.startswith('__')]
    print(engine_contents)
    
    # 3. Listar el contenido del módulo 'shortcuts'
    print("\nContenido de 'unified_planning.shortcuts':")
    shortcuts_contents = [item for item in dir(unified_planning.shortcuts) if not item.startswith('__')]
    print(shortcuts_contents)


except Exception as e:
    print(f"\nOcurrió un error al inspeccionar la librería: {e}")

print("\n--- Verificación finalizada ---")