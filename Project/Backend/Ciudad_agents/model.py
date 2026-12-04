from pathlib import Path
from mesa import Model
from mesa.discrete_space import OrthogonalMooreGrid
from .agent import Car, Traffic_Light, Destination, Obstacle, Road
from .metricas_ciudad import initialize_metrics, record_visit, export_metrics, send_competition_metrics
import json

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
        with open(BASE_DIR / "city_files" / "2026_base.txt", encoding="utf-8") as baseFile:

            lines = [line.rstrip("\r\n") for line in baseFile if line.strip()]
            self.width = len(lines[0])
            self.height = len(lines)

            # Verify that all rows have the same width
            if any(len(row) != self.width for row in lines):
                raise ValueError("The city map has rows with different widths.")

            # Create the city grid
            self.grid = OrthogonalMooreGrid(
                [self.width, self.height],
                capacity=100,
                torus=False
            )

            # Goes through each character and creates the corresponding agent
            for r, row in enumerate(lines):
                for c, col in enumerate(row):

                    # Reverse the vertical coordinate to match the grid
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

        # Import A* after the agent classes have been initialized
        from .pathfinding import astar, get_agent, get_neighbors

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

        # Identify all destinations reachable from the selected corners
        all_reachable_destinations = set()

        for cell, reachable_destinations in self.corner_start_cells:
            corner_destinations = {
                destination
                for destination, path in reachable_destinations
            }
            all_reachable_destinations.update(corner_destinations)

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


    def step(self):
        #Advance the model by one step

        # Move all existing agents
        self.agents.shuffle_do("step")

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