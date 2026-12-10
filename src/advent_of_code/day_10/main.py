"""Day 10: moving robots into shelters through walled mazes.

The input is a set of maze regions split by blank lines. In each
region, `#` is a wall, `.` is open floor, `@` is a robot, and `S` is a
shelter. A robot moves one grid step at a time (no diagonals), and
each shelter can hold only one robot at the end.

In these mazes the walls split each region into closed-off areas, and
each area holds exactly one robot and one shelter. So robots can never
get in each other's way, and a region's answer is just the sum of each
robot's shortest walk (found with a breadth-first search) to its one
reachable shelter. The code checks this holds and raises if not.

    #######
    #@.#.@#     left robot:  down, down, right  -->  3 steps
    #.##S.#     right robot: left, down         -->  2 steps
    #.S####
    #######     region total: 3 + 2 = 5

    input.txt --> read_regions --> Region.make_from_block
                                          |
                     fewest_moves  <------+  (BFS from each robot)
                          |
                     multiply every region's total together

Part two: one instruction now moves all robots in the region the same
way; a robot facing a wall stays put. A robot sitting in its shelter
still moves if it can, so all robots must be in their shelters at the
same moment.

The search state is every robot's position together. Search it with
A*: the cost so far is the instruction count, and the guess for what
is left is the largest steps-to-shelter of any robot. One instruction
moves each robot at most one step, so the guess never overshoots and
the first finished state found has the shortest instruction list.

    #######
    #@.#@.#     down:  left (2,1)  right (2,4)
    #.##..#     right: left stays  right (2,5)   (wall to its right)
    #S.#.S#     down:  left (3,1)  right (3,5)   both sheltered
    #######     --> 3 instructions (one at a time took 2 + 3 = 5)

    Region --> make_robot_movers --> [RobotMover, ...]
                                            |
                        fewest_broadcasts <-+  (A* over joint positions)

Some regions have no answer at all: robots can keep pulling each other
back out of their shelters. Then `fewest_broadcasts` raises.

Usage:
    >>> region = Region.make_from_block("#######\\n#@.#.@#\\n#.##S.#\\n"
    ...     "#.S####\\n#######")
    >>> region.fewest_moves()
    5
    >>> region = Region.make_from_block("#######\\n#@.#@.#\\n#.##..#\\n"
    ...     "#S.#.S#\\n#######")
    >>> fewest_broadcasts(make_robot_movers(region))
    3
"""

import heapq
import math
from collections import deque
from dataclasses import dataclass

from advent_of_code.utils import get_file_contents

# input_file_path = "input/day_10/test.txt"
input_file_path = "input/day_10/input.txt"

Cell = tuple[int, int]  # (row, column)

WALL = "#"
FLOOR = "."
ROBOT = "@"
SHELTER = "S"
MAZE_CHARS = frozenset({WALL, FLOOR, ROBOT, SHELTER})

STEPS: tuple[Cell, ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))

DIRECTION_STEPS: dict[str, Cell] = {
    "U": (-1, 0),
    "D": (1, 0),
    "L": (0, -1),
    "R": (0, 1),
}

Positions = tuple[Cell, ...]  # every robot's cell, in robot order


# --- Walking the maze ---


def steps_from(start: Cell, open_cells: frozenset[Cell]) -> dict[Cell, int]:
    """Return the fewest steps from `start` to every reachable open cell.

    Usage:
        >>> open_cells = frozenset({(0, 0), (0, 1), (1, 1)})
        >>> steps_from((0, 0), open_cells)
        {(0, 0): 0, (0, 1): 1, (1, 1): 2}
    """
    steps_by_cell = {start: 0}
    cells_to_visit = deque([start])

    while cells_to_visit:
        row, column = cells_to_visit.popleft()
        for row_step, column_step in STEPS:
            neighbor = (row + row_step, column + column_step)
            if neighbor in open_cells and neighbor not in steps_by_cell:
                steps_by_cell[neighbor] = steps_by_cell[(row, column)] + 1
                cells_to_visit.append(neighbor)

    return steps_by_cell


def cells_with(lines: list[str], char: str) -> list[Cell]:
    """Return every cell in `lines` holding `char`, in reading order.

    Usage:
        >>> cells_with(["#@.", ".@#"], "@")
        [(0, 1), (1, 1)]
    """
    return [
        (row, column)
        for row, line in enumerate(lines)
        for column, cell_char in enumerate(line)
        if cell_char == char
    ]


# --- One region ---


@dataclass(frozen=True)
class Region:
    """One maze: its open cells, robot starts, and shelters.

    Usage:
        >>> region = Region.make_from_block("#####\\n#@.S#\\n#####")
        >>> region._robots, sorted(region._shelters)
        (((1, 1),), [(1, 3)])
    """

    _open_cells: frozenset[Cell]  # floor, robot and shelter cells
    _robots: tuple[Cell, ...]
    _shelters: frozenset[Cell]

    @classmethod
    def make_from_block(cls, block: str) -> "Region":
        """Parse one region, checking its characters and counts."""
        lines = block.strip().splitlines()

        unknown_chars = sorted(set("".join(lines)) - MAZE_CHARS)
        if unknown_chars:
            raise ValueError(f"Unknown maze characters: {unknown_chars}")

        robots = tuple(cells_with(lines, ROBOT))
        shelters = frozenset(cells_with(lines, SHELTER))
        robot_count, shelter_count = len(robots), len(shelters)
        if robot_count != shelter_count:
            raise ValueError(f"{robot_count} robots, {shelter_count} shelters")

        floor_cells = frozenset(cells_with(lines, FLOOR))
        open_cells = floor_cells | set(robots) | shelters
        return cls(open_cells, robots, shelters)

    def shelter_steps(self, robot: Cell) -> dict[Cell, int]:
        """Return the steps from `robot` to each shelter it can reach."""
        steps_by_cell = steps_from(robot, self._open_cells)
        return {
            shelter: steps
            for shelter, steps in steps_by_cell.items()
            if shelter in self._shelters
        }

    def fewest_moves(self) -> int:
        """Return the total steps for every robot to reach its shelter.

        Raises if a robot can reach more or fewer than one shelter, or
        two robots share one, since then robots could get in each
        other's way and this simple sum would not be safe.
        """
        total_steps = 0
        claimed_shelters: set[Cell] = set()

        for robot in self._robots:
            reachable = self.shelter_steps(robot)
            if len(reachable) != 1:
                message = f"Robot {robot} reaches {len(reachable)} shelters"
                raise ValueError(message)

            shelter, steps = next(iter(reachable.items()))
            if shelter in claimed_shelters:
                raise ValueError(f"Two robots can only reach shelter {shelter}")

            claimed_shelters.add(shelter)
            total_steps += steps

        return total_steps


