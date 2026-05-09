from string import Template

# 1. Prompt Genérico (Mejora Iterativa / Creación)
# CAMBIOS:
# - Uso de etiquetas XML <contexto>, <consejos>, <feedback> para aislar secciones.
# - Pre-fill del inicio de la respuesta ([RAZONAMIENTO]) para forzar generación.
# 1. Prompt Genérico (PARIDAD FLY v3.2.4)
# Sin XML, sin pre-fill forzado, estilo "completar código".
PROMPT_AGENTE_GENERICO = Template("""
**ORDEN DIRECTA: ERES UN INGENIERO DE SOFTWARE DE ÉLITE EXPERTO EN OPTIMIZACIÓN DE ALGORITMOS. TU ÚNICA FUNCIÓN ES DEVOLVER CÓDIGO PYTHON.**

**DOMINIO:** ${nombre_dominio}
**TAREA:** ${descripcion_tarea}

**EL RIVAL A BATIR:**
Analiza el archivo `dominios/sorting/campeon.py` incluido en el contexto técnico. Tu código será medido en una carrera directa contra ese algoritmo exacto.
Para ganar, debes ser **MÁS RÁPIDO** que él manteniendo la misma correctitud.
Estudia sus debilidades (ej. overhead de llamadas recursivas, partición ineficiente) y explótalas.

---
**CONTEXTO TÉCNICO:**
${contexto_archivos}

---
**SITUACIÓN ACTUAL:**
${estado_actual}

**INFORME DE RETROALIMENTACIÓN (FEEDBACK):**
${feedback_icr}

---
**CONSEJOS DE LA MEMORIA:**
${seccion_consejos}

---
**REGLAS DE SALIDA (OBLIGATORIAS):**
1.  **NO ESCRIBAS NADA EXCEPTO EL CÓDIGO.** Sin explicaciones previas.
2.  Tu respuesta debe ser un **ÚNICO BLOQUE DE CÓDIGO** envuelto en ```python ... ```.
3.  El código debe ser **COMPLETO**.
4.  Incluye tu razonamiento como COMENTARIOS dentro del código o en un bloque `[RAZONAMIENTO]` al final.

NUEVO CÓDIGO COMPLETO Y VÁLIDO:
""")


#2. Prompt de Crossover

PROMPT_CROSSOVER = Template("""
Eres un Experto Genetista de Algoritmos.

TAREA: Crear un híbrido superior combinando dos algoritmos padres del dominio ${nombre_dominio}.

<padre_a>
${codigo_padre_a}
</padre_a>

<padre_b>
${codigo_padre_b}
</padre_b>

OBJETIVO: Fusionar las fortalezas de ambos. El resultado debe ser robusto y rápido.

Comienza tu análisis ahora:
[RAZONAMIENTO]""")
#3. Prompt de Mutación

PROMPT_MUTACION = Template("""
Eres un Experto en Micro-Optimización.

TAREA: Aplicar una mutación quirúrgica al siguiente código para resolver el feedback.

<codigo_actual>
${codigo_actual}
</codigo_actual>
<feedback>
${feedback_icr}
</feedback>

OBJETIVO: Realizar un cambio pequeño pero significativo. No reescribas todo si no es necesario.

Comienza tu análisis ahora:
[RAZONAMIENTO]""")
#4. Prompt para el Arquitecto

PROMPT_ARQUITECTO = Template("""
Rol: Arquitecto de Sistemas de IA.
Tarea: Analizar un meta-fallo y proponer un parche.

<informe_fallo>
${meta_icr_json}
</informe_fallo>

<arquitectura_actual>
${contexto_arquitectura}
</arquitectura_actual>

Genera un parche en formato SEARCH/REPLACE.

[RAZONAMIENTO]""")


