# meta_tests/test_maestro.py

import os
import json
import pytest

# Para que pytest pueda encontrar los módulos del proyecto, añadimos la raíz al path
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from maestro import Maestro

# --- Archivos Falsos para las Pruebas ---

@pytest.fixture(scope="module")
def setup_test_environment():
    """Crea archivos falsos necesarios para las pruebas y los limpia después."""
    # Crear un currículo falso
    curriculum_falso = [{
        "leccion_id": "test_leccion",
        "descripcion": "Test",
        "configuracion_entorno": {},
        "criterio_graduacion": {"metrica": "correctitud", "umbral": 1.0},
        "pruebas_regresion": []
    }]
    with open("curriculum_falso.json", "w") as f:
        json.dump(curriculum_falso, f)

    # Crear un Hall of Fame falso
    os.makedirs("hall_of_fame_test", exist_ok=True)

    yield # Aquí es donde se ejecutan las pruebas

    # Limpieza después de las pruebas
    os.remove("curriculum_falso.json")
    os.rmdir("hall_of_fame_test")

def test_maestro_initialization(setup_test_environment):
    """Prueba que la clase Maestro se puede inicializar sin errores."""
    try:
        maestro = Maestro("curriculum_falso.json")
        assert maestro is not None, "La instancia de Maestro no debería ser None"
        assert maestro.leccion_actual_idx == 0, "El índice de la lección debería empezar en 0"
    except Exception as e:
        pytest.fail(f"La inicialización de Maestro falló con una excepción: {e}")

def test_maestro_methods_exist(setup_test_environment):
    """Prueba que los métodos esenciales de la API de Maestro existen."""
    maestro = Maestro("curriculum_falso.json")
    
    # Lista de métodos que deben existir
    metodos_esenciales = [
        "recordar_episodio",
        "consolidar_sabiduria",
        "obtener_leccion_actual",
        "ejecutar_suite_regresion",
        "obtener_consejo_estrategico",
        "promover_al_hall_of_fame"
    ]
    
    for metodo in metodos_esenciales:
        assert hasattr(maestro, metodo), f"El método '{metodo}' falta en la clase Maestro."
        assert callable(getattr(maestro, metodo)), f"'{metodo}' debería ser un método llamable."