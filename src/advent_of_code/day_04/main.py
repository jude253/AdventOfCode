"""Day 4: shortest repeating barcode instructions.

Find the fewest printer instructions that can reprint each barcode.
The printer repeats its instructions, so position `i` of the barcode
is printed by instruction `i % p`, where `p` is the instruction count.
A `?` can be any color.

    barcode:  v ? r ? ? v g ?
    slot p=4: 0 1 2 3 0 1 2 3   -> slot 2 has r and g: clash, fails
    slot p=5: 0 1 2 3 4 0 1 2   -> no slot clashes: works

    Part one: each line is its own barcode.
    input.txt --> Barcode.make_from_line --> min_instruction_count --> sum

    Part two: all lines joined form one long barcode.
    input.txt --> join lines --> Barcode --> min_instruction_count

Usage:
    >>> Barcode.make_from_line("v?r??vg?").min_instruction_count()
    5
"""

from dataclasses import dataclass
from typing import ClassVar

from advent_of_code.utils import get_file_contents

# input_file_path = "input/day_04/test.txt"
input_file_path = "input/day_04/input.txt"


@dataclass(frozen=True)
class Barcode:
    """One damaged barcode, made of colors `roygbv` and unknown `?`.

    Usage:
        >>> barcode = Barcode.make_from_line("?gb")
        >>> barcode.is_valid_period(2)
        True
        >>> barcode.min_instruction_count()
        2
    """

    _code: str

    # Class Variables
    __UNKNOWN: ClassVar[str] = "?"
    __COLORS: ClassVar[str] = "roygbv"

    @classmethod
    def make_from_line(cls, line: str) -> "Barcode":
        """Build a barcode from one input line, checking its characters."""
        code = line.strip()
        allowed_chars = set(cls.__COLORS + cls.__UNKNOWN)

        if not code:
            raise ValueError("Barcode line is empty")
        if not set(code) <= allowed_chars:
            raise ValueError(f"Barcode has bad characters: {code}")

        return cls(_code=code)

    def is_valid_period(self, period: int) -> bool:
        """Return True if `period` instructions can print this barcode.

        Each slot (position % period) may hold at most one known color.

        Usage:
            >>> Barcode.make_from_line("ybyb").is_valid_period(2)
            True
        """
        color_by_slot: dict[int, str] = {}

        for position, char in enumerate(self._code):
            if char == self.__UNKNOWN:
                continue

            slot = position % period
            slot_color = color_by_slot.setdefault(slot, char)
            if slot_color != char:
                return False

        return True

    def min_instruction_count(self) -> int:
        """Return the smallest period that can print this barcode.

        A period equal to the barcode length always works.

        Usage:
            >>> Barcode.make_from_line("??o???").min_instruction_count()
            1
        """
        for period in range(1, len(self._code) + 1):
            if self.is_valid_period(period):
                return period

        return len(self._code)


def read_barcodes(file_path: str) -> list[Barcode]:
    """Read one barcode per line from `file_path`."""
    file_contents = get_file_contents(file_path).strip()
    return [Barcode.make_from_line(line) for line in file_contents.split()]


def part_one() -> None:
    barcodes = read_barcodes(input_file_path)
    total_instructions = sum(barcode.min_instruction_count() for barcode in barcodes)
    print(total_instructions)


def read_joined_barcode(file_path: str) -> Barcode:
    """Read all lines from `file_path` and join them into one barcode.

    Usage:
        lines "gy?" and "?b"  -->  Barcode("gy??b")
    """
    file_contents = get_file_contents(file_path)
    joined_code = "".join(file_contents.split())
    return Barcode.make_from_line(joined_code)


def part_two() -> None:
    barcode = read_joined_barcode(input_file_path)
    print(barcode.min_instruction_count())


if __name__ == "__main__":
    # part_one()
    part_two()
