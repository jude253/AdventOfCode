"""Day 8: growing a seed word to find a hidden code word.

The input gives a seed word, a 1-based start position, and a length.
The seed grows one step at a time: on step N, copy N letters from
position N onward, flip their order, and add them to the end. Keep
growing until the word reaches past the wanted slice, then cut it out.

    seed "pqrs"
    step 1:  [p]rs            + p      -->  pqrsp
    step 2:  p[qr]sp          + rq     -->  pqrsprq
    step 3:  pq[rsp]rq        + psr    -->  pqrsprqpsr
             ^ position N, N letters   ^ added flipped

    input.txt --> PasswordSpec.make_from_text --> grow_until --> slice

Part two: the start moves out by 10**14, far too far to build the word.
Every letter added on step k is a copy of an earlier letter, so trace
each wanted position back until it lands inside the seed.

On step k the word grows from L(k-1) to L(k) = len(seed) + k(k+1)/2
letters. The j-th new letter (j = 1..k) copies position 2k - j.

    seed "pqrs", lengths after each step: 5, 7, 10, 14, 19
    position 12: added on step 4 (11..14), j = 2  -->  from 2*4 - 2 = 6
    position  6: added on step 2 ( 6..7 ), j = 1  -->  from 2*2 - 1 = 3
    position  3: inside the seed                  -->  'r'

Each jump shrinks a position p to about 2 * sqrt(2p), so even 10**14
takes only a handful of jumps.

    PasswordSpec --> shifted_by --> find_password_by_tracing
                                        |
                                        +--> letter_at (per position)

Usage:
    >>> spec = PasswordSpec.make_from_values(seed="pqrs", start=5, length=4)
    >>> spec.find_password()
    'prqp'
    >>> spec.find_password_by_tracing()
    'prqp'
"""

import math
import re
from dataclasses import dataclass

from advent_of_code.utils import get_file_contents

# input_file_path = "input/day_08/test.txt"
input_file_path = "input/day_08/input.txt"

PART_TWO_START_SHIFT = 100_000_000_000_000

SEED_PATTERN = re.compile(r"Seed: ([a-z]+)")
START_PATTERN = re.compile(r"Password start: (\d+)")
LENGTH_PATTERN = re.compile(r"Password length: (\d+)")


# --- Growing the word ---


def flipped_letters(word: str, step: int) -> str:
    """Return `step` letters read from 1-based position `step` onward,
    reversed.

    Usage:
        >>> flipped_letters("pqrsp", step=2)
        'rq'
    """
    start_index = step - 1
    letters = word[start_index : start_index + step]

    if len(letters) < step:
        raise ValueError(f"Word {word!r} is too short for step {step}")

    return letters[::-1]


def grow_until(seed: str, min_length: int) -> str:
    """Grow `seed` step by step until it has at least `min_length` letters.

    Usage:
        >>> grow_until("pqrs", min_length=10)
        'pqrsprqpsr'
    """
    word = seed
    step = 1

    while len(word) < min_length:
        word += flipped_letters(word, step)
        step += 1

    return word


# --- Tracing a letter back to the seed (no word is built) ---


def length_after_step(seed_length: int, step: int) -> int:
    """Return the word length once `step` steps are done (step 0: seed).

    Usage:
        >>> [length_after_step(4, step) for step in range(4)]
        [4, 5, 7, 10]
    """
    return seed_length + step * (step + 1) // 2


def step_that_added(seed_length: int, position: int) -> int:
    """Return the step that added 1-based `position` past the seed.

    Usage:
        >>> step_that_added(4, 12)
        4
    """
    added_count = position - seed_length

    # Largest step with step * (step + 1) / 2 <= added_count, then nudge up
    step = (math.isqrt(8 * added_count + 1) - 1) // 2
    while length_after_step(seed_length, step) < position:
        step += 1

    return step


def source_position(seed_length: int, position: int) -> int:
    """Return the earlier 1-based position that `position` was copied from.

    Usage:
        >>> source_position(4, 12), source_position(4, 6)
        (6, 3)
    """
    step = step_that_added(seed_length, position)
    length_before = length_after_step(seed_length, step - 1)
    place_in_block = position - length_before  # 1 to step

    source = 2 * step - place_in_block
    if 2 * step - 1 > length_before:
        raise ValueError(f"Word is too short to grow on step {step}")

    return source


def letter_at(seed: str, position: int) -> str:
    """Return the letter at 1-based `position` of the fully grown word.

    Usage:
        >>> grown = grow_until("pqrs", min_length=200)
        >>> all(
        ...     letter_at("pqrs", position) == grown[position - 1]
        ...     for position in range(1, 201)
        ... )
        True
    """
    while position > len(seed):
        position = source_position(len(seed), position)
    return seed[position - 1]


# --- Reading the input ---


def find_field(pattern: re.Pattern[str], text: str) -> str:
    """Return the first group `pattern` finds in `text`, or raise."""
    match = pattern.search(text)
    if match is None:
        raise ValueError(f"Input is missing a line for {pattern.pattern!r}")
    return match.group(1)


@dataclass(frozen=True)
class PasswordSpec:
    """The seed word plus where the answer slice sits in the grown word.

    Usage:
        >>> spec = PasswordSpec.make_from_values(seed="pqrs", start=2, length=3)
        >>> spec.find_password()
        'qrs'
    """

    _seed: str
    _start: int  # 1-based position of the first wanted letter
    _length: int

    @classmethod
    def make_from_values(
        cls,
        seed: str,
        start: int,
        length: int,
    ) -> "PasswordSpec":
        """Build a spec, checking the seed and numbers make sense."""
        if not seed.isalpha():
            raise ValueError(f"Seed must be letters only, got {seed!r}")
        if start < 1:
            raise ValueError(f"Start must be 1 or more, got {start}")
        if length < 1:
            raise ValueError(f"Length must be 1 or more, got {length}")

        return cls(seed, start, length)

    @classmethod
    def make_from_text(cls, text: str) -> "PasswordSpec":
        """Parse the seed, start and length lines of the input."""
        seed = find_field(SEED_PATTERN, text)
        start = int(find_field(START_PATTERN, text))
        length = int(find_field(LENGTH_PATTERN, text))
        return cls.make_from_values(seed, start, length)

    def last_position(self) -> int:
        """Return the 1-based position of the last wanted letter."""
        return self._start + self._length - 1

    def find_password(self) -> str:
        """Grow the seed far enough, then return the wanted slice."""
        word = grow_until(self._seed, self.last_position())
        start_index = self._start - 1
        return word[start_index : start_index + self._length]

    def shifted_by(self, start_shift: int) -> "PasswordSpec":
        """Return a copy of this spec with the start moved by `start_shift`.

        Usage:
            >>> spec = PasswordSpec.make_from_values("pqrs", start=5, length=4)
            >>> spec.shifted_by(10)._start
            15
        """
        return PasswordSpec.make_from_values(
            self._seed,
            self._start + start_shift,
            self._length,
        )

    def find_password_by_tracing(self) -> str:
        """Return the wanted slice by tracing each letter to the seed."""
        positions = range(self._start, self.last_position() + 1)
        letters = [letter_at(self._seed, position) for position in positions]
        return "".join(letters)


def part_one() -> None:
    spec = PasswordSpec.make_from_text(get_file_contents(input_file_path))
    print(spec.find_password())


def part_two() -> None:
    spec = PasswordSpec.make_from_text(get_file_contents(input_file_path))
    shifted_spec = spec.shifted_by(PART_TWO_START_SHIFT)
    print(shifted_spec.find_password_by_tracing())


if __name__ == "__main__":
    # part_one()
    part_two()
