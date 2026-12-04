from mesa.discrete_space import CellAgent, FixedAgent
from .metricas_ciudad import record_visit

class Car(CellAgent):
    """
    Agent that represents a car.
    Follows a path calculated with the A* algorithm to reach its destination.
    """

    def __init__(self, model, cell, unique_id):
        """
        Initializes a car agent.

        Args:
            model: Reference to the simulation model.
            cell: Initial position of the car.
            unique_id: Unique identifier assigned to the car.
        """
        super().__init__(model)
        self.cell = cell
        self.unique_id = unique_id
        self.steps_taken = 0
        self.destination = None
        self.path = []
        self.reached_destination = False

    def set_destination(self, destination):
        """
        Assigns a destination and calculates the corresponding path using A*.
        """
        # Import A* locally to avoid a circular dependency.
        from .pathfinding import astar
        self.destination = destination
        self.path = astar(self.model, self.cell, destination)

    def move(self):
        """
        Moves the car one cell along its path, considering traffic conditions.
        """
        from .pathfinding import astar

        # Stop if the car has already reached its destination.
        if self.reached_destination:
            return
        
        # Check whether a valid path is available.
        if not self.path:
            print(
                f"Car {self.unique_id} has no path | "
                f"Position: {self.cell.coordinate} | "
                f"Destination: {self.destination.coordinate}"
            )
            return

        next_cell = self.path[0]

        # Check whether another car is occupying the next cell.
        blocking_car = next(
            (
                agent for agent in next_cell.agents
                if isinstance(agent, Car) and agent != self
            ),
            None
        )

        if blocking_car is not None:
            # Collect the positions occupied by all other cars.
            blocked_cells = {
                agent.cell
                for agent in self.model.agents
                if isinstance(agent, Car) and agent != self
            }

            # Recalculate the route while avoiding occupied cells.
            new_path = astar(
                self.model,
                self.cell,
                self.destination,
                blocked_cells
            )

            # Wait if no alternative route can be found.
            if new_path is None:
                print(
                    f"Car {self.unique_id}: No alternative route available. "
                    "Waiting..."
                )
                return

            self.path = new_path

            # Stop if the recalculated path is empty.
            if not self.path:
                return

            next_cell = self.path[0]

        # Check whether the next cell contains a red traffic light.
        traffic_light = next(
            (
                agent for agent in next_cell.agents
                if isinstance(agent, Traffic_Light)
            ),
            None
        )

        # Wait until the traffic light turns green.
        if traffic_light is not None and not traffic_light.state:
            return

        # Store the current position before moving.
        previous_cell = self.cell

        # Move the car to the next cell in its path.
        self.cell = next_cell

        # Register the visited cell and the directed transition.
        record_visit(
            self.model,
            next_cell,
            previous_cell
        )

        # Remove the completed step from the path and update the movement count.
        self.path.pop(0)
        self.steps_taken += 1

        # Check whether the car has arrived at its destination.
        if self.cell == self.destination:
            print(f"Car {self.unique_id} reached its destination!")

            self.reached_destination = True

            # Remove the car from the simulation once it arrives.
            self.remove()
            
    def step(self):
        """Advances the car by executing its movement logic."""
        self.move()


class Traffic_Light(FixedAgent):
    """
    Fixed agent that controls traffic flow by changing between red and green.
    """
    def __init__(self, model, cell, state=False, timeToChange=10):
        """
        Initializes a traffic light.

        Args:
            model: Reference to the simulation model.
            cell: Position of the traffic light in the grid.
            state: Initial traffic light state (True for green, False for red).
            timeToChange: Number of simulation steps between state changes.
        """
        super().__init__(model)
        self.cell = cell
        self.state = state
        self.timeToChange = timeToChange

    def step(self):
        """Changes the traffic light state when its timer expires."""
        if self.model.steps % self.timeToChange == 0:
            self.state = not self.state

class Destination(FixedAgent):
    """
    Fixed agent that represents a destination that cars can reach.
    """
    def __init__(self, model, cell):
        """
        Initializes a destination.

        Args:
            model: Reference to the simulation model.
            cell: Position of the destination in the grid.
        """
        super().__init__(model)
        self.cell = cell

class Obstacle(FixedAgent):
    """
    Fixed agent that represents buildings and other obstacles.
    """
    def __init__(self, model, cell):
        """
        Initializes an obstacle.

        Args:
            model: Reference to the simulation model.
            cell: Position of the obstacle in the grid.
        """
        super().__init__(model)
        self.cell = cell

    def step(self):
        # Keeps the obstacle stationary during the simulation.
        pass

class Road(FixedAgent):
    """
    Fixed agent that represents a road and its permitted movement direction.
    """
    def __init__(self, model, cell, direction="Left"):
        """
        Initializes a road cell.

        Args:
            model: Reference to the simulation model.
            cell: Position of the road in the grid.
            direction: Permitted direction of traffic movement.
        """
        super().__init__(model)
        self.cell = cell
        self.direction = direction
