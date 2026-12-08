"""Day 6: center and placement of a wired light grid.

Part one: find the center light of a square light grid, when all
we know is which lights share a wire.

Only the four corners of a square grid have exactly two wires. The
center light is the single light that is `n - 1` steps away from every
corner, where `n` is the side length.

    5--2--8        corners: 5, 8, 3, 9  (two wires each)
    |  |  |        n = 3, so the center is 2 steps from each corner
    1--4--7        light 4 is 2 steps from 5, 8, 3 and 9
    |  |  |        -> the center light is 4
    3--6--9

    input.txt --> read_wires --> LightGrid --> find_middle_light_id
                                    |
                                    +--> steps from each corner (BFS)

Part two: find where one light sits in real (x, y) coordinates, given
the real coordinates of lights 1 to 3.

First give every light a layout position (column, row) using the steps
from two corners on the same side. Then work out the turn or flip,
scale and shift that move lights 1 to 3 onto their real spots, and
use it to move any other light.

    layout (column, row)            real (x, y), anchors given
    5(0,0)  2(1,0)  8(2,0)          1 -> (12, 50)
    1(0,1)  4(1,1)  7(2,1)    -->   2 -> (10, 48)   ==>  9 -> (14, 46)
    3(0,2)  6(1,2)  9(2,2)          3 -> (14, 50)

    LightGrid --> find_layout_coordinates --+
                                            v
    anchors 1, 2, 3 --> GridPlacement.make_from_anchors --> place

Usage:
    >>> manual_lines = ["1-5,4,3", "2-5,4,8", "7-9,4,8", "6-3,4,9"]
    >>> grid = LightGrid.make_from_manual_lines(manual_lines)
    >>> grid.find_middle_light_id()
    4
    >>> anchors = {1: (12, 50), 2: (10, 48), 3: (14, 50)}
    >>> find_light_coordinate(grid, anchors, light_id=9)
    (14, 46)
"""

import math
from collections import defaultdict, deque
from dataclasses import dataclass
from fractions import Fraction

from advent_of_code.utils import get_file_contents

# input_file_path = "input/day_06/test.txt"
input_file_path = "input/day_06/input.txt"

Coordinate = tuple[int, int]
Matrix = tuple[tuple[Fraction, Fraction], tuple[Fraction, Fraction]]

ANCHOR_COORDINATES: dict[int, Coordinate] = {
    1: (47, 30),
    2: (29, 59),
    3: (56, 35),
}
TARGET_LIGHT_ID = 2026


# --- Reading the instruction manual ---


def parse_manual_line(line: str) -> tuple[int, list[int]]:
    """Split a line like `4-1,2,6` into a light and the lights it wires to.

    Usage:
        >>> parse_manual_line("4-1,2,6")
        (4, [1, 2, 6])
    """
    light_text, wired_text = line.split("-")
    wired_ids = [int(wired_id) for wired_id in wired_text.split(",")]
    return int(light_text), wired_ids


def read_wires(manual_lines: list[str]) -> dict[int, set[int]]:
    """Map each light to every light it is wired to, in both directions.

    Usage:
        >>> read_wires(["3-5"])
        {3: {5}, 5: {3}}
    """
    wires_by_light: defaultdict[int, set[int]] = defaultdict(set)

    for line in manual_lines:
        light_id, wired_ids = parse_manual_line(line)
        for wired_id in wired_ids:
            wires_by_light[light_id].add(wired_id)
            wires_by_light[wired_id].add(light_id)

    return dict(wires_by_light)


def read_manual_lines(file_path: str) -> list[str]:
    """Read the non-empty lines of the manual in `file_path`."""
    return get_file_contents(file_path).strip().splitlines()


# --- Coordinate math ---


def subtract(first: Coordinate, second: Coordinate) -> Coordinate:
    """Return `first - second`, one axis at a time.

    Usage:
        >>> subtract((5, 7), (2, 3))
        (3, 4)
    """
    return first[0] - second[0], first[1] - second[1]


