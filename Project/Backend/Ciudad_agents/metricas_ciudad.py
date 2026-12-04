from pathlib import Path
import csv

def initialize_metrics(model):
    """Initializes the visit and transition records for the model."""
    from .agent import Road, Traffic_Light, Destination
    traversable = []

    for cell in model.grid.all_cells:
        if any(
            isinstance(agent, (Road, Traffic_Light, Destination))
            for agent in cell.agents
        ):
            traversable.append(cell)

    # Sort cells by their coordinates to ensure a consistent matrix order.
    traversable.sort(key=lambda cell: (cell.coordinate[1], cell.coordinate[0]))

    model.metric_cells = traversable
    model.metric_cell_index = {
        cell: index for index, cell in enumerate(traversable)
    }

    size = len(traversable)
    # Initialize the visit counter for each traversable cell.
    model.cell_visits = {
        cell.coordinate: 0 for cell in traversable
    }
    # Initialize the matrix that records transitions between cells.
    model.transition_counts = [
        [0 for _ in range(size)] for _ in range(size)
    ]
    # Track whether the metrics have already been exported.
    model.metrics_exported = False


def record_visit(model, cell, previous_cell=None):
    """
    Records a cell visit and, if provided, the directed transition
    from the previous cell to the current cell.
    """
    # Initialize metrics if they have not been created yet.
    if not hasattr(model, "cell_visits"):
        initialize_metrics(model)

    coordinate = cell.coordinate

    # Increment the visit counter for the current cell.
    if coordinate in model.cell_visits:
        model.cell_visits[coordinate] += 1

    # Register the directed transition from the previous cell to the current cell.
    if previous_cell is not None:
        previous_index = model.metric_cell_index.get(previous_cell)
        current_index = model.metric_cell_index.get(cell)

        if previous_index is not None and current_index is not None:
            model.transition_counts[previous_index][current_index] += 1


def _write_matrix(path, matrix, coordinates):
    """Writes a CSV matrix using cell coordinates as row and column labels."""
    labels = [f"({x},{y})" for x, y in coordinates]

    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["from_to"] + labels)

        for label, row in zip(labels, matrix):
            writer.writerow([label] + row)

