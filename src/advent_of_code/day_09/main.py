"""Day 9: working out the shapes of unknown board traces.

Each board cell is blocked `#`, unknown `.`, or a trace
that links exactly two of its four sides:

    |  up + down      -  left + right
    F  down + right   7  down + left
    L  up + right     J  up + left

So an unknown cell can be any of these six shapes. A shape only fits
if every neighbor still has some option that agrees about the shared
side (both link, or neither does). Off-board counts as blocked.
Throw away shapes that do not fit, over and over, until nothing
changes. Cells left with one option are solved.

    blank board        after narrowing
    . . . .            F . . 7
    . . . .    -->     | . . |
    . . . .            L . . J

    the corners can only point inward; then each edge cell has two
    solved neighbors pointing at it. The middle stays unknown.

Each solved trace costs (base time) x (1 + row + 1000 * column).

    input.txt --> Board.make_from_lines --> deduce --> print_time

Part two: fill in every unknown so all traces join into one closed
loop. Think in links (the shared side between two touching trace
cells), each one on, off, or not decided yet. Two rules, repeated
until nothing changes:

    1. Two sides per cell: if a cell already has 2 links on, its other
       links are off; if exactly 2 could still be on, they are on.
    2. No early loops: if a link would join the two ends of the same
       open path, it would close a loop too soon, so it is off (unless
       that path already holds every trace cell).

    . . . .                  F 7 F 7
    . | . .    -- rules -->  | | | |     every link decided, and the
    . . . .                  | L J |     result is one single loop
    . . . .                  L - - J

    input.txt --> LoopBoard.make_from_lines --> solve --> Board
                                                            |
                                                 print_time <--+

Usage:
    >>> board = Board.make_from_lines(["....", "....", "...."]).deduce()
    >>> print(board.render())
    F..7
    |..|
    L..J
    >>> board.print_time()
    66092
    >>> loop_board = LoopBoard.make_from_lines(["....", ".|..", "....", "...."])
    >>> print(loop_board.solve().render())
    F7F7
    ||||
    |LJ|
    L--J
"""

from dataclasses import dataclass

from advent_of_code.utils import get_file_contents

# input_file_path = "input/day_09/test.txt"
input_file_path = "input/day_09/input.txt"

Cell = tuple[int, int]  # (row, column)
Edge = tuple[Cell, Cell]  # two touching cells, smaller cell first

OBSTRUCTION = "#"
UNKNOWN = "."

# Which sides each shape links to: Up, Down, Left, Right
LINKED_SIDES: dict[str, frozenset[str]] = {
    "|": frozenset("UD"),
    "-": frozenset("LR"),
    "F": frozenset("DR"),
    "7": frozenset("DL"),
    "L": frozenset("UR"),
    "J": frozenset("UL"),
    OBSTRUCTION: frozenset(),
}
TRACE_SHAPES = frozenset(LINKED_SIDES) - {OBSTRUCTION}
OFF_BOARD_OPTIONS = frozenset({OBSTRUCTION})

SIDE_STEPS: dict[str, Cell] = {
    "U": (-1, 0),
    "D": (1, 0),
    "L": (0, -1),
    "R": (0, 1),
}
OPPOSITE_SIDE = {"U": "D", "D": "U", "L": "R", "R": "L"}

BASE_PRINT_TIME = {"|": 2, "-": 3, "F": 5, "7": 7, "L": 11, "J": 13}
ROW_WEIGHT = 1
COLUMN_WEIGHT = 1000


# --- Small helpers ---


def links_toward(shape: str, side: str) -> bool:
    """Return True if `shape` links to its `side` neighbor.

    Usage:
        >>> links_toward("F", "D"), links_toward("F", "U")
        (True, False)
    """
    return side in LINKED_SIDES[shape]


def options_for_char(char: str) -> frozenset[str]:
    """Return the shapes a board character could be.

    Usage:
        >>> sorted(options_for_char("J")), len(options_for_char("."))
        (['J'], 6)
    """
    if char == UNKNOWN:
        return TRACE_SHAPES
    if char in LINKED_SIDES:
        return frozenset({char})
    raise ValueError(f"Unknown board character: {char!r}")


def position_factor(cell: Cell) -> int:
    """Return the cost multiplier for a cell.

    Usage:
        >>> position_factor((0, 0)), position_factor((4, 2))
        (1, 2005)
    """
    row, column = cell
    return 1 + ROW_WEIGHT * row + COLUMN_WEIGHT * column


