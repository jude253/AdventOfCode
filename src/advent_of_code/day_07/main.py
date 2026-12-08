"""Day 7: resolving named 2D points from chained rules.

Each input line defines one named point in one of three ways:

    NAME is at X,Y               a fixed point
    NAME is +DX,-DY from OTHER   OTHER's point plus an offset
    NAME is between ONE and TWO  the midpoint of two other points

Only the points needed for the target are worked out. Lines for
unrelated points are ignored, even ones that can never be solved or
that have more than one rule.

    P is at 4,6  ------------+------------------+
                             |                  v
    Q is +2,-4 from P  --> Q = (6, 2)  -->  R is between P and Q
                                                = (5, 4)

    input.txt --> LocationRule.make_from_line --> LocationMap
                                                     |
                               find_location("R") <--+
                               (depth-first, using a stack)

Part two: the target point cannot be reached by walking the rules
forward, because some of its inputs never get a rule of their own.
Instead, treat every rule (duplicates too) as a linear equation and
solve them all together with exact Gaussian elimination. A point is
pinned down when its reduced row has no other names left in it.

    K is between L and M   -->   2K - L - M = (0, 0)
    L is +2,+0 from M      -->    L - M     = (2, 0)
    K is at 0,0            -->    K         = (0, 0)
                                 -----------------------
                                 L = (1, 0),  M = (-1, 0)

    lines --> LocationRule --> LinearEquation.make_from_rule
                                        |
                                        v
              LinearSystem.make_from_rules --> solved_point("X")

Usage:
    >>> lines = ["R is between P and Q", "P is at 4,6", "Q is +2,-4 from P"]
    >>> LocationMap.make_from_lines(lines).find_location("R")
    (5, 4)
"""

import re
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction

from advent_of_code.utils import get_file_contents

# input_file_path = "input/day_07/test.txt"
input_file_path = "input/day_07/input.txt"

TARGET_NAME = "SHOVEL"
BURIED_POINT_NAME = "X"

Coordinate = tuple[int, int]
FractionPoint = tuple[Fraction, Fraction]

FIXED_PATTERN = re.compile(r"([A-Z]+) is at ([+-]?\d+),([+-]?\d+)")
OFFSET_PATTERN = re.compile(r"([A-Z]+) is ([+-]?\d+),([+-]?\d+) from ([A-Z]+)")
MIDPOINT_PATTERN = re.compile(r"([A-Z]+) is between ([A-Z]+) and ([A-Z]+)")


# --- Coordinate math ---


def add(first: Coordinate, second: Coordinate) -> Coordinate:
    """Return `first + second`, one axis at a time.

    Usage:
        >>> add((4, 6), (2, -4))
        (6, 2)
    """
    return first[0] + second[0], first[1] + second[1]


def midpoint(first: Coordinate, second: Coordinate) -> Coordinate:
    """Return the middle of two points, which must be a whole point.

    Usage:
        >>> midpoint((4, 6), (6, 2))
        (5, 4)
    """
    sum_x = first[0] + second[0]
    sum_y = first[1] + second[1]

    if sum_x % 2 != 0 or sum_y % 2 != 0:
        raise ValueError(f"Midpoint of {first} and {second} is not whole")

    return sum_x // 2, sum_y // 2


# --- One rule per input line ---


@dataclass(frozen=True)
class LocationRule:
    """How to work out one named point from fixed values or other points.

    Usage:
        >>> rule = LocationRule.make_from_line("Q is +2,-4 from P")
        >>> rule._name, rule._source_names
        ('Q', ('P',))
        >>> rule.compute([(4, 6)])
        (6, 2)
    """

    _name: str
    _kind: str
    _source_names: tuple[str, ...]
    _offset: Coordinate

    @classmethod
    def make_from_line(cls, line: str) -> "LocationRule":
        """Parse a fixed, offset or midpoint line into a rule."""
        if match := FIXED_PATTERN.fullmatch(line):
            name, x_text, y_text = match.groups()
            return cls(name, "fixed", (), (int(x_text), int(y_text)))

        if match := OFFSET_PATTERN.fullmatch(line):
            name, dx_text, dy_text, source_name = match.groups()
            offset = (int(dx_text), int(dy_text))
            return cls(name, "offset", (source_name,), offset)

        if match := MIDPOINT_PATTERN.fullmatch(line):
            name, first_name, second_name = match.groups()
            return cls(name, "midpoint", (first_name, second_name), (0, 0))

        raise ValueError(f"Unknown location line: {line}")

    def compute(self, source_points: list[Coordinate]) -> Coordinate:
        """Return this point, given its source points in rule order."""
        match self._kind:
            case "fixed":
                return self._offset
            case "offset":
                return add(source_points[0], self._offset)
            case "midpoint":
                return midpoint(source_points[0], source_points[1])

        raise ValueError(f"Unknown rule kind: {self._kind}")


