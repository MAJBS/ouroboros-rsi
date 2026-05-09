from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

@dataclass
class ResultadoEvaluacion:
    """Formato universal de respuesta de un dominio al núcleo."""
    es_valido: bool          # ¿Compila y corre?
    correctitud: float       # 0.0 a 1.0
    rendimiento: float       # Valor numérico (ms, score, etc.)
    metrica_principal: str   # Nombre de la métrica (ej: "tiempo_ms")
    es_mejor_menor: bool     # True si menos es mejor (tiempo), False si más es mejor (score)
    metadata: Dict[str, Any] # Datos extra para el dataset (inputs, outputs, error logs)
    error: Optional[str] = None

class DominioCartucho(ABC):
    """
    Contrato que todo cartucho debe firmar.
    El Núcleo solo interactúa con métodos de esta clase.
    """

    @abstractmethod
    def obtener_nombre(self) -> str:
        """Ej: 'sorting_v1'"""
        pass

    @abstractmethod
    def obtener_configuracion_tarea(self) -> Dict[str, Any]:
        """Devuelve el currículo o configuración actual del dominio."""
        pass

    @abstractmethod
    def obtener_codigo_base(self) -> str:
        """Devuelve el código inicial o plantilla para empezar."""
        pass

    @abstractmethod
    def obtener_archivos_contexto(self) -> List[str]:
        """Lista de rutas de archivos que el LLM debe leer para entender el dominio."""
        pass

    @abstractmethod
    def evaluar_codigo(self, codigo: str, config_leccion: Dict) -> ResultadoEvaluacion:
        """
        Ejecuta el código en el entorno del dominio.
        """
        pass

    @abstractmethod
    def verificar_regresion(self, codigo: str) -> bool:
        """Ejecuta la suite completa de pruebas para asegurar estabilidad."""
        pass