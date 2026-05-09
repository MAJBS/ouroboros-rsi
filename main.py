import importlib
import sys
from nucleo.interfaz_dominio import DominioCartucho

def cargar_dominio(nombre_carpeta: str) -> DominioCartucho:
    """
    Carga dinámicamente un dominio desde la carpeta 'dominios'.
    """
    try:
        # Importación dinámica: dominios.sorting
        modulo = importlib.import_module(f"dominios.{nombre_carpeta}")
        
        # Buscamos la clase que herede de DominioCartucho
        for atributo_nombre in dir(modulo):
            atributo = getattr(modulo, atributo_nombre)
            if isinstance(atributo, type) and issubclass(atributo, DominioCartucho) and atributo is not DominioCartucho:
                print(f"[Loader] Dominio encontrado: {atributo_nombre}")
                return atributo() # Instanciamos la clase
                
        raise ImportError(f"No se encontró una clase DominioCartucho en {nombre_carpeta}")
        
    except Exception as e:
        print(f"[Loader] Error fatal cargando dominio '{nombre_carpeta}': {e}")
        sys.exit(1)

def main():
    print("--- RSI OUROBOROS: INICIANDO SISTEMA ---")
    
    # 1. Cargar Configuración (Simulada por ahora)
    dominio_activo = "sorting"
    
    # 2. Cargar el Cartucho
    print(f"[Main] Cargando cartucho: {dominio_activo}...")
    cartucho = cargar_dominio(dominio_activo)
    
    print(f"[Main] Cartucho cargado exitosamente: {cartucho.obtener_nombre()}")
    
    # 3. Prueba de Integridad del Cartucho
    print("[Main] Ejecutando prueba de integridad del cartucho...")
    codigo_base = cartucho.obtener_codigo_base()
    print(f"  -> Código base leído ({len(codigo_base)} caracteres).")
    
    config_test = {
        "configuracion_entorno": {"array_type": "integers", "array_size": 10, "rango_numeros": [0, 100]},
        "criterio_graduacion": {"metrica": "correctitud"}
    }
    
    resultado = cartucho.evaluar_codigo(codigo_base, config_test)
    print(f"  -> Resultado evaluación base: Correctitud={resultado.correctitud}, Valido={resultado.es_valido}")
    
    if resultado.es_valido:
        print("\n[ÉXITO] El sistema ha sido refactorizado y el dominio Sorting funciona como plugin.")
    else:
        print("\n[FALLO] El dominio cargó pero la evaluación falló.")

if __name__ == "__main__":
    main()