def export_metrics(model, map_file, output_dir="results"):
    """
    Exports the adjacency, transition, and probability matrices,
    along with a heatmap of the recorded car visits.

    A: Legal adjacency matrix.
    T: Observed transition matrix.
    P: Observed transition probability matrix.
    """
    import numpy as np
    import matplotlib.pyplot as plt

    from .pathfinding import get_neighbors
    from .agent import Road, Traffic_Light, Destination, Obstacle

    # Initialize metrics if the cell information is not available.
    if not hasattr(model, "metric_cells"):
        initialize_metrics(model)

    # Create the output directory if it does not exist.
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)

    cells = model.metric_cells
    coordinates = [cell.coordinate for cell in cells]
    size = len(cells)

    # Build the adjacency matrix: 1 indicates that movement from i to j is allowed.
    adjacency = [[0 for _ in range(size)] for _ in range(size)]

    for i, cell in enumerate(cells):
        for neighbor in get_neighbors(model, cell):
            j = model.metric_cell_index.get(neighbor)
            if j is not None:
                adjacency[i][j] = 1

    # Store the number of observed transitions from cell i to cell j.
    transitions = model.transition_counts

    # Calculate transition probabilities by normalizing each row using the total number of outgoing transitions from that cell.
    probabilities = []
    for row in transitions:
        total = sum(row)
        if total == 0:
            probabilities.append([0.0 for _ in row])
        else:
            probabilities.append([value / total for value in row])

    # Export the adjacency, transition, and probability matrices.
    _write_matrix(output / "matriz_adyacencia.csv", adjacency, coordinates)
    _write_matrix(output / "matriz_transiciones.csv", transitions, coordinates)
    _write_matrix(output / "matriz_probabilidades.csv", probabilities, coordinates)

    # Export the node catalog to identify the rows and columns in the matrices.
    with open(output / "nodos.csv", "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["indice", "x", "y", "tipo"])
        for index, cell in enumerate(cells):
            agent = next(
                (a for a in cell.agents
                 if isinstance(a, (Road, Traffic_Light, Destination))),
                None
            )
            # Identify the type of element associated with each cell.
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

    # Load the map and convert its coordinates to the model's coordinate system, where the origin is located at the bottom-left corner.
    map_lines = [
        line.rstrip("\\r\\n")
        for line in Path(map_file).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    map_height = len(map_lines)
    map_width = len(map_lines[0])

    # Create the background matrix used to represent the different map elements.
    background = [[0 for _ in range(map_width)] for _ in range(map_height)]

    for row_index, row in enumerate(map_lines):
        y = map_height - row_index - 1
        for x, symbol in enumerate(row):
            # Assign a numeric category to each map element.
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

    # Create the heatmap matrix and initialize unvisited cells as NaN.
    heat = [[float("nan") for _ in range(map_width)] for _ in range(map_height)]
    # Copy the recorded visit counts to their corresponding map coordinates.
    for (x, y), visits in model.cell_visits.items():
        if 0 <= x < map_width and 0 <= y < map_height:
            heat[y][x] = visits

    # Generate the heatmap using the map background and recorded visit counts.
    fig, ax = plt.subplots(figsize=(13, 10))
    ax.imshow(background, origin="lower", interpolation="nearest", alpha=0.45)
    heat_image = ax.imshow(
        np.ma.masked_invalid(np.array(heat, dtype=float)),
        origin="lower",
        interpolation="nearest",
        alpha=0.85
    )

    # Configure the heatmap title, color scale, and coordinate axes.
    fig.colorbar(heat_image, ax=ax, label="Car visits")
    ax.set_title("Car Route Heatmap")
    ax.set_xlabel("X Coordinate")
    ax.set_ylabel("Y Coordinate")
    ax.set_xticks(range(0, map_width, 2))
    ax.set_yticks(range(0, map_height, 2))
    ax.set_aspect("equal")
    ax.grid(False)

    # Save the heatmap image and close the figure.
    fig.tight_layout()
    fig.savefig(output / "mapa_calor_recorridos.png", dpi=200)
    plt.close(fig)

    # Calculate the total number of visits and recorded transitions.
    total_visits = sum(model.cell_visits.values())
    total_transitions = sum(sum(row) for row in transitions)

    # Export a summary containing the main simulation metrics.
    with open(output / "resumen_metricas.txt", "w", encoding="utf-8") as file:
        file.write(f"Traversable nodes: {size}\\n")
        file.write(f"Recorded visits: {total_visits}\\n")
        file.write(f"Recorded transitions: {total_transitions}\\n")
        file.write(
            f"Visited coordinates: "
            f"{sum(1 for value in model.cell_visits.values() if value > 0)}"
            f"/{len(model.cell_visits)}\\n"
        )

    print(f"Metrics exported to: {output.resolve()}")
    print(f"Total visits: {total_visits}")
    print(f"Total transitions: {total_transitions}")


import requests
import json


def send_competition_metrics(current_cars, total_arrived, total_spawned):
    """
    Sends the current simulation metrics to the competition API.
    """

    url = "http://localhost:5000/api/"
    endpoint = "validate_attempt"

    # Prepare the data required by the competition API.
    data = {
        "year": 2024,
        "classroom": 301,
        "name": "Equipo 1",
        "current_cars": current_cars,
        "total_arrived": total_arrived,
        "total_spawned": total_spawned
    }

    # Set the request headers to indicate that the data is in JSON format.
    headers = {
        "Content-Type": "application/json"
    }

    try:
        # Send the simulation metrics to the API using an HTTP POST request.
        response = requests.post(
            url + endpoint,
            data=json.dumps(data),
            headers=headers,
            timeout=5
        )

        # Display the request status and the API response.
        print(
            "Request " + "successful" if response.status_code == 200 else "failed",
            "Status code:", response.status_code
        )
        print("Response:", response.json())

    except requests.RequestException as error:
        # Handle connection errors and other request-related exceptions.
        print("Error sending metrics:", error)
