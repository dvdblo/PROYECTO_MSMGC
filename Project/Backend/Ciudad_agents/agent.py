from mesa.discrete_space import CellAgent, FixedAgent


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

        # Check if the car has already reached its destination
        if self.reached_destination or not self.path:
            return

        next_cell = self.path[0]

        # Check if another car occupies the next cell
        if any(
            isinstance(agent, Car)
            for agent in next_cell.agents
        ):
            return

        # Check if the next cell contains a red traffic light
        traffic_light = next(
            (
                agent for agent in next_cell.agents
                if isinstance(agent, Traffic_Light)
            ),
            None
        )

        if traffic_light is not None and not traffic_light.state:
            return

        # Move the car to the next cell
        self.cell = next_cell
        self.path.pop(0)
        self.steps_taken += 1

        # Check if the destination has been reached
        if self.cell == self.destination:
            self.reached_destination = True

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
