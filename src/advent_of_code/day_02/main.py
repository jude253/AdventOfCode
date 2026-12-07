from collections import Counter

from advent_of_code.utils import get_file_contents

# input_file_path = "input/day_02/test.txt"
input_file_path = "input/day_02/input.txt"

COLOR_TRAVEL_ORDER = "roygbv"
COLOR_TRAVEL_LEN = len(COLOR_TRAVEL_ORDER)
COLOR_TRAVEL_IDX_LOOKUP: dict[str, int] = dict(
    [(letter, idx) for idx, letter in enumerate(COLOR_TRAVEL_ORDER)]
)


def part_one():
    program = get_file_contents(input_file_path).strip()

    cur_color_pos = 0
    program_pos = 0
    total_len_travelled = 0
    while program_pos < len(program):
        len_travelled = 0

        while program[program_pos] != COLOR_TRAVEL_ORDER[cur_color_pos]:
            len_travelled += 1
            cur_color_pos = (cur_color_pos + 1) % COLOR_TRAVEL_LEN

        if len_travelled == 0:  # This case would be a full cycle of the list
            len_travelled = COLOR_TRAVEL_LEN

        total_len_travelled += len_travelled

        program_pos += 1
    print(total_len_travelled)


def decrement_cur_letter_counts(
    cur_letter: str, cur_letter_counts: dict["str", int]
) -> dict["str", int]:
    cur_letter_counts[cur_letter] -= 1
    if cur_letter_counts[cur_letter] == 0:
        del cur_letter_counts[cur_letter]
    return cur_letter_counts


def get_furthest_dist_letter(
    cur_trav_pos: int, cur_letter_counts: dict["str", int]
) -> tuple[str, int]:
    next_letter = ""
    max_dist = 0
    for pot_letter, _count in cur_letter_counts.items():
        pot_letter_idx = COLOR_TRAVEL_IDX_LOOKUP[pot_letter]
        pot_dist = (pot_letter_idx - cur_trav_pos) % COLOR_TRAVEL_LEN
        pot_dist = COLOR_TRAVEL_LEN if pot_dist == 0 else pot_dist
        if pot_dist > max_dist:
            next_letter = pot_letter
            max_dist = pot_dist

    return next_letter, max_dist


def part_two():
    """Greedy approach"""
    program = get_file_contents(input_file_path).strip()
    cur_letter_counts: dict[str, int] = dict(Counter(program))

    cur_trav_pos = 0
    total_dist_traveled = 0

    while cur_letter_counts:
        furthest_dist_letter, dist = get_furthest_dist_letter(
            cur_trav_pos, cur_letter_counts
        )
        cur_letter_counts = decrement_cur_letter_counts(
            furthest_dist_letter, cur_letter_counts
        )
        cur_trav_pos = COLOR_TRAVEL_IDX_LOOKUP[furthest_dist_letter]
        total_dist_traveled += dist

    print(total_dist_traveled)


if __name__ == "__main__":
    # part_one()
    part_two()
