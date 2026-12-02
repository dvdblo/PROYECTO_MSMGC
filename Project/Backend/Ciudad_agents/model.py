from pathlib import Path
from mesa import Model
from mesa.discrete_space import OrthogonalMooreGrid
from .agent import Car, Traffic_Light, Destination, Obstacle, Road
import json

class RandomModel(Model):
    """
    Creates a new model with random agents.
    Args:
        num_agents: Number of cars in the simulation
        height, width: The size of the grid
    """
    def __init__(self, num_agents=10, width=8, height=8, seed=42):

        super().__init__(seed=seed)

        self.num_agents = num_agents
        self.seed = seed
        self.width = width
        self.height = height

        # Creates the grid
        self.grid = OrthogonalMooreGrid([width, height], torus=False)

        # Identify the coordinates of the border of the grid
        border = [(x, y) for y in range(height)
                  for x in range(width)
                  if y in [0, height - 1] or x in [0, width - 1]]

        # Create the border cells as obstacles
        for cell in self.grid:
            if cell.coordinate in border:
                Obstacle(self, cell=cell)

        # Identify cells that do not have an obstacle in them
        empty_cells = list(self.grid.empties.cells)

        # Shuffle the empty cells
        self.random.shuffle(empty_cells)

        # Check if there are enough empty cells for all cars
        if num_agents > len(empty_cells):
            raise ValueError("There are not enough empty cells for all cars.")

        # Create all the moving agents
        for i in range(self.num_agents):
            Car(self, cell=empty_cells[i], unique_id=f"{1000+i}")

        self.running = True

    def step(self):
        """Advance the model by one step."""
        self.agents.shuffle_do("step")




