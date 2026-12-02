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

def has_perpendicular_road(model, cell):
    """
    Checks whether a road has a perpendicular road nearby.
    This helps identify intersections where lane changes are allowed.
    """
    current_road = get_agent(cell, Road)

    if current_road is None:
        return False

    current_dx, current_dy = DIRECTIONS[current_road.direction]
    x, y = cell.coordinate

    for dx, dy in DIRECTIONS.values():
        next_position = (x + dx, y + dy)

        if not (0 <= next_position[0] < model.width and 0 <= next_position[1] < model.height):
            continue

        next_cell = model.grid[next_position]
        next_road = get_agent(next_cell, Road)

        if next_road is not None:
            next_dx, next_dy = DIRECTIONS[next_road.direction]

            # Check whether the roads have perpendicular directions
            if current_dx * next_dx + current_dy * next_dy == 0:
                return True

    return False


def get_neighbors(model, cell, blocked_cells=None):
    neighbors = []
    blocked_cells = blocked_cells or set()
    x, y = cell.coordinate

    current_road = get_agent(cell, Road)
    current_light = get_agent(cell, Traffic_Light)

    # Connections from a road
    if current_road is not None:

        current_dx, current_dy = DIRECTIONS[current_road.direction]

        for dx, dy in DIRECTIONS.values():
            next_position = (x + dx, y + dy)

            if not (0 <= next_position[0] < model.width and 0 <= next_position[1] < model.height):
                continue

            next_cell = model.grid[next_position]

            if next_cell in blocked_cells:
                continue

            next_road = get_agent(next_cell, Road)
            next_light = get_agent(next_cell, Traffic_Light)
            next_destination = get_agent(next_cell, Destination)

            if next_road is not None:
                next_dx, next_dy = DIRECTIONS[next_road.direction]

                # Compare the movement with the current and next roads
                movement_dot = dx * current_dx + dy * current_dy
                next_dot = dx * next_dx + dy * next_dy

                # Continue in the current direction
                straight = (
                    (dx, dy) == (current_dx, current_dy)
                    and next_dot >= 0
                )

                # Turn into a perpendicular road
                turn = (
                    movement_dot == 0
                    and (next_dx, next_dy) == (dx, dy)
                )

                # Change lanes near an intersection
                lane_change = (
                    movement_dot == 0
                    and (next_dx, next_dy) == (current_dx, current_dy)
                    and (
                        has_perpendicular_road(model, cell)
                        or has_perpendicular_road(model, next_cell)
                    )
                )

                if straight or turn or lane_change:
                    neighbors.append(next_cell)

            # Enter a traffic light by continuing forward
            elif next_light is not None:
                if (dx, dy) == (current_dx, current_dy):
                    neighbors.append(next_cell)

            # Allow access to an adjacent destination
            elif next_destination is not None:
                neighbors.append(next_cell)

    # Connections from a traffic light
    elif current_light is not None:

        for dx, dy in DIRECTIONS.values():

            next_position = (x + dx, y + dy)

            if not (0 <= next_position[0] < model.width and 0 <= next_position[1] < model.height):
                continue

            next_cell = model.grid[next_position]

            if next_cell in blocked_cells:
                continue

            next_road = get_agent(next_cell, Road)
            next_destination = get_agent(next_cell, Destination)

            if next_road is not None:
                next_dx, next_dy = DIRECTIONS[next_road.direction]

                # Do not enter a road against its traffic direction
                direction_dot = dx * next_dx + dy * next_dy

                if direction_dot >= 0:
                    neighbors.append(next_cell)

            elif next_destination is not None:
                neighbors.append(next_cell)

    return neighbors


def astar(model, start, goal, blocked_cells=None):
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

        for neighbor in get_neighbors(model, current, blocked_cells):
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