# --- Narrowing the options ---


def neighbor_options(
    options_by_cell: dict[Cell, frozenset[str]],
    cell: Cell,
    side: str,
) -> frozenset[str]:
    """Return the options of the neighbor on `side` (off board: `#`)."""
    row_step, column_step = SIDE_STEPS[side]
    neighbor = (cell[0] + row_step, cell[1] + column_step)
    return options_by_cell.get(neighbor, OFF_BOARD_OPTIONS)


def shape_fits(
    shape: str,
    cell: Cell,
    options_by_cell: dict[Cell, frozenset[str]],
) -> bool:
    """Return True if every neighbor can agree with `shape` at `cell`."""
    for side in SIDE_STEPS:
        wants_link = links_toward(shape, side)
        back_side = OPPOSITE_SIDE[side]
        neighbor_shapes = neighbor_options(options_by_cell, cell, side)

        if not any(
            links_toward(neighbor_shape, back_side) == wants_link
            for neighbor_shape in neighbor_shapes
        ):
            return False

    return True


def narrow_cell(
    cell: Cell,
    options_by_cell: dict[Cell, frozenset[str]],
) -> frozenset[str]:
    """Return the options of `cell` that still fit, or raise if none do."""
    kept = frozenset(
        shape
        for shape in options_by_cell[cell]
        if shape_fits(shape, cell, options_by_cell)
    )
    if not kept:
        raise ValueError(f"No shape fits at {cell}")
    return kept


def narrow_until_stable(
    options_by_cell: dict[Cell, frozenset[str]],
) -> dict[Cell, frozenset[str]]:
    """Narrow every cell again and again until a full pass changes nothing."""
    options_by_cell = dict(options_by_cell)
    changed = True

    while changed:
        changed = False
        for cell, options in options_by_cell.items():
            kept = narrow_cell(cell, options_by_cell)
            if kept != options:
                options_by_cell[cell] = kept
                changed = True

    return options_by_cell


# --- The board ---


@dataclass(frozen=True)
class Board:
    """Every cell's possible shapes. One option means the cell is solved.

    Usage:
        >>> board = Board.make_from_lines(["-#", ".."])
        >>> board.render()
        '-#\\n..'
    """

    _height: int
    _width: int
    _options_by_cell: dict[Cell, frozenset[str]]

    @classmethod
    def make_from_lines(cls, lines: list[str]) -> "Board":
        """Build a board from equal-length lines of board characters."""
        if not lines:
            raise ValueError("Board has no lines")

        width = len(lines[0])
        if any(len(line) != width for line in lines):
            raise ValueError("Board lines are not all the same length")

        options_by_cell = {
            (row, column): options_for_char(char)
            for row, line in enumerate(lines)
            for column, char in enumerate(line)
        }
        return cls(len(lines), width, options_by_cell)

    def deduce(self) -> "Board":
        """Return a new board with every cell narrowed as far as it goes."""
        narrowed = narrow_until_stable(self._options_by_cell)
        return Board(self._height, self._width, narrowed)

    def solved_shape(self, cell: Cell) -> str:
        """Return the cell's shape if solved, otherwise `.`."""
        options = self._options_by_cell[cell]
        if len(options) == 1:
            return next(iter(options))
        return UNKNOWN

    def render_row(self, row: int) -> str:
        """Return one row as text, with unsolved cells shown as `.`."""
        columns = range(self._width)
        return "".join(self.solved_shape((row, column)) for column in columns)

    def render(self) -> str:
        """Return the board as text, with unsolved cells shown as `.`."""
        rows = [self.render_row(row) for row in range(self._height)]
        return "\n".join(rows)

    def print_time(self) -> int:
        """Sum the cost of each solved trace; blocked cells cost nothing."""
        total = 0
        for cell in self._options_by_cell:
            shape = self.solved_shape(cell)
            if shape in BASE_PRINT_TIME:
                total += BASE_PRINT_TIME[shape] * position_factor(cell)
        return total


def read_lines(file_path: str) -> list[str]:
    """Read the non-empty lines of `file_path`."""
    return get_file_contents(file_path).strip().splitlines()


def part_one() -> None:
    board = Board.make_from_lines(read_lines(input_file_path))
    print(board.deduce().print_time())


# --- Part two: cell and link helpers ---