class CityModel(Model):
    """
    Creates a model based on a city map.

    Args:
        N: Number of cars in the simulation
        seed: Random seed for the model
    """

    def __init__(self, N, seed=42):

        super().__init__(seed=seed)

        # Get the directory where model.py is located
        BASE_DIR = Path(__file__).resolve().parent.parent

        # Load the map dictionary
        with open(BASE_DIR / "city_files" / "mapDictionary.json", encoding="utf-8") as mapFile:
            dataDictionary = json.load(mapFile)

        self.num_agents = N
        self.traffic_lights = []

        # Load the map file
        with open(BASE_DIR / "city_files" / "2025_base.txt",
                  encoding="utf-8") as baseFile:

            lines = [line.rstrip("\r\n") for line in baseFile if line.strip()]
            self.width = len(lines[0])
            self.height = len(lines)

            # Verify that all rows have the same width
            if any(len(row) != self.width for row in lines):
                raise ValueError("The city map has rows with different widths.")

            self.grid = OrthogonalMooreGrid(
                [self.width, self.height],
                capacity=100,
                torus=False
            )

            # Goes through each character and creates the corresponding agent
            for r, row in enumerate(lines):
                for c, col in enumerate(row):

                    cell = self.grid[(c, self.height - r - 1)]

                    if col in ["v", "^", ">", "<"]:
                        Road(self, cell, dataDictionary[col])

                    elif col in ["S", "s"]:
                        agent = Traffic_Light(
                            self,
                            cell,
                            False if col == "S" else True,
                            int(dataDictionary[col])
                        )

                        self.traffic_lights.append(agent)

                    elif col == "#":
                        Obstacle(self, cell)

                    elif col == "D":
                        Destination(self, cell)

        # Identify cells that contain roads and have available capacity
        road_cells = []

        for cell in self.grid.all_cells:
            if any(isinstance(agent, Road) for agent in cell.agents):
                if len(cell.agents) < 100:
                    road_cells.append(cell)

        # Identify all destination cells
        destination_cells = []

        for cell in self.grid.all_cells:
            if any(isinstance(agent, Destination) for agent in cell.agents):
                destination_cells.append(cell)

        if not destination_cells:
            raise ValueError("There are no destinations in the city map.")

        # Check if there are enough road cells for all cars
        if N > len(road_cells):
            raise ValueError("There are not enough road cells for all cars.")

        print("\n--- CITY MODEL DEBUG ---")
        print("Road cells:", len(road_cells))
        print("Destination cells:", len(destination_cells))

        # Import A* after the agent classes have been initialized
        from .pathfinding import astar, get_agent, get_neighbors

        # Check the connections between roads
        print("\n--- ROAD CONNECTIONS DEBUG ---")

        direction_count = {
            "Right": 0,
            "Left": 0,
            "Up": 0,
            "Down": 0
        }

        roads_with_neighbors = 0
        roads_without_neighbors = 0

        for cell in road_cells:

            road = get_agent(cell, Road)
            direction_count[road.direction] += 1

            neighbors = get_neighbors(self, cell)

            if neighbors:
                roads_with_neighbors += 1
            else:
                roads_without_neighbors += 1

        print("Roads by direction:", direction_count)
        print("Roads with neighbors:", roads_with_neighbors)
        print("Roads without neighbors:", roads_without_neighbors)

        # Show the connections of the first 10 roads
        print("\n--- FIRST 10 ROAD CONNECTIONS ---")

        for cell in road_cells[:10]:

            road = get_agent(cell, Road)
            neighbors = get_neighbors(self, cell)

            print(
                "Position:", cell.coordinate,
                "| Direction:", road.direction,
                "| Neighbors:", [neighbor.coordinate for neighbor in neighbors]
            )

        # Check which roads connect to destinations
        print("\n--- DESTINATION CONNECTIONS ---")

                # Check all adjacent cells around each destination
        print("\n--- DESTINATION ADJACENT CELLS DEBUG ---")

        directions = {
            "Right": (1, 0),
            "Left": (-1, 0),
            "Up": (0, 1),
            "Down": (0, -1)
        }

        for destination in destination_cells:

            x, y = destination.coordinate

            print("\nDestination:", destination.coordinate)

            for direction, (dx, dy) in directions.items():

                nx = x + dx
                ny = y + dy

                if (0 <= nx < self.width and
                        0 <= ny < self.height):

                    adjacent_cell = self.grid[(nx, ny)]

                    adjacent_agents = []

                    for agent in adjacent_cell.agents:

                        if isinstance(agent, Road):
                            adjacent_agents.append(
                                "Road (" + agent.direction + ")"
                            )

                        elif isinstance(agent, Traffic_Light):
                            adjacent_agents.append("Traffic Light")

                        elif isinstance(agent, Destination):
                            adjacent_agents.append("Destination")

                        elif isinstance(agent, Obstacle):
                            adjacent_agents.append("Obstacle")

                    print(
                        direction,
                        "| Position:", (nx, ny),
                        "| Agents:", adjacent_agents
                    )

        print("----------------------------------------\n")

        for destination in destination_cells:

            incoming_roads = []

            for cell in road_cells:

                if destination in get_neighbors(self, cell):
                    incoming_roads.append(cell.coordinate)

            print(
                "Destination:", destination.coordinate,
                "| Incoming roads:", incoming_roads
            )

        print("-----------------------------\n")

        # Identify road cells that can reach at least one destination
        valid_start_cells = []

        # Check all road cells and identify their reachable destinations
        for start_cell in road_cells:

            reachable_destinations = []

            # Check all available destinations
            for destination in destination_cells:

                path = astar(self, start_cell, destination)

                if path is not None and len(path) > 0:
                    reachable_destinations.append(
                        (destination, path)
                    )

            # Save the starting cell if at least one destination is reachable
            if reachable_destinations:
                valid_start_cells.append(
                    (start_cell, reachable_destinations)
                )
        
        # Create a list of possible starting cells for each destination
        destination_start_options = {
            destination: []
            for destination in destination_cells
        }

        # Identify which starting cells can reach each destination
        for start_cell, reachable_destinations in valid_start_cells:

            for destination, path in reachable_destinations:

                destination_start_options[destination].append(
                    (start_cell, path)
                )

        # Display the number of available starting cells per destination
        print("\n--- AVAILABLE STARTING CELLS PER DESTINATION ---")

        for destination, options in destination_start_options.items():
            print(
                f"Destination {destination.coordinate}: "
                f"{len(options)} available starting cells"
            )

        # Remove destinations that cannot be reached from any road
        destination_start_options = {
            destination: options
            for destination, options in destination_start_options.items()
            if options
        }

        # Check if there are enough valid starting cells
        if N > len(valid_start_cells):
            raise ValueError(
                f"Only {len(valid_start_cells)} valid starting cells "
                f"are available, but {N} cars were requested."
            )

        # Initialize the counter for each reachable destination
        destination_counts = {
            destination: 0
            for destination in destination_start_options
        }

        # Keep track of starting cells already occupied by cars
        used_start_cells = set()

        # Create all the moving agents
        for i in range(N):

            # Get destinations that still have available starting cells
            available_destinations = {}

            for destination, options in destination_start_options.items():

                available_starts = [
                    (start_cell, path)
                    for start_cell, path in options
                    if start_cell not in used_start_cells
                ]

                if available_starts:
                    available_destinations[destination] = available_starts

            # Check if there are available destinations
            if not available_destinations:
                raise ValueError(
                    "There are no more available starting cells."
                )

            # Find the minimum number of cars assigned to a destination
            min_cars = min(
                destination_counts[destination]
                for destination in available_destinations
            )

            # Get destinations with the minimum number of assigned cars
            least_assigned_destinations = [
                destination
                for destination in available_destinations
                if destination_counts[destination] == min_cars
            ]

            # Randomly select one of the least assigned destinations
            destination = self.random.choice(least_assigned_destinations)

            # Randomly select an available starting cell for that destination
            start_cell, path = self.random.choice(
                available_destinations[destination]
            )

            # Create the car
            car = Car(
                self,
                cell=start_cell,
                unique_id=f"{1000+i}"
            )

            # Assign the destination and its A* path
            car.destination = destination
            car.path = path

            # Mark the starting cell as occupied
            used_start_cells.add(start_cell)

            # Update the destination counter
            destination_counts[destination] += 1

            print(
                f"Car {car.unique_id}: "
                f"Start {start_cell.coordinate} -> "
                f"Destination {destination.coordinate} | "
                f"Path length: {len(path)}"
            )

        # Display the final destination distribution
        print("\n--- DESTINATION DISTRIBUTION ---")

        for destination, total in destination_counts.items():
            print(
                f"Destination {destination.coordinate}: "
                f"{total} cars"
            )

        print("--------------------------------\n")

        self.running = True


    def step(self):
        """Advance the model by one step."""
        self.agents.shuffle_do("step")