
from itertools import combinations

def find_divisible_pair(values: tuple[int, ...]):
    for a, b in combinations(values, 2):
        if a % b == 0:
            return (a, b)

        if b % a == 0:
            return (b, a)

    return None

def check_all_subsets(n: int) -> bool:
    universe = range(1, 2 * n + 1)

    for chosen in combinations(universe, n + 1):
        pair = find_divisible_pair(chosen)

        if pair is None:
            return False

    return True

for n in range(1, 7):
    print(n, check_all_subsets(n))
