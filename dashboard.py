import time
import pickle
import os
import sys
from rich.live import Live
from rich.table import Table
from rich.console import Console
from rich.layout import Layout
from rich.panel import Panel

# Añadir el directorio actual al path para poder cargar clases del nucleo si es necesario
sys.path.append(os.getcwd())

# Configuración
META_GUIA_FILE = "meta_guia_estado.pkl" # La MetaGuia guarda aquí por defecto
REFRESH_RATE = 2

console = Console()

def load_data():
    if not os.path.exists(META_GUIA_FILE):
        return None
    try:
        with open(META_GUIA_FILE, 'rb') as f:
            return pickle.load(f)
    except Exception:
        return None

def generate_dashboard():
    data = load_data()
    
    layout = Layout()
    layout.split_column(
        Layout(name="header", size=3),
        Layout(name="body")
    )

    layout["header"].update(Panel("[bold cyan]OUROBOROS v4.2 - Monitor de Evolución[/bold cyan]", style="on black"))

    if not data:
        layout["body"].update(Panel("Esperando datos del Orquestador...", style="yellow"))
        return layout

    # Tabla de Rendimiento por Lección
    table = Table(title="Progreso del Currículo")
    table.add_column("Lección", style="cyan")
    table.add_column("Ciclos", justify="center")
    table.add_column("Mejor Rendimiento", justify="right", style="green")
    table.add_column("Último", justify="right")
    table.add_column("Tendencia", justify="center")

    historial = data.get("historial_rendimiento", {})
    
    for leccion_id, info in historial.items():
        rendimientos = info.get("rendimientos", [])
        metrica = info.get("metrica", "N/A")
        
        if not rendimientos: continue
        
        # Filtrar infinitos
        validos = [r for r in rendimientos if r != float('inf')]
        
        if not validos:
            mejor = "N/A"
            ultimo = "N/A"
            tendencia = "-"
        else:
            es_tiempo = metrica in ["tiempo_ms", "delta_vs_campeon"]
            mejor_val = min(validos) if es_tiempo else max(validos)
            ultimo_val = validos[-1]
            
            mejor = f"{mejor_val:.4f}"
            ultimo = f"{ultimo_val:.4f}"
            
            # Tendencia
            if len(validos) > 1:
                prev = validos[-2]
                if es_tiempo:
                    if ultimo_val < prev: tendencia = "[green]▲ Mejora[/green]"
                    elif ultimo_val > prev: tendencia = "[red]▼ Empeora[/red]"
                    else: tendencia = "="
                else:
                    if ultimo_val > prev: tendencia = "[green]▲ Mejora[/green]"
                    elif ultimo_val < prev: tendencia = "[red]▼ Empeora[/red]"
                    else: tendencia = "="
            else:
                tendencia = "="

        table.add_row(leccion_id, str(len(rendimientos)), f"{mejor} {metrica}", f"{ultimo}", tendencia)

    layout["body"].update(table)
    return layout

if __name__ == "__main__":
    with Live(generate_dashboard(), refresh_per_second=REFRESH_RATE) as live:
        while True:
            live.update(generate_dashboard())
            time.sleep(1/REFRESH_RATE)