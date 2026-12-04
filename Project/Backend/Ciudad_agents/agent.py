from mesa.discrete_space import CellAgent, FixedAgent
from .metricas_ciudad import record_visit

class Car(CellAgent):
    """
    Agent that represents a car.
    Moves towards its destination using A*.
    """

    def __init__(self, model, cell, unique_id):
        """
        Creates a new car agent.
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
        Assigns a destination to the car and calculates its route using A*.
        """
        # Import A* here to avoid a circular import
        from .pathfinding import astar
        self.destination = destination
        self.path = astar(self.model, self.cell, destination)

    def move(self):
        """
        Moves the car to the next cell in its path.
        """
        from .pathfinding import astar

        # Check if the car has already reached its destination
        if self.reached_destination:
            return
        
        if not self.path:
            print(
                f"Car {self.unique_id} has no path | "
                f"Position: {self.cell.coordinate} | "
                f"Destination: {self.destination.coordinate}"
            )
            return

        next_cell = self.path[0]

        # Check if another car occupies the next cell
        blocking_car = next(
            (
                agent for agent in next_cell.agents
                if isinstance(agent, Car) and agent != self
            ),
            None
        )

        if blocking_car is not None:
            print(
                f"Car {self.unique_id} blocked by Car "
                f"{blocking_car.unique_id} at {next_cell.coordinate}"
            )
            # Get all cells currently occupied by other cars
            blocked_cells = {
                agent.cell
                for agent in self.model.agents
                if isinstance(agent, Car) and agent != self
            }

            # Recalculate the path avoiding occupied cells
            new_path = astar(
                self.model,
                self.cell,
                self.destination,
                blocked_cells
            )

            if new_path is None:
                print(
                    f"Car {self.unique_id}: No alternative route available. "
                    "Waiting..."
                )
                return

            self.path = new_path

            if not self.path:
                return

            next_cell = self.path[0]

            print(f"Car {self.unique_id}: Alternative route calculated.")

        # Check if the next cell has a red traffic light
        traffic_light = next(
            (
                agent for agent in next_cell.agents
                if isinstance(agent, Traffic_Light)
            ),
            None
        )

        if traffic_light is not None and not traffic_light.state:
            print(
                f"Car {self.unique_id} waiting at red light "
                f"at {next_cell.coordinate}"
            )
            return

        # Save the previous position
        previous_cell = self.cell

        # Move the car to the next cell
        self.cell = next_cell

        # Register the visit and the directed transition
        record_visit(
            self.model,
            next_cell,
            previous_cell
        )

        self.path.pop(0)
        self.steps_taken += 1

        print(
            f"Car {self.unique_id} moved to {self.cell.coordinate} | "
            f"Steps: {self.steps_taken}"
        )

        # Check if the car reached its destination
        if self.cell == self.destination:
            print(f"Car {self.unique_id} reached its destination!")

            self.reached_destination = True

            # Update total arrived cars
            self.model.total_arrived += 1

            # Remove the car from the model
            self.remove()
            
    def step(self):
        """
        Advances the car one cell along its calculated path.
        """
        self.move()


class Traffic_Light(FixedAgent):
    """
    Traffic light. Where the traffic lights are in the grid.
    """
    def __init__(self, model, cell, state=False, timeToChange=10):
        """
        Creates a new traffic light.
        Args:
            model: Model reference for the agent
            cell: The initial position of the agent
            state: Whether the traffic light is green or red
            timeToChange: After how many steps the traffic light changes color
        """
        super().__init__(model)
        self.cell = cell
        self.state = state
        self.timeToChange = timeToChange

    def step(self):
        """
        Changes the traffic light state according to its time.
        """
        if self.model.steps % self.timeToChange == 0:
            self.state = not self.state

class Destination(FixedAgent):
    """
    Destination agent. Where each car should go.
    """
    def __init__(self, model, cell):
        """
        Creates a new destination agent.
        Args:
            model: Model reference for the agent
            cell: The initial position of the agent
        """
        super().__init__(model)
        self.cell = cell

class Obstacle(FixedAgent):
    """
    Obstacle agent. Represents buildings and other obstacles.
    """
    def __init__(self, model, cell):
        """
        Creates a new obstacle.
        Args:
            model: Model reference for the agent
            cell: The initial position of the agent
        """
        super().__init__(model)
        self.cell = cell

    def step(self):
        pass

class Road(FixedAgent):
    """
    Road agent. Determines where the cars can move, and in which direction.
    """
    def __init__(self, model, cell, direction="Left"):
        """
        Creates a new road.
        Args:
            model: Model reference for the agent
            cell: The initial position of the agent
            direction: Direction in which cars can move
        """
        super().__init__(model)
        self.cell = cell
        self.direction = direction