def neighbor_cell(cell: Cell, side: str) -> Cell:
    """Return the cell on `side` of `cell`.

    Usage:
        >>> neighbor_cell((2, 3), "U"), neighbor_cell((2, 3), "R")
        ((1, 3), (2, 4))
    """
    row_step, column_step = SIDE_STEPS[side]
    return cell[0] + row_step, cell[1] + column_step


def edge_between(first: Cell, second: Cell) -> Edge:
    """Return the link key for two touching cells, smaller cell first.

    Usage:
        >>> edge_between((1, 1), (0, 1))
        ((0, 1), (1, 1))
    """
    return (first, second) if first < second else (second, first)


def shape_from_sides(sides: frozenset[str]) -> str:
    """Return the trace shape that links exactly `sides`.

    Usage:
        >>> shape_from_sides(frozenset("UR"))
        'L'
    """
    for shape in TRACE_SHAPES:
        if LINKED_SIDES[shape] == sides:
            return shape
    raise ValueError(f"No trace links exactly the sides {sorted(sides)}")


def edges_to_trace_neighbors(
    cell: Cell,
    trace_cells: frozenset[Cell],
) -> tuple[Edge, ...]:
    """Return a link for each side of `cell` that touches a trace cell."""
    edges = []
    for side in SIDE_STEPS:
        neighbor = neighbor_cell(cell, side)
        if neighbor in trace_cells:
            edges.append(edge_between(cell, neighbor))
    return tuple(edges)


def read_given_links(
    board: Board,
    trace_cells: frozenset[Cell],
) -> dict[Edge, bool]:
    """Return the on/off links fixed by the traces already on the board."""
    given_links: dict[Edge, bool] = {}

    for cell in sorted(trace_cells):
        shape = board.solved_shape(cell)
        if shape == UNKNOWN:
            continue

        for side in SIDE_STEPS:
            wants_link = links_toward(shape, side)
            neighbor = neighbor_cell(cell, side)
            if neighbor not in trace_cells:
                if wants_link:
                    raise ValueError(f"Trace at {cell} links to a blocked side")
                continue

            edge = edge_between(cell, neighbor)
            if given_links.get(edge, wants_link) != wants_link:
                raise ValueError(f"Traces disagree about the link {edge}")
            given_links[edge] = wants_link

    return given_links


# --- Part two: the two rules ---


def apply_two_sides_rule(
    edges: tuple[Edge, ...],
    links: dict[Edge, bool],
) -> bool:
    """Decide a cell's links when its count of 2 forces them.

    Returns True if any link was decided.
    """
    on_count = sum(links.get(edge) is True for edge in edges)
    undecided = [edge for edge in edges if edge not in links]

    if on_count > 2 or on_count + len(undecided) < 2:
        raise ValueError(f"A cell cannot link exactly two sides: {edges}")

    if undecided and on_count == 2:
        links.update({edge: False for edge in undecided})
        return True
    if undecided and on_count + len(undecided) == 2:
        links.update({edge: True for edge in undecided})
        return True

    return False


def linked_neighbors(
    trace_cells: frozenset[Cell],
    links: dict[Edge, bool],
) -> dict[Cell, list[Cell]]:
    """Return, for each trace cell, the cells it has an `on` link to."""
    neighbors: dict[Cell, list[Cell]] = {cell: [] for cell in trace_cells}
    for (first, second), is_on in links.items():
        if is_on:
            neighbors[first].append(second)
            neighbors[second].append(first)
    return neighbors


def walk_open_path(
    start: Cell,
    neighbors: dict[Cell, list[Cell]],
) -> list[Cell]:
    """Follow `on` links from one end of an open path to the other end.

    `start` must be a path end (exactly one `on` link).
    """
    path = [start]
    previous, current = start, start

    while True:
        next_cells = [cell for cell in neighbors[current] if cell != previous]
        if not next_cells:
            return path
        previous, current = current, next_cells[0]
        path.append(current)


def find_path_ends(
    neighbors: dict[Cell, list[Cell]],
) -> dict[Cell, tuple[Cell, int]]:
    """Map each open path end to (its other end, cells in the path)."""
    ends: dict[Cell, tuple[Cell, int]] = {}

    for cell, linked in neighbors.items():
        if len(linked) == 1 and cell not in ends:
            path = walk_open_path(cell, neighbors)
            ends[cell] = (path[-1], len(path))
            ends[path[-1]] = (cell, len(path))

    return ends


