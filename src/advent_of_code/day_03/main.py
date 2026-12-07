from dataclasses import dataclass

from advent_of_code.utils import get_file_contents

# input_file_path = "input/day_03/test.txt"
input_file_path = "input/day_03/input.txt"


@dataclass(frozen=True)
class Point:
    x: int
    y: int


def __repr__(self):
    return f"Point({self.x}, {self.y}):"


@dataclass(frozen=True)
class Grid:
    w: int  # Upper-left corner x coord
    h: int  # Upper-left corner y coord
    contents: tuple[tuple[str, ...], ...]

    @classmethod
    def make_from_file_contents(cls: type["Grid"], file_contents: str):
        grid = file_contents.split()
        w: int = len(grid[0])
        h: int = len(grid)
        contents: tuple[tuple[str, ...], ...] = tuple(tuple(row) for row in grid)
        return Grid(w=w, h=h, contents=contents)

    def contains(self, pt: Point):
        return pt.x > -1 and pt.x < self.w and pt.y > -1 and pt.y < self.w

    def at(self, pt: Point):
        if not self.contains(pt):
            raise ValueError(f"{pt} not in {self.w}x{self.h} grid")
        return self.contents[pt.x][pt.y]

    def __repr__(self):
        out_str = f"Grid({self.w}, {self.h}):"
        out_grid = "\n".join(["".join([item for item in row]) for row in self.contents])
        divider = "=" * max(len(out_str), self.w)
        return out_str + f"\n{divider}\n" + out_grid + f"\n{divider}"


@dataclass(frozen=True)
class Rect:
    x: int  # Upper-left corner x coord
    y: int  # Upper-left corner y coord
    s: int  # Len of side

    def check_in_grid(self, grid: Grid):
        x, y, s = self.x, self.y, self.s
        return x > -1 and y > -1 and x + s - 1 < grid.w and y + s - 1 < grid.h

    def all_corners_have_tree(self, grid: Grid):
        x, y, s = self.x, self.y, self.s
        ul = Point(x, y)
        ur = Point(x + s, y)
        ll = Point(x, y + s)
        lr = Point(x + s, y + s)
        return (
            grid.at(ul) == "#"
            and grid.at(ur) == "#"
            and grid.at(ll) == "#"
            and grid.at(lr) == "#"
        )


def part_one():
    file_contents = get_file_contents(input_file_path).strip()
    grid: Grid = Grid.make_from_file_contents(file_contents)
    square_count = 0

    for x in range(grid.w):
        for y in range(grid.h):
            cur_ul = Point(x, y)
            cur_s = 1
            while grid.contains(Point(cur_ul.x + cur_s, cur_ul.y + cur_s)):
                cur_rect = Rect(cur_ul.x, cur_ul.y, cur_s)
                # print(cur_rect)
                if cur_rect.all_corners_have_tree(grid):
                    square_count += 1
                cur_s += 1

    print(square_count)


@dataclass()
class RotRect:
    """Rectangle capable of rotation."""

    x: int  # Upper-left corner x coord before rotation
    y: int  # Upper-left corner y coord before rotation
    s: int  # Len of side before rotation
    r: int  # Rotation
    ul: Point  # Upper-left after rotation
    ur: Point  # Upper-right after rotation
    ll: Point  # Lower-left after rotation
    lr: Point  # Lower-right after rotation

    def check_in_grid(self, grid: Grid):
        return (
            grid.contains(self.ul)
            and grid.contains(self.ur)
            and grid.contains(self.ll)
            and grid.contains(self.lr)
        )

    def all_corners_have_tree(self, grid: Grid):
        return (
            grid.at(self.ul) == "#"
            and grid.at(self.ur) == "#"
            and grid.at(self.ll) == "#"
            and grid.at(self.lr) == "#"
        )

    def __repr__(self):
        ul, ur, lr, ll = self.ul, self.ur, self.lr, self.ll
        return f"ul={ul}\nur={ur}\nlr={lr}\nll={ll}"

    @classmethod
    def create_with_rotation(cls, x: int, y: int, s: int, r: int):
        """
        Fix Upper Left to be corner-- raise exception rotated beyond
        90 degrees.
        """
        if r < 0 or r >= s:
            return ValueError("Too much or little rotation.")
        right = (r, 0)
        down = (0, r)
        left = (-r, 0)
        up = (0, -r)

        ul = Point(x + right[0], y + right[1])
        ur = Point(x + s + down[0], y + down[1])
        lr = Point(x + s + left[0], y + s + left[1])
        ll = Point(x + up[0], y + s + up[1])

        return RotRect(
            x=x,
            y=y,
            s=s,
            r=r,
            ul=ul,
            ur=ur,
            lr=lr,
            ll=ll,
        )


def part_two():
    file_contents = get_file_contents(input_file_path).strip()
    grid: Grid = Grid.make_from_file_contents(file_contents)
    square_count = 0

    print(grid)

    for x in range(grid.w):
        for y in range(grid.h):
            cur_ul = Point(x, y)
            cur_s = grid.w
            while cur_s > 0:
                for cur_rot in range(cur_s):
                    cur_rect = RotRect.create_with_rotation(
                        cur_ul.x, cur_ul.y, cur_s, cur_rot
                    )
                    # print(cur_rect)
                    if cur_rect.check_in_grid(grid) and cur_rect.all_corners_have_tree(
                        grid
                    ):
                        square_count += 1
                cur_s -= 1

    print(square_count)


if __name__ == "__main__":
    # part_one()
    part_two()