def read_regions(file_path: str) -> list[Region]:
    """Read every blank-line-separated region in `file_path`."""
    blocks = get_file_contents(file_path).strip().split("\n\n")
    return [Region.make_from_block(block) for block in blocks]


def part_one() -> None:
    regions = read_regions(input_file_path)
    print(math.prod(region.fewest_moves() for region in regions))


# --- Part two: one robot in its own closed-off area ---


@dataclass(frozen=True)
class RobotMover:
    """One robot's area, its shelter, and the steps left from each cell.

    Usage:
        >>> region = Region.make_from_block("#####\\n#@.S#\\n#####")
        >>> mover = RobotMover.make_from_region(region, (1, 1))
        >>> mover.move((1, 1), "R"), mover.move((1, 1), "U")
        ((1, 2), (1, 1))
        >>> mover.steps_left((1, 1))
        2
    """

    _start: Cell
    _shelter: Cell
    _steps_to_shelter: dict[Cell, int]  # keys are the robot's whole area

    @classmethod
    def make_from_region(cls, region: Region, robot: Cell) -> "RobotMover":
        """Build a mover, checking the robot's area has exactly one shelter."""
        area = frozenset(steps_from(robot, region._open_cells))
        shelters = sorted(area & region._shelters)

        if len(shelters) != 1:
            message = f"Robot {robot} has {len(shelters)} shelters in its area"
            raise ValueError(message)

        steps_to_shelter = steps_from(shelters[0], area)
        return cls(robot, shelters[0], steps_to_shelter)

    def move(self, position: Cell, direction: str) -> Cell:
        """Return where the robot ends up; a wall means it stays put."""
        row_step, column_step = DIRECTION_STEPS[direction]
        target = (position[0] + row_step, position[1] + column_step)
        if target in self._steps_to_shelter:
            return target
        return position

    def steps_left(self, position: Cell) -> int:
        """Return the fewest steps from `position` to the shelter."""
        return self._steps_to_shelter[position]


def make_robot_movers(region: Region) -> list[RobotMover]:
    """Return a mover per robot, checking no two share a shelter."""
    robots = region._robots
    movers = [RobotMover.make_from_region(region, robot) for robot in robots]

    shelters = [mover._shelter for mover in movers]
    if len(set(shelters)) != len(shelters):
        raise ValueError("Two robots share the same shelter area")

    return movers


# --- Part two: searching joint positions with A* ---


def broadcast(
    movers: list[RobotMover],
    positions: Positions,
    direction: str,
) -> Positions:
    """Return every robot's position after one shared instruction."""
    return tuple(
        mover.move(position, direction)
        for mover, position in zip(movers, positions, strict=True)
    )


def steps_left_guess(movers: list[RobotMover], positions: Positions) -> int:
    """Return the most steps any robot still needs (never too high)."""
    return max(
        mover.steps_left(position)
        for mover, position in zip(movers, positions, strict=True)
    )


def fewest_broadcasts(movers: list[RobotMover]) -> int:
    """Return the fewest shared instructions that shelter every robot.

    Usage:
        >>> stuck = Region.make_from_block("#######\\n#@.#.@#\\n#.##S.#\\n"
        ...     "#.S####\\n#######")
        >>> fewest_broadcasts(make_robot_movers(stuck))
        Traceback (most recent call last):
        ...
        ValueError: No instruction list shelters every robot at once
    """
    start: Positions = tuple(mover._start for mover in movers)
    goal: Positions = tuple(mover._shelter for mover in movers)
    best_cost = {start: 0}
    frontier = [(steps_left_guess(movers, start), 0, start)]

    while frontier:
        _estimate, cost, positions = heapq.heappop(frontier)
        if positions == goal:
            return cost
        if cost > best_cost[positions]:
            continue  # a cheaper way here was already found

        for direction in DIRECTION_STEPS:
            next_positions = broadcast(movers, positions, direction)
            next_cost = cost + 1
            if next_cost < best_cost.get(next_positions, next_cost + 1):
                best_cost[next_positions] = next_cost
                estimate = next_cost + steps_left_guess(movers, next_positions)
                entry = (estimate, next_cost, next_positions)
                heapq.heappush(frontier, entry)

    raise ValueError("No instruction list shelters every robot at once")


def part_two() -> None:
    regions = read_regions(input_file_path)
    region_counts = []
    for region in regions:
        movers = make_robot_movers(region)
        region_counts.append(fewest_broadcasts(movers))

    print(math.prod(region_counts))


if __name__ == "__main__":
    # part_one()
    part_two()
