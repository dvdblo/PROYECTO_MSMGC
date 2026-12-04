from pathlib import Path
from mesa import Model
from mesa.discrete_space import OrthogonalMooreGrid
from .agent import Car, Traffic_Light, Destination, Obstacle, Road
from .metricas_ciudad import initialize_metrics, record_visit, export_metrics, send_competition_metrics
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

        # Save the path of the map used in the simulation
        self.map_path = BASE_DIR / "city_files" / "2026_base.txt"

        # Directory where the metrics will be exported
        self.metrics_output_dir = BASE_DIR / "results"

        # Load the map dictionary
        with open(BASE_DIR / "city_files" / "mapDictionary.json", encoding="utf-8") as mapFile:
            dataDictionary = json.load(mapFile)

        self.num_agents = N
        self.traffic_lights = []

        # Load the map file
        with open(BASE_DIR / "city_files" / "2022_base.txt",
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

        # Initialize simulation metrics after loading the complete map
        initialize_metrics(self)

        print("\n--- METRICS INITIALIZED ---")
        print("Metric nodes:", len(self.metric_cells))
        print("Transition matrix size:",
              len(self.transition_counts), "x",
              len(self.transition_counts))
        print("---------------------------\n")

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

                if (0 <= nx < self.width and 0 <= ny < self.height):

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

        # Check whether destinations can be reached from any road
        print("\n--- ASTAR VALIDATION DEBUG ---")

        reachable_count = 0
        unreachable_destinations = []
        for destination in destination_cells:
            reachable_roads = []
            for cell in road_cells:
                path = astar(self, cell, destination)
                if path is not None and len(path) > 0:
                    reachable_roads.append(cell.coordinate)
            if reachable_roads:
                reachable_count += 1
            else:
                unreachable_destinations.append(destination.coordinate)
            print(
                "Destination:", destination.coordinate,
                "| Reachable roads:", len(reachable_roads)
            )
        print("\nDestinations reachable:", reachable_count)
        print("Destinations unreachable:", unreachable_destinations)
        print("--------------------------------\n")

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
        
        # Identify the four corners of the map
        corner_coordinates = [
            (0, 0),
            (self.width - 1, 0),
            (0, self.height - 1),
            (self.width - 1, self.height - 1)
        ]

        # Identify the closest valid road to each corner
        self.corner_start_cells = []
        used_start_cells = set()

        for corner in corner_coordinates:
            # Find the closest unused road that can reach a destination
            available_roads = []

            for cell, reachable_destinations in valid_start_cells:
                if cell in used_start_cells:
                    continue

                distance = (
                    abs(cell.coordinate[0] - corner[0]) +
                    abs(cell.coordinate[1] - corner[1])
                )

                available_roads.append(
                    (distance, cell, reachable_destinations)
                )

            if available_roads:
                closest_distance = min(
                    distance for distance, cell, destinations
                    in available_roads
                )

                closest_roads = [
                    (cell, destinations)
                    for distance, cell, destinations in available_roads
                    if distance == closest_distance
                ]

                selected_road = self.random.choice(closest_roads)

                self.corner_start_cells.append(selected_road)
                used_start_cells.add(selected_road[0])

        # Display available corner starting positions
        print("\n--- CORNER STARTING POSITIONS ---")
        for cell, reachable_destinations in self.corner_start_cells:
            print(
                f"Position: {cell.coordinate} | "
                f"Reachable destinations: {len(reachable_destinations)}"
            )
        print("---------------------------------\n")
        # Identify all destinations reachable from the selected corners
        all_reachable_destinations = set()
        print("\n--- DESTINATIONS REACHABLE FROM CORNERS ---")
        for cell, reachable_destinations in self.corner_start_cells:
            corner_destinations = {
                destination
                for destination, path in reachable_destinations
            }
            all_reachable_destinations.update(corner_destinations)
            print(
                f"Corner {cell.coordinate} | "
                f"Reachable destinations: "
                f"{len(corner_destinations)}"
            )
        print(
            f"\nTotal reachable destinations: "
            f"{len(all_reachable_destinations)}/{len(destination_cells)}"
        )
        unreachable_destinations = (
            set(destination_cells) - all_reachable_destinations
        )
        if unreachable_destinations:
            print("Destinations unreachable from all selected corners:")
            for destination in unreachable_destinations:
                print(destination.coordinate)
        else:
            print("All destinations are reachable from at least one corner.")
        print("---------------------------------------------\n")

        if N > 0 and not self.corner_start_cells:
            raise ValueError(
                "There are no roads that can reach a destination."
            )

        # Initialize the counter for each reachable destination
        self.destination_counts = {
            destination: 0
            for destination in destination_cells
        }

        # Configure automatic car generation
        self.total_cars = N
        self.cars_created = 0
        self.current_step = 0
        self.spawn_interval = 5
        self.total_arrived = 0
        self.competition_interval = 10

        print(f"Total cars to generate: {self.total_cars}")
        print(f"Car generation interval: every {self.spawn_interval} steps")

        self.running = True

    def create_car(self):
        from .pathfinding import astar

        print("\n--- GENERATING CAR GROUP ---")
        print(f"Cars created: {self.cars_created}/{self.total_cars}")

        # Check whether the maximum number of cars has been reached
        if self.cars_created >= self.total_cars:
            print("All requested cars have been generated.")
            return

        # Calculate how many cars can still be generated
        remaining_cars = self.total_cars - self.cars_created

        # Generate up to four cars, one for each corner
        cars_to_create = min(
            len(self.corner_start_cells),
            4,
            remaining_cars
        )

        # Check whether all starting positions are available
        for cell, reachable_destinations in self.corner_start_cells[:cars_to_create]:

            occupied = any(
                isinstance(agent, Car)
                for agent in cell.agents
            )

            print(
                f"Corner {cell.coordinate} | "
                f"Occupied: {occupied}"
            )

            # Wait until all required starting positions are free
            if occupied:
                print("A starting corner is occupied. Group generation postponed.")
                return

        # Generate one car for each selected corner
        for start_cell, reachable_destinations in self.corner_start_cells[:cars_to_create]:
            # Check the maximum number of cars again
            if self.cars_created >= self.total_cars:
                break

            # Get the destinations reachable from this corner
            available_destinations = [
                destination
                for destination, old_path in reachable_destinations
            ]

            if not available_destinations:
                print(
                    f"No reachable destinations from "
                    f"{start_cell.coordinate}."
                )
                continue

            # Find the destination with fewer assigned cars
            min_cars = min(
                self.destination_counts[destination]
                for destination in available_destinations
            )

            least_assigned_destinations = [
                destination
                for destination in available_destinations
                if self.destination_counts[destination] == min_cars
            ]

            # Select one of the least assigned destinations
            destination = self.random.choice(
                least_assigned_destinations
            )

            # Calculate an independent path for this car
            path = astar(self, start_cell, destination)

            if path is None or len(path) == 0:
                print(
                    f"No valid path from {start_cell.coordinate} "
                    f"to {destination.coordinate}."
                )
                continue

            # Create the car
            car = Car(
                self,
                cell=start_cell,
                unique_id=f"{1000 + self.cars_created}"
            )

            car.destination = destination
            car.path = path.copy()

            # Register the initial position of the car
            record_visit(self, start_cell)

            # Update counters
            self.cars_created += 1
            self.destination_counts[destination] += 1

            print(
                f"Car {car.unique_id} created | "
                f"Start: {start_cell.coordinate} | "
                f"Destination: {destination.coordinate} | "
                f"Path length: {len(car.path)}"
            )
            
        print(
            f"\nCars created after this group: "
            f"{self.cars_created}/{self.total_cars}"
        )
        print("\n--- DESTINATION ASSIGNMENT COUNTS ---")
        for dest, total in self.destination_counts.items():
            print(
                f"Destination {dest.coordinate}: {total} cars"
            )
        print("-------------------------------------")


    def step(self):
        """Advance the model by one step."""

        # Move all existing agents
        self.agents.shuffle_do("step")

        print("\n--- ACTIVE CARS ---")
        for agent in self.agents:
            if isinstance(agent, Car):
                print(
                    f"Car {agent.unique_id} | "
                    f"Position: {agent.cell.coordinate} | "
                    f"Destination: {agent.destination.coordinate} | "
                    f"Remaining path: {len(agent.path)}"
                )
        print("-------------------")

        # Update the step counter
        self.current_step += 1

        # Send Competition metrics
        if self.current_step % self.competition_interval == 0:
            active_cars = [
                agent for agent in self.agents
                if isinstance(agent, Car)
            ]
            send_competition_metrics(
                len(active_cars),
                self.total_arrived,
                self.cars_created
            )

        print(
            f"\nCurrent step: {self.current_step} | "
            f"Cars created: {self.cars_created}/{self.total_cars}"
        )

        # Generate a group of cars at the configured interval
        if (self.current_step % self.spawn_interval == 0 and self.cars_created < self.total_cars):
            self.create_car()

        total_cars = sum(
            isinstance(agent, Car)
            for agent in self.agents
        )

        print(f"Total cars currently in model: {total_cars}")

        # Check whether all cars have completed their routes
        active_cars = [
            agent
            for agent in self.agents
            if isinstance(agent, Car)
        ]

        if (self.cars_created == self.total_cars and len(active_cars) == 0 and not self.metrics_exported):
            print("\n--- EXPORTING SIMULATION METRICS ---")
            export_metrics(
                self,
                self.map_path,
                output_dir=self.metrics_output_dir
            )
            self.metrics_exported = True
            print("--- METRICS EXPORTED SUCCESSFULLY ---\n")