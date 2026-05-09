# escaner_cerebral.py

import pickle
import os
import numpy as np
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.syntax import Syntax
import json 

# Necesitamos las definiciones de las clases para que pickle pueda deserializar los objetos
from memoria_largo_plazo import MallaDeConocimiento, NodoEstrategia, NodoEpisodio

# --- CONFIGURACIÓN ---
MEMORIA_FILE = "memoria.pkl"
# ---------------------

console = Console()

def _convertir_a_json_serializable(obj):
    """
    Recorre recursivamente un objeto (diccionario/lista) y convierte
    valores no serializables por JSON (como float('inf')) a strings.
    """
    if isinstance(obj, dict):
        return {k: _convertir_a_json_serializable(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [_convertir_a_json_serializable(elem) for elem in obj]
    elif isinstance(obj, float) and (obj == float('inf') or obj == float('-inf')):
        return str(obj)
    return obj

def escanear_cerebro():
    """
    Carga y visualiza el contenido de la Malla de Conocimiento del RSI.
    """
    console.print(Panel("[bold cyan]🧠 Escáner Cerebral del RSI 'Fly' 🧠[/bold cyan]", expand=False))

    if not os.path.exists(MEMORIA_FILE):
        console.print(f"[bold red]Error:[/bold red] No se encontró el archivo de memoria '{MEMORIA_FILE}'.")
        return

    # El bloque try...except es fundamental para manejar errores si el archivo de memoria
    # está corrupto o es ilegible, evitando que el programa crashee.
    try:
        # Cargamos solo los datos de los nodos, no necesitamos los índices FAISS para esta visualización
        with open(MEMORIA_FILE, 'rb') as f:
            datos_cargados = pickle.load(f)
        
        estrategias = datos_cargados.get("estrategias", {})
        episodios = datos_cargados.get("episodios", {})
        
        console.print(f"\n[green]Análisis General de la Memoria:[/green]")
        console.print(f"  - Número total de Estrategias (Conceptos): [bold]{len(estrategias)}[/bold]")
        console.print(f"  - Número total de Episodios (Recuerdos): [bold]{len(episodios)}[/bold]")

        if not estrategias:
            console.print("\n[yellow]La memoria de estrategias está vacía. El sistema aún no ha abstraído ningún concepto.[/yellow]")
            return

        # --- Visualización de Estrategias ---
        console.print("\n\n[bold magenta]=== Malla de Estrategias (Conceptos Aprendidos) ===[/bold magenta]")
        
        # Ordenar estrategias por importancia
        estrategias_ordenadas = sorted(estrategias.values(), key=lambda s: s.importancia, reverse=True)

        for i, strat in enumerate(estrategias_ordenadas):
            panel_content = f"[bold]Nombre:[/bold] {strat.nombre}\n"
            panel_content += f"[bold]ID:[/bold] {strat.id}\n"
            panel_content += f"[bold]Importancia:[/bold] {strat.importancia:.2f}\n"
            panel_content += f"[bold]Descripción:[/bold] {strat.descripcion}\n"
            panel_content += f"[bold]Contextos de Aplicación:[/bold] {', '.join(strat.contexto_aplicacion)}\n"
            panel_content += f"[bold]Nº de Evidencias:[/bold] {len(strat.episodios_evidencia)}\n"
            
            # Mostrar el fragmento de código con resaltado de sintaxis
            code_panel = Panel(
                Syntax(strat.fragmento_codigo, "python", theme="monokai", line_numbers=True),
                title="[yellow]Fragmento de Código de Ejemplo[/yellow]",
                border_style="yellow"
            )
            
            # Procesar el ICR para hacerlo serializable antes de pasarlo a json.dumps
            icr_serializable = _convertir_a_json_serializable(strat.genealogia_icr)
            icr_panel = Panel(
                Syntax(json.dumps(icr_serializable, indent=2), "json", theme="monokai"),
                title="[red]ICR de Origen (Genealogía)[/red]",
                border_style="red"
            )

            console.print(Panel(panel_content, title=f"[cyan]Estrategia #{i+1}[/cyan]", border_style="cyan"))
            console.print(code_panel)
            console.print(icr_panel)
            console.print("-" * 80)

    except Exception as e:
        console.print(f"[bold red]Error al escanear el cerebro:[/bold red] {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    escanear_cerebro()