from collections import Counter

from advent_of_code.utils import get_file_contents

# input_file_path = "input/day_01/test.txt"
input_file_path = "input/day_01/input.txt"


def part_one():
    file_contents = get_file_contents(input_file_path)
    ids = file_contents.split()
    id_counts: dict[str, int] = Counter(ids)
    id_counts: list[tuple[str, int]] = [(k, v) for k, v in id_counts.items()]
    id_counts.sort(key=lambda item: item[1], reverse=True)
    id_counts: list[int] = [int(item[0]) for item in id_counts[:3]]
    print(id_counts)
    ans = 1
    for item in id_counts:
        ans *= item
    print(ans)


def part_two():
    file_contents = get_file_contents(input_file_path)
    ids = file_contents.split()
    id_counts: dict[str, int] = Counter(ids)
    id_counts: list[tuple[str, int]] = [(k, v) for k, v in id_counts.items()]
    id_counts.sort(key=lambda item: item[1], reverse=False)
    id_counts: list[int] = [int(item[0]) for item in id_counts[:3]]
    print(id_counts)
    ans = 1
    for item in id_counts:
        ans *= item
    print(ans)


if __name__ == "__main__":
    # part_one()
    part_two()
