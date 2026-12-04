from pathlib import Path
import csv

def initialize_metrics(model):
    """Inicializa el registro de visitas y transiciones del modelo."""
    from .agent import Road, Traffic_Light, Destination
    traversable = []

    for cell in model.grid.all_cells:
        if any(
            isinstance(agent, (Road, Traffic_Light, Destination))
            for agent in cell.agents
        ):
            traversable.append(cell)

    traversable.sort(key=lambda cell: (cell.coordinate[1], cell.coordinate[0]))

    model.metric_cells = traversable
    model.metric_cell_index = {
        cell: index for index, cell in enumerate(traversable)
    }

    size = len(traversable)
    model.cell_visits = {
        cell.coordinate: 0 for cell in traversable
    }
    model.transition_counts = [
        [0 for _ in range(size)] for _ in range(size)
    ]
    model.metrics_exported = False


def record_visit(model, cell, previous_cell=None):
    """Registra una visita y, si se proporciona previous_cell, registra el movimiento dirigido anterior -> actual."""
    if not hasattr(model, "cell_visits"):
        initialize_metrics(model)

    coordinate = cell.coordinate

    if coordinate in model.cell_visits:
        model.cell_visits[coordinate] += 1

    if previous_cell is not None:
        previous_index = model.metric_cell_index.get(previous_cell)
        current_index = model.metric_cell_index.get(cell)

        if previous_index is not None and current_index is not None:
            model.transition_counts[previous_index][current_index] += 1


def _write_matrix(path, matrix, coordinates):
    """Guarda una matriz CSV con coordenadas como encabezados y etiquetas."""
    labels = [f"({x},{y})" for x, y in coordinates]

    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["from_to"] + labels)

        for label, row in zip(labels, matrix):
            writer.writerow([label] + row)

def export_metrics(model, map_file, output_dir="results"):
    """
    Exporta A, T, P y el mapa de calor a la carpeta indicada.
    A: adyacencia legal; T: transiciones observadas; P: probabilidades observadas.
    """
    import numpy as np
    import matplotlib.pyplot as plt

    from .pathfinding import get_neighbors
    from .agent import Road, Traffic_Light, Destination, Obstacle

    if not hasattr(model, "metric_cells"):
        initialize_metrics(model)

    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)

    cells = model.metric_cells
    coordinates = [cell.coordinate for cell in cells]
    size = len(cells)

    # Matriz de adyacencia: 1 si get_neighbors permite el movimiento i -> j.
    adjacency = [[0 for _ in range(size)] for _ in range(size)]

    for i, cell in enumerate(cells):
        for neighbor in get_neighbors(model, cell):
            j = model.metric_cell_index.get(neighbor)
            if j is not None:
                adjacency[i][j] = 1

    # Matriz de transiciones observadas: cantidad de veces que se recorrió i -> j.
    transitions = model.transition_counts

    # Matriz de probabilidades: normalización por el total de salidas de cada nodo.
    probabilities = []
    for row in transitions:
        total = sum(row)
        if total == 0:
            probabilities.append([0.0 for _ in row])
        else:
            probabilities.append([value / total for value in row])

    _write_matrix(output / "matriz_adyacencia.csv", adjacency, coordinates)
    _write_matrix(output / "matriz_transiciones.csv", transitions, coordinates)
    _write_matrix(output / "matriz_probabilidades.csv", probabilities, coordinates)

    # Guardar también el catálogo de nodos para interpretar las filas y columnas.
    with open(output / "nodos.csv", "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["indice", "x", "y", "tipo"])
        for index, cell in enumerate(cells):
            agent = next(
                (a for a in cell.agents
                 if isinstance(a, (Road, Traffic_Light, Destination))),
                None
            )
            if isinstance(agent, Road):
                kind = f"Road:{agent.direction}"
            elif isinstance(agent, Traffic_Light):
                kind = "Traffic_Light"
            elif isinstance(agent, Destination):
                kind = "Destination"
            else:
                kind = "Unknown"
            x, y = cell.coordinate
            writer.writerow([index, x, y, kind])

    # Construir el fondo del mapa en coordenadas del modelo (origen abajo).
    map_lines = [
        line.rstrip("\\r\\n")
        for line in Path(map_file).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    map_height = len(map_lines)
    map_width = len(map_lines[0])

    background = [[0 for _ in range(map_width)] for _ in range(map_height)]
    for row_index, row in enumerate(map_lines):
        y = map_height - row_index - 1
        for x, symbol in enumerate(row):
            # Codificación categórica para distinguir elementos del mapa.
            if symbol in "><^v":
                value = 1
            elif symbol in "Ss":
                value = 2
            elif symbol == "#":
                value = 3
            elif symbol == "D":
                value = 4
            else:
                value = 0
            background[y][x] = value

    heat = [[float("nan") for _ in range(map_width)] for _ in range(map_height)]
    for (x, y), visits in model.cell_visits.items():
        if 0 <= x < map_width and 0 <= y < map_height:
            heat[y][x] = visits

    fig, ax = plt.subplots(figsize=(13, 10))
    ax.imshow(background, origin="lower", interpolation="nearest", alpha=0.45)
    heat_image = ax.imshow(
        np.ma.masked_invalid(np.array(heat, dtype=float)),
        origin="lower",
        interpolation="nearest",
        alpha=0.85
    )
    fig.colorbar(heat_image, ax=ax, label="Visitas de autos")
    ax.set_title("Mapa de calor de recorridos de los autos")
    ax.set_xlabel("Coordenada X")
    ax.set_ylabel("Coordenada Y")
    ax.set_xticks(range(0, map_width, 2))
    ax.set_yticks(range(0, map_height, 2))
    ax.set_aspect("equal")
    ax.grid(False)
    fig.tight_layout()
    fig.savefig(output / "mapa_calor_recorridos.png", dpi=200)
    plt.close(fig)

    # Resumen reproducible de métricas.
    total_visits = sum(model.cell_visits.values())
    total_transitions = sum(sum(row) for row in transitions)

    with open(output / "resumen_metricas.txt", "w", encoding="utf-8") as file:
        file.write(f"Nodos transitables: {size}\\n")
        file.write(f"Visitas registradas: {total_visits}\\n")
        file.write(f"Transiciones registradas: {total_transitions}\\n")
        file.write(
            f"Coordenadas visitadas: "
            f"{sum(1 for value in model.cell_visits.values() if value > 0)}"
            f"/{len(model.cell_visits)}\\n"
        )

    print(f"Metrics exported to: {output.resolve()}")
    print(f"Total visits: {total_visits}")
    print(f"Total transitions: {total_transitions}")


import requests
import json

def send_competition_metrics(current_cars, total_arrived, total_spawned):

    url = "http://10.49.12.56:5000/api/"
    endpoint = "attempt"

    data = {
        "year": 2026,
        "classroom": 322,
        "name": "Villa Navideña",
        "current_cars": current_cars,
        "total_arrived": total_arrived,
        "total_spawned": total_spawned
    }

    headers = {
        "Content-Type": "application/json"
    }

    # try:
    response = requests.post(url + endpoint, json=data, timeout=10)
    status = "successful" if response.status_code == 200 else "failed"
    print(f"Request {status}. Status code: {response.status_code}")
    print("Response:", response.json())

    print(
        "Request " + "successful" if response.status_code == 200 else "failed",
        "Status code:", response.status_code
    )
    print("Response:", response.json())

    # except requests.RequestException as error:
    #     print("Error sending metrics:", error)