def layout_coordinate(
    steps_from_first: int,
    steps_from_second: int,
    side_steps: int,
) -> Coordinate:
    """Turn steps from two corners on one side into (column, row).

    With the first corner at (0, 0) and the second at (side_steps, 0):
        steps_from_first  = column + row
        steps_from_second = (side_steps - column) + row

    Usage:
        >>> layout_coordinate(3, 1, side_steps=2)
        (2, 1)
    """
    column = (steps_from_first - steps_from_second + side_steps) // 2
    row = (steps_from_first + steps_from_second - side_steps) // 2
    return column, row


def solve_linear_map(
    layout_steps: tuple[Coordinate, Coordinate],
    actual_steps: tuple[Coordinate, Coordinate],
) -> Matrix:
    """Find the 2x2 matrix that turns each layout step into its actual step.

    Usage:
        >>> solve_linear_map(((1, 0), (0, 1)), ((0, 2), (-2, 0)))
        ((Fraction(0, 1), Fraction(-2, 1)), (Fraction(2, 1), Fraction(0, 1)))
    """
    (u1x, u1y), (u2x, u2y) = layout_steps
    (v1x, v1y), (v2x, v2y) = actual_steps

    determinant = u1x * u2y - u2x * u1y
    if determinant == 0:
        raise ValueError("Anchor lights are in a straight line")

    return (
        (
            Fraction(v1x * u2y - v2x * u1y, determinant),
            Fraction(v2x * u1x - v1x * u2x, determinant),
        ),
        (
            Fraction(v1y * u2y - v2y * u1y, determinant),
            Fraction(v2y * u1x - v1y * u2x, determinant),
        ),
    )


def is_turn_or_flip_with_scale(matrix: Matrix) -> bool:
    """Return True if `matrix` only turns or flips, then scales evenly.

    Usage:
        >>> one, zero = Fraction(1), Fraction(0)
        >>> is_turn_or_flip_with_scale(((zero, one), (one, zero)))
        True
    """
    (a, b), (c, d) = matrix
    is_turn = a == d and b == -c
    is_flip = a == -d and b == c
    has_size = a != 0 or b != 0
    return (is_turn or is_flip) and has_size


# --- The light grid ---


@dataclass(frozen=True)
class LightGrid:
    """A square light grid, known only by its wires.

    Usage:
        >>> grid = LightGrid.make_from_manual_lines(
        ...     ["1-5,4,3", "2-5,4,8", "7-9,4,8", "6-3,4,9"]
        ... )
        >>> sorted(grid._corner_ids)
        [3, 5, 8, 9]
    """

    _wires_by_light: dict[int, set[int]]
    _side_length: int
    _corner_ids: tuple[int, ...]

    @classmethod
    def make_from_manual_lines(cls, manual_lines: list[str]) -> "LightGrid":
        """Build the grid, checking it is square, odd sized, with 4 corners."""
        wires_by_light = read_wires(manual_lines)
        light_count = len(wires_by_light)
        side_length = math.isqrt(light_count)

        if side_length * side_length != light_count:
            raise ValueError(f"{light_count} lights do not make a square")
        if side_length % 2 == 0:
            raise ValueError("An even sized grid has no single middle light")

        corner_ids = tuple(
            light_id
            for light_id, wired_ids in wires_by_light.items()
            if len(wired_ids) == 2
        )
        if len(corner_ids) != 4:
            raise ValueError(f"Expected 4 corners, found {len(corner_ids)}")

        return cls(wires_by_light, side_length, corner_ids)

    def count_steps_from(self, start_id: int) -> dict[int, int]:
        """Return the fewest wire steps from `start_id` to every light (BFS)."""
        steps_by_light = {start_id: 0}
        lights_to_visit = deque([start_id])

        while lights_to_visit:
            light_id = lights_to_visit.popleft()
            for wired_id in self._wires_by_light[light_id]:
                if wired_id not in steps_by_light:
                    steps_by_light[wired_id] = steps_by_light[light_id] + 1
                    lights_to_visit.append(wired_id)

        return steps_by_light

    def find_middle_light_id(self) -> int:
        """Return the light that is `n - 1` steps from all four corners."""
        steps_from_corners = [
            self.count_steps_from(corner_id) for corner_id in self._corner_ids
        ]
        middle_steps = self._side_length - 1

        for light_id in self._wires_by_light:
            corner_distances = [steps[light_id] for steps in steps_from_corners]
            if all(distance == middle_steps for distance in corner_distances):
                return light_id

        raise ValueError("No light is the same distance from every corner")

    def find_layout_coordinates(self) -> dict[int, Coordinate]:
        """Give every light a (column, row), up to a turn or flip.

        Uses one corner as (0, 0) and a corner on the same side as the
        end of row 0.
        """
        side_steps = self._side_length - 1
        first_corner_id = self._corner_ids[0]
        steps_from_first = self.count_steps_from(first_corner_id)

        second_corner_id = next(
            corner_id
            for corner_id in self._corner_ids
            if steps_from_first[corner_id] == side_steps
        )
        steps_from_second = self.count_steps_from(second_corner_id)

        return {
            light_id: layout_coordinate(
                steps_from_first[light_id],
                steps_from_second[light_id],
                side_steps,
            )
            for light_id in self._wires_by_light
        }


