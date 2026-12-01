import heapq
from itertools import count
from .agent import Road, Traffic_Light, Destination

# Directions in which cars can move
DIRECTIONS = {
    "Right": (1, 0),
    "Left": (-1, 0),
    "Up": (0, 1),
    "Down": (0, -1)
}

def heuristic(current, destination):
    """
    Calculates the Manhattan distance between two cells.
    """
    x1, y1 = current.coordinate
    x2, y2 = destination.coordinate

    return abs(x1 - x2) + abs(y1 - y2)

def get_agent(cell, agent_type):
    """
    Gets an agent of a specific type from a cell.
    """
    return next(
        (agent for agent in cell.agents if isinstance(agent, agent_type)),
        None
    )


def get_neighbors(model, cell):
    neighbors = []
    x, y = cell.coordinate

    current_road = get_agent(cell, Road)
    current_light = get_agent(cell, Traffic_Light)

    # If current cell is a road, follow its arrow to the next cell.
    if current_road is not None:

        dx, dy = DIRECTIONS[current_road.direction]
        next_position = (x + dx, y + dy)

        if (0 <= next_position[0] < model.width and
                0 <= next_position[1] < model.height):

            next_cell = model.grid[next_position]

            if (
                get_agent(next_cell, Road) is not None or
                get_agent(next_cell, Traffic_Light) is not None or
                get_agent(next_cell, Destination) is not None
            ):
                neighbors.append(next_cell)

        # Allow cars to enter an adjacent destination.
        for dx, dy in DIRECTIONS.values():

            next_position = (x + dx, y + dy)

            if (0 <= next_position[0] < model.width and
                    0 <= next_position[1] < model.height):

                next_cell = model.grid[next_position]

                if get_agent(next_cell, Destination) is not None:
                    if next_cell not in neighbors:
                        neighbors.append(next_cell)

    # If current cell is a traffic light, find adjacent road whose arrow points away.
    elif current_light is not None:

        for direction, (dx, dy) in DIRECTIONS.items():

            next_position = (x + dx, y + dy)

            if (not (0 <= next_position[0] < model.width and
                     0 <= next_position[1] < model.height)):
                continue

            next_cell = model.grid[next_position]
            next_road = get_agent(next_cell, Road)

            if next_road is not None:

                if next_road.direction == direction:
                    neighbors.append(next_cell)

            elif get_agent(next_cell, Destination) is not None:
                neighbors.append(next_cell)

    return neighbors


def astar(model, start, goal):
    """
    Finds the shortest valid path using A*.
    Returns a list of cells from start to goal.
    """

    open_set = []
    counter = count()

    heapq.heappush(
        open_set,
        (heuristic(start, goal), 0, next(counter), start)
    )

    came_from = {}
    g_score = {start: 0}

    while open_set:
        _, current_cost, _, current = heapq.heappop(open_set)
        # Ignore outdated entries
        if current_cost != g_score.get(current):
            continue

        # Destination reached
        if current == goal:
            path = []
            while current in came_from:
                path.append(current)
                current = came_from[current]

            path.reverse()
            return path

        for neighbor in get_neighbors(model, current):
            tentative_g = g_score[current] + 1

            if tentative_g < g_score.get(neighbor, float("inf")):
                came_from[neighbor] = current
                g_score[neighbor] = tentative_g
                f = tentative_g + heuristic(neighbor, goal)

                heapq.heappush(
                    open_set,
                    (f, tentative_g, next(counter), neighbor)
                )

    # No valid path found
    return None