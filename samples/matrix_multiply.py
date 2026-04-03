"""
Matrix multiplication using multiprocessing.

Demonstrates CPU-bound parallelism by chunking rows of matrix B
and using multiprocessing.Pool to compute partial dot products
in parallel workers.

Usage:
    python samples/matrix_multiply.py
"""

import multiprocessing
import time

import numpy as np


def _multiply_row(args: tuple[int, np.ndarray, np.ndarray]) -> tuple[int, np.ndarray]:
    """
    Compute a single row of the result matrix.

    Args:
            args: Tuple of (row_index, matrix_a_row, matrix_b_transposed)

    Returns:
            Tuple of (row_index, result_row) for assembly later.
    """
    row_idx, a_row, b_t = args
    # Compute dot product of a_row with each column of B (via B transposed)
    result_row = np.array([np.dot(a_row, b_row) for b_row in b_t])
    return (row_idx, result_row)


def main() -> None:
    """Generate random matrices and multiply them in parallel."""
    # Configuration
    matrix_size = 1000
    num_processes = multiprocessing.cpu_count()

    # Generate random matrices
    print(f"Matrix size: {matrix_size}x{matrix_size}")
    print(f"Processes: {num_processes}")
    matrix_a = np.random.rand(matrix_size, matrix_size).astype(np.float32)
    matrix_b = np.random.rand(matrix_size, matrix_size).astype(np.float32)
    matrix_b_t = matrix_b.T

    # Serial multiplication for timing comparison
    print("\n--- Serial Multiplication ---")
    start = time.time()
    result_serial = matrix_a @ matrix_b
    serial_time = time.time() - start
    print(f"Time taken: {serial_time:.4f}s")

    # Parallel multiplication using multiprocessing.Pool
    print("\n--- Parallel Multiplication (Pool) ---")
    start = time.time()

    # Prepare work: one task per row of A
    work = [(row_idx, matrix_a[row_idx], matrix_b_t) for row_idx in range(matrix_size)]

    # Use Pool to parallelize row computation
    with multiprocessing.Pool(processes=num_processes) as pool:
        row_results = pool.map(_multiply_row, work)

    # Assemble result matrix from (row_idx, row_data) pairs
    row_results.sort(key=lambda x: x[0])  # Ensure correct order
    result_parallel = np.array([row for _, row in row_results], dtype=np.float32)

    parallel_time = time.time() - start
    print(f"Time taken: {parallel_time:.4f}s")
    speedup = serial_time / parallel_time if parallel_time > 0 else float("inf")
    print(f"Speedup: {speedup:.2f}x")

    # Verification: compare results
    print("\n--- Verification ---")
    max_diff = np.max(np.abs(result_serial - result_parallel))
    # Tolerance set to 1e-3 for float32 matrices at large scale (1000x1000).
    # Different computation orders in serial vs. parallel lead to cumulative
    # rounding errors exceeding 1e-5. This is expected behavior for float32.
    tolerance = 1e-3
    matches = max_diff < tolerance
    status = "PASS" if matches else "FAIL"
    print(f"Verification: {status}")
    print(f"Max difference: {max_diff:.2e} (tolerance: {tolerance:.2e})")


if __name__ == "__main__":
    main()