# --- Placing the grid at its real coordinates ---


@dataclass(frozen=True)
class GridPlacement:
    """Moves layout positions to real coordinates: turn or flip, scale,
    then shift.

    Usage:
        >>> placement = GridPlacement.make_from_anchors(
        ...     layout_points=[(0, 0), (1, 0), (0, 1)],
        ...     actual_points=[(10, 10), (10, 12), (8, 10)],
        ... )
        >>> placement.place((1, 1))
        (8, 12)
    """

    _layout_origin: Coordinate
    _actual_origin: Coordinate
    _matrix: Matrix

    @classmethod
    def make_from_anchors(
        cls,
        layout_points: list[Coordinate],
        actual_points: list[Coordinate],
    ) -> "GridPlacement":
        """Build a placement from three lights' layout and real spots."""
        if len(layout_points) != 3 or len(actual_points) != 3:
            raise ValueError("Need exactly three anchor lights")

        layout_origin, *other_layout_points = layout_points
        actual_origin, *other_actual_points = actual_points

        layout_steps = (
            subtract(other_layout_points[0], layout_origin),
            subtract(other_layout_points[1], layout_origin),
        )
        actual_steps = (
            subtract(other_actual_points[0], actual_origin),
            subtract(other_actual_points[1], actual_origin),
        )
        matrix = solve_linear_map(layout_steps, actual_steps)

        if not is_turn_or_flip_with_scale(matrix):
            raise ValueError("Anchors do not fit a turned or flipped grid")

        return cls(layout_origin, actual_origin, matrix)

    def place(self, layout_point: Coordinate) -> Coordinate:
        """Return the real coordinate of a layout position."""
        step_x, step_y = subtract(layout_point, self._layout_origin)
        (a, b), (c, d) = self._matrix

        actual_x = self._actual_origin[0] + a * step_x + b * step_y
        actual_y = self._actual_origin[1] + c * step_x + d * step_y

        if actual_x.denominator != 1 or actual_y.denominator != 1:
            raise ValueError(f"{layout_point} does not land on whole numbers")

        return int(actual_x), int(actual_y)


def find_light_coordinate(
    grid: LightGrid,
    anchor_coordinates: dict[int, Coordinate],
    light_id: int,
) -> Coordinate:
    """Return the real coordinate of `light_id`, given the anchor lights."""
    layout_by_light = grid.find_layout_coordinates()
    anchor_ids = sorted(anchor_coordinates)

    layout_points = [layout_by_light[anchor_id] for anchor_id in anchor_ids]
    actual_points = [anchor_coordinates[anchor_id] for anchor_id in anchor_ids]

    placement = GridPlacement.make_from_anchors(layout_points, actual_points)
    return placement.place(layout_by_light[light_id])


def part_one() -> None:
    manual_lines = read_manual_lines(input_file_path)
    grid = LightGrid.make_from_manual_lines(manual_lines)
    print(grid.find_middle_light_id())


def part_two() -> None:
    manual_lines = read_manual_lines(input_file_path)
    grid = LightGrid.make_from_manual_lines(manual_lines)

    x, y = find_light_coordinate(grid, ANCHOR_COORDINATES, TARGET_LIGHT_ID)
    print(f"{x},{y}")


if __name__ == "__main__":
    # part_one()
    part_two()