def apply_no_early_loop_rule(
    edges_by_cell: dict[Cell, tuple[Edge, ...]],
    links: dict[Edge, bool],
) -> bool:
    """Turn off links that would close a loop missing some cells.

    Returns True if any link was decided.
    """
    trace_cells = frozenset(edges_by_cell)
    ends = find_path_ends(linked_neighbors(trace_cells, links))
    changed = False

    for first, (second, path_length) in ends.items():
        edge = edge_between(first, second)
        touching = edge in edges_by_cell[first]
        if touching and edge not in links and path_length < len(trace_cells):
            links[edge] = False
            changed = True

    return changed


# --- Part two: solving and checking ---


def count_loop_cells(start: Cell, neighbors: dict[Cell, list[Cell]]) -> int:
    """Walk the loop through `start` and count its cells.

    Every cell on the loop has exactly two `on` links.
    """
    previous, current = start, neighbors[start][0]
    count = 1

    while current != start:
        first, second = neighbors[current]
        next_cell = second if first == previous else first
        previous, current = current, next_cell
        count += 1

    return count


def check_single_loop(
    edges_by_cell: dict[Cell, tuple[Edge, ...]],
    links: dict[Edge, bool],
) -> None:
    """Raise unless every link is decided and they form one loop."""
    all_edges = {edge for edges in edges_by_cell.values() for edge in edges}
    undecided_count = len(all_edges - set(links))
    if undecided_count:
        raise ValueError(f"The rules leave {undecided_count} links undecided")

    trace_cells = frozenset(edges_by_cell)
    neighbors = linked_neighbors(trace_cells, links)
    start = min(trace_cells)
    if count_loop_cells(start, neighbors) != len(trace_cells):
        raise ValueError("The links form more than one loop")


def solve_links(
    edges_by_cell: dict[Cell, tuple[Edge, ...]],
    given_links: dict[Edge, bool],
) -> dict[Edge, bool]:
    """Apply both rules until nothing changes, then check for one loop."""
    links = dict(given_links)
    changed = True

    while changed:
        all_cell_edges = edges_by_cell.values()
        two_sides_changes = [
            apply_two_sides_rule(edges, links) for edges in all_cell_edges
        ]
        changed = any(two_sides_changes)

        # The loop rule is slower, so only use it once rule 1 is stuck
        if not changed:
            changed = apply_no_early_loop_rule(edges_by_cell, links)

    check_single_loop(edges_by_cell, links)
    return links


# --- Part two: the loop board ---


@dataclass(frozen=True)
class LoopBoard:
    """A board whose traces must all join into one loop.

    Usage:
        >>> loop_board = LoopBoard.make_from_lines(["....", ".##.", "...."])
        >>> print(loop_board.solve().render())
        F--7
        |##|
        L--J
    """

    _height: int
    _width: int
    _edges_by_cell: dict[Cell, tuple[Edge, ...]]  # trace cells only
    _given_links: dict[Edge, bool]

    @classmethod
    def make_from_lines(cls, lines: list[str]) -> "LoopBoard":
        """Build from board lines, reading the links the given traces fix."""
        board = Board.make_from_lines(lines)
        trace_cells = frozenset(
            cell
            for cell, options in board._options_by_cell.items()
            if options != OFF_BOARD_OPTIONS
        )

        edges_by_cell = {
            cell: edges_to_trace_neighbors(cell, trace_cells)
            for cell in sorted(trace_cells)
        }
        given_links = read_given_links(board, trace_cells)
        return cls(board._height, board._width, edges_by_cell, given_links)

    def linked_sides(
        self,
        cell: Cell,
        links: dict[Edge, bool],
    ) -> frozenset[str]:
        """Return the sides of `cell` whose links are on."""
        return frozenset(
            side
            for side in SIDE_STEPS
            if links.get(edge_between(cell, neighbor_cell(cell, side))) is True
        )

    def solve(self) -> Board:
        """Return a fully solved board whose links make one loop."""
        links = solve_links(self._edges_by_cell, self._given_links)
        options_by_cell: dict[Cell, frozenset[str]] = {}

        for row in range(self._height):
            for column in range(self._width):
                cell = (row, column)
                if cell not in self._edges_by_cell:
                    options_by_cell[cell] = OFF_BOARD_OPTIONS
                    continue
                shape = shape_from_sides(self.linked_sides(cell, links))
                options_by_cell[cell] = frozenset({shape})

        return Board(self._height, self._width, options_by_cell)


def part_two() -> None:
    loop_board = LoopBoard.make_from_lines(read_lines(input_file_path))
    print(loop_board.solve().print_time())


if __name__ == "__main__":
    # part_one()
    part_two()
