import functools


@functools.lru_cache(maxsize=None)
def fib_recursive(n: int) -> int:
    """Return the nth Fibonacci number using memoized recursion."""
    if n <= 1:
        return n
    return fib_recursive(n - 1) + fib_recursive(n - 2)


def fib_iterative(n: int) -> list[int]:
    """Return the first n Fibonacci numbers using iteration."""
    if n <= 0:
        return []
    sequence: list[int] = [0, 1]
    for _ in range(2, n):
        sequence.append(sequence[-1] + sequence[-2])
    return sequence[:n]


def main() -> None:
    count = 20
    print(f"First {count} Fibonacci numbers (iterative):")
    print(fib_iterative(count))

    print(f"\nFib(30) via memoized recursion: {fib_recursive(30)}")
    print(f"Fib(40) via memoized recursion: {fib_recursive(40)}")


if __name__ == "__main__":
    main()