def find_unknown_sources(
    rule: LocationRule,
    known_points: dict[str, Coordinate],
) -> list[str]:
    """Return the source names of `rule` that are not solved yet.

    Usage:
        >>> rule = LocationRule.make_from_line("R is between P and Q")
        >>> find_unknown_sources(rule, {"P": (4, 6)})
        ['Q']
    """
    return [name for name in rule._source_names if name not in known_points]


# --- All rules together ---


@dataclass(frozen=True)
class LocationMap:
    """Every rule, looked up by name, solved only when asked.

    A name may have several rules. That is fine as long as the name is
    never needed; asking for it raises an error, since the answer would
    be unclear.

    Usage:
        >>> location_map = LocationMap.make_from_lines(
        ...     [
        ...         "M is at 1,1",
        ...         "N is -1,+3 from M",
        ...         "K is at 0,0",
        ...         "K is at 9,9",
        ...     ]
        ... )
        >>> location_map.find_location("N")
        (0, 4)
        >>> location_map.find_location("K")
        Traceback (most recent call last):
        ...
        ValueError: K has 2 rules, so its point is unclear
    """

    _rules_by_name: dict[str, list[LocationRule]]

    @classmethod
    def make_from_lines(cls, lines: list[str]) -> "LocationMap":
        """Parse every line, grouping the rules by the name they define."""
        rules_by_name: defaultdict[str, list[LocationRule]] = defaultdict(list)

        for line in lines:
            rule = LocationRule.make_from_line(line)
            rules_by_name[rule._name].append(rule)

        return cls(dict(rules_by_name))

    def rule_for(self, name: str) -> LocationRule:
        """Return the one rule for `name`; raise if it has none or several."""
        rules = self._rules_by_name.get(name, [])

        if len(rules) == 0:
            raise ValueError(f"No rule defines {name}")
        if len(rules) > 1:
            message = f"{name} has {len(rules)} rules, so its point is unclear"
            raise ValueError(message)

        return rules[0]

    def find_location(self, target_name: str) -> Coordinate:
        """Work out `target_name`, solving only the points it needs.

        Uses a stack instead of recursion, so long chains of rules do
        not hit Python's recursion limit.
        """
        known_points: dict[str, Coordinate] = {}
        waiting_names: set[str] = set()
        names_to_solve = [target_name]

        while names_to_solve:
            name = names_to_solve[-1]
            rule = self.rule_for(name)
            unknown_sources = find_unknown_sources(rule, known_points)

            # All inputs known: solve this point and move on
            if not unknown_sources:
                source_points = [known_points[s] for s in rule._source_names]
                known_points[name] = rule.compute(source_points)
                names_to_solve.pop()
                continue

            # Seen before and still missing inputs: the rules loop
            if name in waiting_names:
                raise ValueError(f"Rules for {name} depend on themselves")

            waiting_names.add(name)
            names_to_solve.extend(unknown_sources)

        return known_points[target_name]


def read_lines(file_path: str) -> list[str]:
    """Read the non-empty lines of `file_path`."""
    return get_file_contents(file_path).strip().splitlines()


def part_one() -> None:
    location_map = LocationMap.make_from_lines(read_lines(input_file_path))
    x, y = location_map.find_location(TARGET_NAME)
    print(f"{x},{y}")


# --- Part two: every rule as a linear equation ---


def to_whole_coordinate(point: FractionPoint) -> Coordinate:
    """Return `point` as whole numbers, or raise if it has a fraction.

    Usage:
        >>> to_whole_coordinate((Fraction(4), Fraction(-6)))
        (4, -6)
    """
    if point[0].denominator != 1 or point[1].denominator != 1:
        raise ValueError(f"{point} is not a whole coordinate")
    return int(point[0]), int(point[1])


