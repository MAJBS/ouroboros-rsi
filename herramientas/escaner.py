import pickle
import os
import sys
import json
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.tree import Tree

# Hack para importar módulos del núcleo desde una subcarpeta
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Importar las clases para que Pickle pueda deserializar
from nucleo.memoria.rag_engine import NodoEpisodio, NodoEstrategia

MEMORIA_PATH = os.path.join("nucleo", "memoria", "memoria.pkl")
console = Console()

def cargar_memoria():
    if not os.path.exists(MEMORIA_PATH):
        console.print(f"[red]No se encontró memoria en {MEMORIA_PATH}[/red]")
        return None
    try:
        with open(MEMORIA_PATH, 'rb') as f:
            return pickle.load(f)
    except Exception as e:
        console.print(f"[red]Error cargando memoria: {e}[/red]")
        return None

def visualizar():
    data = cargar_memoria()
    if not data: return

    estrategias = data.get("estrategias", {})
    episodios = data.get("episodios", {})

    console.print(Panel(f"[bold cyan]🧠 CEREBRO DE OUROBOROS[/bold cyan]\nEstrategias: {len(estrategias)} | Episodios: {len(episodios)}"))

    # Árbol de Estrategias
    tree = Tree("[bold magenta]Estrategias Cristalizadas[/bold magenta]")
    
    # Ordenar por importancia
    sorted_strats = sorted(estrategias.values(), key=lambda x: x.importancia, reverse=True)

    for strat in sorted_strats:
        node_text = f"[bold]{strat.nombre}[/bold] (Imp: {strat.importancia:.2f})"
        node = tree.add(node_text)
        node.add(f"[italic]{strat.descripcion}[/italic]")
        
        if strat.fragmento_codigo:
            code_syntax = Syntax(strat.fragmento_codigo, "python", theme="monokai", line_numbers=False)
            node.add(code_syntax)

    console.print(tree)

if __name__ == "__main__":
    visualizar()