# 5. Prompt de Génesis (Creación de Dominios v2.0)
PROMPT_GENESIS = Template("""
Eres el Arquitecto de Dominios de Ouroboros. Tu misión es crear un nuevo "Cartucho de Dominio" robusto y libre de errores.

SOLICITUD DEL USUARIO: "${descripcion_usuario}"

---
**CONTRATO DE INTERFAZ OBLIGATORIO (NO MODIFICAR):**
El código generado DEBE cumplir estrictamente con esta definición de clase y dataclass. NO inventes campos nuevos en ResultadoEvaluacion.

```python
@dataclass
class ResultadoEvaluacion:
    es_valido: bool          # True si corrió sin crash
    correctitud: float       # 0.0 a 1.0 (1.0 es perfecto)
    rendimiento: float       # Valor numérico (tiempo, score, precisión)
    metrica_principal: str   # Nombre de la métrica (ej: "tiempo_ms", "score")
    es_mejor_menor: bool     # True si menos es mejor (tiempo), False si más es mejor (score)
    metadata: Dict[str, Any] # Datos extra (inputs, outputs, logs)
    error: Optional[str] = None # Mensaje de error si falló

class DominioCartucho(ABC):
    @abstractmethod
    def evaluar_codigo(self, codigo: str, config_leccion: Dict[str, Any]) -> ResultadoEvaluacion:
        pass
    # ... otros métodos ...
TU TAREA:
Generar el código para el paquete dominios/${nombre_tecnico}/.

ARCHIVOS A GENERAR:

    1. __init__.py: La clase Adaptador(DominioCartucho).

        - IMPORTANTE: En evaluar_codigo, debes capturar cualquier excepción y devolver un ResultadoEvaluacion con es_valido=False y el error en error.

        - Si la ejecución es exitosa, mapea tus métricas internas a los campos correctitud y rendimiento de ResultadoEvaluacion.
        -   **IMPORTANTE:** En `obtener_archivos_contexto`, debes devolver una lista de rutas relativas **desde la raíz del proyecto**.
        -   Ejemplo CORRECTO: `return ["dominios/${nombre_tecnico}/algoritmo_base.py", ...]`
        -   Ejemplo INCORRECTO: `return ["algoritmo_base.py"]`
        -   Usa `os.path.join("dominios", "${nombre_tecnico}", "archivo.py")` para mayor seguridad.

    2. evaluador_interno.py: Lógica pura de evaluación.

        - Debe tener una función evaluar(funcion_candidata, input_test) -> dict.

    3. generador_datos.py: Generador de casos de prueba.

    4. algoritmo_base.py: Una implementación simple pero válida (ej. fuerza bruta) para empezar.

    5. `curriculum.json`:
    - **FORMATO OBLIGATORIO Y ESTRICTO:** Una LISTA de objetos JSON.
    - Cada objeto DEBE tener exactamente estas claves:
        ```json
        [
        {
            "leccion_id": "nombre_unico_nivel",
            "descripcion": "Texto descriptivo",
            "configuracion_entorno": {
                "parametro_1": 10,
                "parametro_2": "valor"
            },
            "criterio_graduacion": {
                "metrica": "nombre_metrica_principal",  // Ej: "correctitud" o "tiempo_ms"
                "umbral": 0.95,                         // Valor numérico a superar
                "optimizacion": "maximizar"             // "maximizar" o "minimizar"
            }
        }
        ]
        ```
    - NO inventes claves como "reglas" o "descripcion" dentro de criterio_graduacion. Usa solo `metrica`, `umbral` y `optimizacion`.

FORMATO DE SALIDA (MULTIFILE):
@@@ nombre_archivo @@@
contenido
@@@ FIN_ARCHIVO @@@

Comienza la generación ahora:
[RAZONAMIENTO]
""")



# 6. Prompt de Reparación de Génesis (BLINDADO CON CONTEXTO)
PROMPT_GENESIS_REPAIR = Template("""
Eres el Arquitecto de Dominios. Tu intento anterior de crear el dominio '${nombre_tecnico}' ha fallado las pruebas de integridad.

ERROR CRÍTICO DETECTADO:
${error_log}

ESTADO ACTUAL DE LOS ARCHIVOS (CÓDIGO ROTO):
${contexto_archivos}

SOLICITUD ORIGINAL:
"${descripcion_usuario}"

TU MISIÓN:
Regenerar los archivos del dominio para corregir el error.

REGLAS DE ORO (NO LAS ROMPAS):

    1. Debes generar el archivo __init__.py conteniendo la clase Adaptador que herede de nucleo.interfaz_dominio.DominioCartucho.

    2. La clase Adaptador DEBE IMPLEMENTAR OBLIGATORIAMENTE estos métodos exactos con estos tipos de retorno:

        - obtener_nombre(self) -> str

        - obtener_configuracion_tarea(self) -> dict (¡DICCIONARIO! No devuelvas una lista aquí. Devuelve {'curriculum': self.curriculum, 'descripcion': '...'})

        - obtener_codigo_base(self) -> str

        - obtener_archivos_contexto(self) -> list (Lista de strings con rutas de archivos)

        - evaluar_codigo(self, codigo: str, config_leccion: dict) -> ResultadoEvaluacion

        - verificar_regresion(self, codigo: str) -> bool

    3. El archivo __init__.py debe importar ResultadoEvaluacion y DominioCartucho correctamente.

FORMATO DE SALIDA (MULTIFILE):
@@@ init.py @@@
... código corregido ...
@@@ FIN_ARCHIVO @@@

@@@ algoritmo_base.py @@@
... código ...
@@@ FIN_ARCHIVO @@@

(Genera también evaluador_interno.py, generador_datos.py y curriculum.json si es necesario para que funcione).

Comienza la reparación ahora:
[RAZONAMIENTO]
""")