@dataclass(frozen=True)
class LinearEquation:
    """`sum(coefficient * point) == constant`, with named unknown points.

        fixed     N = p            -->   N            = p
        offset    N = S + d        -->   N - S        = d
        midpoint  N = (A + B) / 2  -->   2N - A - B   = (0, 0)

    Usage:
        >>> rule = LocationRule.make_from_line("N is +1,-2 from S")
        >>> equation = LinearEquation.make_from_rule(rule)
        >>> equation.names(), equation._constant
        (['N', 'S'], (Fraction(1, 1), Fraction(-2, 1)))
    """

    _coefficients: dict[str, Fraction]
    _constant: FractionPoint

    @classmethod
    def make_from_parts(
        cls,
        coefficients: dict[str, Fraction],
        constant: FractionPoint,
    ) -> "LinearEquation":
        """Build an equation, dropping names whose coefficient is 0."""
        non_zero = {name: c for name, c in coefficients.items() if c != 0}
        return cls(non_zero, constant)

    @classmethod
    def make_from_rule(cls, rule: LocationRule) -> "LinearEquation":
        """Turn a fixed, offset or midpoint rule into an equation."""
        coefficients: defaultdict[str, Fraction] = defaultdict(Fraction)

        name_weight = 2 if rule._kind == "midpoint" else 1
        coefficients[rule._name] += name_weight
        for source_name in rule._source_names:
            coefficients[source_name] -= 1

        # Fixed rules keep their point here, offset rules their offset,
        # and midpoint rules always store (0, 0).
        constant = (Fraction(rule._offset[0]), Fraction(rule._offset[1]))
        return cls.make_from_parts(coefficients, constant)

    def names(self) -> list[str]:
        """Return the names left in this equation, sorted."""
        return sorted(self._coefficients)

    def is_empty(self) -> bool:
        """Return True if no names are left (the rule added nothing new)."""
        return not self._coefficients

    def is_contradiction(self) -> bool:
        """Return True if no names are left but the constant is not 0."""
        return self.is_empty() and self._constant != (0, 0)

    def scaled_for(self, name: str) -> "LinearEquation":
        """Divide through so that `name` has a coefficient of 1."""
        scale = self._coefficients[name]
        coefficients = {n: c / scale for n, c in self._coefficients.items()}
        constant = (self._constant[0] / scale, self._constant[1] / scale)
        return LinearEquation(coefficients, constant)

    def eliminate(self, name: str, pivot: "LinearEquation") -> "LinearEquation":
        """Remove `name` using `pivot`, where `name` has coefficient 1."""
        factor = self._coefficients.get(name)
        if factor is None:
            return self

        coefficients = defaultdict(Fraction, self._coefficients)
        for pivot_name, pivot_coefficient in pivot._coefficients.items():
            coefficients[pivot_name] -= factor * pivot_coefficient

        constant = (
            self._constant[0] - factor * pivot._constant[0],
            self._constant[1] - factor * pivot._constant[1],
        )
        return LinearEquation.make_from_parts(coefficients, constant)


def reduce_by_pivots(
    equation: LinearEquation,
    pivot_rows: dict[str, LinearEquation],
) -> LinearEquation:
    """Remove every name from `equation` that already has a pivot row."""
    for name in equation.names():
        if name in pivot_rows:
            equation = equation.eliminate(name, pivot_rows[name])
    return equation


@dataclass(frozen=True)
class LinearSystem:
    """Every rule's equation, reduced so each pivot name has one row.

    This is reduced row echelon form: a pivot name appears only in its
    own row, so a row with just one name is a solved point.

    Usage:
        >>> lines = ["K is between L and M", "L is +2,+0 from M", "K is at 0,0"]
        >>> rules = [LocationRule.make_from_line(line) for line in lines]
        >>> system = LinearSystem.make_from_rules(rules)
        >>> system.solved_point("L"), system.solved_point("M")
        ((1, 0), (-1, 0))
    """

    _pivot_rows: dict[str, LinearEquation]

    @classmethod
    def make_from_rules(cls, rules: list[LocationRule]) -> "LinearSystem":
        """Add each rule's equation in turn, raising if two rules disagree."""
        pivot_rows: dict[str, LinearEquation] = {}

        for rule in rules:
            equation = LinearEquation.make_from_rule(rule)
            equation = reduce_by_pivots(equation, pivot_rows)

            if equation.is_contradiction():
                raise ValueError(f"Rule for {rule._name} disagrees with others")
            if equation.is_empty():
                continue

            # Make a new pivot, then clear it out of every other row
            pivot_name = equation.names()[0]
            pivot_row = equation.scaled_for(pivot_name)
            pivot_rows = {
                name: row.eliminate(pivot_name, pivot_row)
                for name, row in pivot_rows.items()
            }
            pivot_rows[pivot_name] = pivot_row

        return cls(pivot_rows)

    def solved_point(self, name: str) -> Coordinate:
        """Return the point for `name`, or raise if it is not pinned down."""
        row = self._pivot_rows.get(name)
        if row is None or row.names() != [name]:
            raise ValueError(f"The rules do not pin down {name}")
        return to_whole_coordinate(row._constant)


def part_two() -> None:
    lines = read_lines(input_file_path)
    rules = [LocationRule.make_from_line(line) for line in lines]
    system = LinearSystem.make_from_rules(rules)

    x, y = system.solved_point(BURIED_POINT_NAME)
    print(f"{x},{y}")


if __name__ == "__main__":
    # part_one()
    part_two()
