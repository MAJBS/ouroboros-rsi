import time
import numpy as np
import os
import sys

# Configurar paths
sys.path.append(os.getcwd())

from dominios.sorting.campeon import sort_algorithm as campeon_real
from dominios.sorting import DominioSorting

def benchmark_fly_style(arr):
    """Simula la ejecución directa de Fly."""
    start = time.perf_counter()
    campeon_real(list(arr))
    return (time.perf_counter() - start) * 1000

def benchmark_ouroboros_style(dominio, codigo_campeon, config):
    """Simula la ejecución a través de toda la maquinaria de Ouroboros."""
    # Ouroboros devuelve un objeto con 'tiempo_ms' ya calculado internamente
    resultado = dominio.evaluar_codigo(codigo_campeon, config)
    return resultado.metadata['raw_result'].get('tiempo_ms', float('inf'))

def main():
    print("--- CALIBRACIÓN DE OVERHEAD: FLY vs OUROBOROS ---")
    
    # 1. Preparar Datos
    size = 10000
    arr = np.random.randint(0, 100000, size=size).tolist()
    print(f"Array de prueba: {size} elementos (Aleatorio)")

    # 2. Leer el código del campeón para pasárselo a Ouroboros como si fuera un candidato
    with open("dominios/sorting/campeon.py", "r", encoding="utf-8") as f:
        codigo_campeon = f.read()
        # Truco: Renombrar la función interna si es necesario, o asumir que el evaluador la encuentra
        # En campeon.py se llama sort_algorithm, así que está bien.

    # 3. Medir Fly (Directo)
    tiempos_fly = []
    for _ in range(5):
        t = benchmark_fly_style(arr)
        tiempos_fly.append(t)
    avg_fly = sum(tiempos_fly) / len(tiempos_fly)
    print(f"Tiempo Fly (Directo): {avg_fly:.4f} ms")

    # 4. Medir Ouroboros (Capas)
    dominio = DominioSorting()
    # Forzamos configuración para que use el array que queremos (hackeando el generador interno o confiando en el promedio)
    # Como evaluar_codigo genera su propio array, no podemos pasarle 'arr' directamente.
    # PERO, podemos ver si el 'tiempo_campeon_ms' que reporta Ouroboros es consistente con el 'tiempo_ms' del candidato (que es el mismo código).
    
    print("\nEjecutando Ouroboros (esto corre el candidato Y el campeón internamente)...")
    
    config = {
        "leccion_id": "test",
        "configuracion_entorno": {"array_type": "integers", "array_size": size, "rango_numeros": [0, 100000]},
        "criterio_graduacion": {"metrica": "tiempo_ms"},
        "dry_run": True # Para no afectar estado
    }
    
    # Ejecutamos varias veces
    tiempos_ouro_candidato = []
    tiempos_ouro_campeon_interno = []
    
    for _ in range(5):
        res = dominio.evaluar_codigo(codigo_campeon, config)
        raw = res.metadata['raw_result']
        tiempos_ouro_candidato.append(raw.get('tiempo_ms'))
        tiempos_ouro_campeon_interno.append(raw.get('tiempo_campeon_ms'))

    avg_ouro_cand = sum(tiempos_ouro_candidato) / len(tiempos_ouro_candidato)
    avg_ouro_camp = sum(tiempos_ouro_campeon_interno) / len(tiempos_ouro_campeon_interno)

    print(f"Tiempo Ouroboros (Candidato = Campeón): {avg_ouro_cand:.4f} ms")
    print(f"Tiempo Ouroboros (Campeón Interno):     {avg_ouro_camp:.4f} ms")

    print("\n--- ANÁLISIS ---")
    delta_interno = avg_ouro_cand - avg_ouro_camp
    print(f"Delta Ouroboros (Candidato - Campeón): {delta_interno:.4f} ms")
    
    if abs(delta_interno) > 5.0: # 5ms de tolerancia
        print("🚨 ALERTA: Hay una discrepancia significativa.")
        print("El sistema está penalizando al código generado (Candidato) frente al nativo (Campeón).")
        print("Esto explica por qué nunca gana: corre con pesas en los tobillos.")
    else:
        print("✅ CALIBRACIÓN OK: No hay overhead significativo estructural.")

if __name__ == "__main__":
    main()