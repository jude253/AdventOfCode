"""Day 5: values reachable on a button-driven screen.

List every value the microwave screen can reach from 0 using up to
three presses, then add those values together.

    input.txt --> read_buttons --> [Button, Button, ...]
                                          |
                                          v
    {0} --press all--> {..} --press all--> {..} --press all--> {..}
     |                  |                   |                   |
     +------------------+---------+---------+-------------------+
                                  v
                          reachable values --> sum

Part two: presses are unlimited, but the screen holds four digits or
fewer. A press that would go past 9999 does nothing. Search until no
new values appear (there are only 10,000 possible values).

    to explore: [0] --pop value--> press each button (capped)
                  ^                        |
                  +---- new values --------+

Button labels:
    [A]     append A          [*A]    multiply by A
    [/A]    divide by A       [A->B]  replace A with B
    [oct]   octal digits      [bksp]  drop last digit

Usage:
    >>> buttons = [Button.make_from_label("4"), Button.make_from_label("*3")]
    >>> sorted(find_reachable_values(buttons, max_presses=2))
    [0, 4, 12, 44]
"""

import re
from dataclasses import dataclass

from advent_of_code.utils import get_file_contents

# input_file_path = "input/day_05/test.txt"
input_file_path = "input/day_05/input.txt"

MAX_PRESSES = 3
MAX_DISPLAY_VALUE = 9999
BUTTON_LABEL_PATTERN = re.compile(r"\[([^\]]+)\]")


# --- Button effects on the screen number ---


def append_digits(value: int, digits: str) -> int:
    """Put `digits` on the end of `value`; a 0 screen is replaced.

    Usage:
        >>> append_digits(5, "2"), append_digits(0, "7")
        (52, 7)
    """
    if value == 0:
        return int(digits)
    return int(str(value) + digits)


def replace_digits(value: int, old: str, new: str) -> int:
    """Replace every `old` in the digits of `value` with `new`.

    Usage:
        >>> replace_digits(353, "3", "6"), replace_digits(0, "0", "4")
        (656, 4)
    """
    return int(str(value).replace(old, new))


def to_octal_digits(value: int) -> int:
    """Read the octal digits of `value` as a normal number.

    Usage:
        >>> to_octal_digits(64)
        100
    """
    return int(format(value, "o"))


def backspace(value: int) -> int:
    """Drop the last digit of `value`; one digit left becomes 0.

    Usage:
        >>> backspace(47), backspace(5)
        (4, 0)
    """
    return int(str(value)[:-1] or "0")


# --- Buttons ---


@dataclass(frozen=True)
class Button:
    """One microwave button, parsed from a label like `*3` or `2->7`.

    Usage:
        >>> Button.make_from_label("2->7").press(212)
        717
    """

    _kind: str
    _operands: tuple[str, ...]

    @classmethod
    def make_from_label(cls, label: str) -> "Button":
        """Build a button from its label, without the brackets."""
        if label in ("oct", "bksp"):
            return cls(_kind=label, _operands=())
        if label.startswith("*"):
            return cls(_kind="multiply", _operands=(label[1:],))
        if label.startswith("/"):
            return cls(_kind="divide", _operands=(label[1:],))
        if "->" in label:
            old, new = label.split("->")
            return cls(_kind="replace", _operands=(old, new))
        if label.isdigit():
            return cls(_kind="append", _operands=(label,))

        raise ValueError(f"Unknown button label: {label}")

    def press(self, value: int) -> int:
        """Return the new displayed value after pressing this button."""
        match self._kind:
            case "append":
                return append_digits(value, self._operands[0])
            case "multiply":
                return value * int(self._operands[0])
            case "divide":
                return value // int(self._operands[0])
            case "replace":
                return replace_digits(value, *self._operands)
            case "oct":
                return to_octal_digits(value)
            case "bksp":
                return backspace(value)

        raise ValueError(f"Unknown button kind: {self._kind}")


# --- Solving ---


def read_buttons(file_path: str) -> list[Button]:
    """Read every `[label]` in `file_path` as a button."""
    file_contents = get_file_contents(file_path)
    labels = BUTTON_LABEL_PATTERN.findall(file_contents)
    return [Button.make_from_label(label) for label in labels]


def press_every_button(values: set[int], buttons: list[Button]) -> set[int]:
    """Return every value one press away from any value in `values`."""
    return {button.press(value) for value in values for button in buttons}


def find_reachable_values(buttons: list[Button], max_presses: int) -> set[int]:
    """Return every value shown after 0 to `max_presses` presses."""
    reachable_values = {0}
    current_values = {0}

    for _press_number in range(max_presses):
        current_values = press_every_button(current_values, buttons)
        reachable_values |= current_values

    return reachable_values


def part_one() -> None:
    buttons = read_buttons(input_file_path)
    reachable_values = find_reachable_values(buttons, MAX_PRESSES)
    print(sum(reachable_values))


def press_with_screen_limit(button: Button, value: int) -> int:
    """Press `button`, but keep `value` if the result would not fit.

    Usage:
        >>> press_with_screen_limit(Button.make_from_label("*3"), 3000)
        9000
        >>> press_with_screen_limit(Button.make_from_label("*3"), 9000)
        9000
    """
    new_value = button.press(value)
    if new_value > MAX_DISPLAY_VALUE:
        return value
    return new_value


def find_all_reachable_values(buttons: list[Button]) -> set[int]:
    """Return every value reachable from 0 with no limit on presses."""
    reachable_values = {0}
    values_to_explore = [0]

    while values_to_explore:
        value = values_to_explore.pop()

        for button in buttons:
            next_value = press_with_screen_limit(button, value)
            if next_value not in reachable_values:
                reachable_values.add(next_value)
                values_to_explore.append(next_value)

    return reachable_values


def part_two() -> None:
    buttons = read_buttons(input_file_path)
    reachable_values = find_all_reachable_values(buttons)
    print(sum(reachable_values))


if __name__ == "__main__":
    # part_one()
    part_two()
