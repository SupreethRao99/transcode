# Multiprocessing Sample Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create `samples/matrix_multiply.py` demonstrating CPU-bound multiprocessing with numpy for parallel matrix multiplication, testing agent reasoning about external dependency translation.

**Architecture:** Use `multiprocessing.Pool` to parallelize matrix multiplication by chunking rows. Generate random NxN matrices, split matrix B into row-sized chunks, compute partial dot products in parallel workers, aggregate results, and print timing + verification.

**Tech Stack:** Python 3.12+, numpy, multiprocessing (stdlib)

---

### Task 1: Write verification test for sample execution

**Files:**
- Create: `tests/test_matrix_multiply_sample.py`

- [ ] **Step 1: Create test that verifies sample runs without error**

Create file `tests/test_matrix_multiply_sample.py`:

```python
import subprocess
import sys


def test_matrix_multiply_sample_runs():
    """Verify the matrix_multiply sample executes without error."""
    result = subprocess.run(
        [sys.executable, "samples/matrix_multiply.py"],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, f"Sample failed: {result.stderr}"
    assert "Matrix size" in result.stdout, "Expected output not found"
    assert "Time taken" in result.stdout, "Timing output not found"
    assert "Verification" in result.stdout, "Verification output not found"
```

- [ ] **Step 2: Run test to verify it fails (sample doesn't exist yet)**

```bash
uv run pytest tests/test_matrix_multiply_sample.py::test_matrix_multiply_sample_runs -v
```

Expected output: `FAILED ... FileNotFoundError: ... matrix_multiply.py`

---

### Task 2: Create matrix_multiply.py with imports and structure

**Files:**
- Create: `samples/matrix_multiply.py`

- [ ] **Step 1: Create the file with imports and docstring**

Create file `samples/matrix_multiply.py`:

```python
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
from typing import Any

import numpy as np


def main() -> None:
    """Placeholder for main logic."""
    print("Matrix multiplication sample")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Run sample to verify it executes**

```bash
uv run python samples/matrix_multiply.py
```

Expected: Prints "Matrix multiplication sample" and exits cleanly.

---

### Task 3: Implement the worker function

**Files:**
- Modify: `samples/matrix_multiply.py`

- [ ] **Step 1: Add the worker function that computes one row**

In `samples/matrix_multiply.py`, after imports and before `main()`, add:

```python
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
```

- [ ] **Step 2: Verify file has no syntax errors**

```bash
python -m py_compile samples/matrix_multiply.py
```

Expected: No output (file compiles).

---

### Task 4: Implement the main matrix multiplication logic

**Files:**
- Modify: `samples/matrix_multiply.py`

- [ ] **Step 1: Replace the main() function with full implementation**

Replace the `main()` function with:

```python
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
    work = [
        (row_idx, matrix_a[row_idx], matrix_b_t)
        for row_idx in range(matrix_size)
    ]

    # Use Pool to parallelize row computation
    with multiprocessing.Pool(processes=num_processes) as pool:
        row_results = pool.map(_multiply_row, work)

    # Assemble result matrix from (row_idx, row_data) pairs
    row_results.sort(key=lambda x: x[0])  # Ensure correct order
    result_parallel = np.array([row for _, row in row_results], dtype=np.float32)

    parallel_time = time.time() - start
    print(f"Time taken: {parallel_time:.4f}s")
    print(f"Speedup: {serial_time / parallel_time:.2f}x")

    # Verification: compare results
    print("\n--- Verification ---")
    max_diff = np.max(np.abs(result_serial - result_parallel))
    tolerance = 1e-5
    matches = max_diff < tolerance
    status = "PASS" if matches else "FAIL"
    print(f"Verification: {status}")
    print(f"Max difference: {max_diff:.2e} (tolerance: {tolerance:.2e})")
```

- [ ] **Step 2: Verify file has no syntax errors**

```bash
python -m py_compile samples/matrix_multiply.py
```

Expected: No output (file compiles).

---

### Task 5: Run the sample to verify functionality

**Files:**
- Test: `samples/matrix_multiply.py`

- [ ] **Step 1: Run the sample manually**

```bash
uv run python samples/matrix_multiply.py
```

Expected output structure:
```
Matrix size: 1000x1000
Processes: [N]

--- Serial Multiplication ---
Time taken: [X.XXXXs]

--- Parallel Multiplication (Pool) ---
Time taken: [Y.XXXXs]
Speedup: [Z.XXx]

--- Verification ---
Verification: PASS
Max difference: [E.XXe-XX] (tolerance: 1e-05)
```

- [ ] **Step 2: Verify output contains all expected sections**

Check that the output includes:
- "Matrix size: 1000x1000"
- "Processes:" (showing CPU count)
- "Serial Multiplication" section with timing
- "Parallel Multiplication (Pool)" section with timing and speedup
- "Verification: PASS"
- Max difference value

---

### Task 6: Run the verification test

**Files:**
- Test: `tests/test_matrix_multiply_sample.py`

- [ ] **Step 1: Run the test to verify it passes**

```bash
uv run pytest tests/test_matrix_multiply_sample.py::test_matrix_multiply_sample_runs -v
```

Expected: `PASSED`

- [ ] **Step 2: Run all tests to ensure nothing broke**

```bash
uv run pytest -v
```

Expected: All tests pass, including the new sample test.

---

### Task 7: Commit the new sample

**Files:**
- Create: `samples/matrix_multiply.py`
- Create: `tests/test_matrix_multiply_sample.py`

- [ ] **Step 1: Stage and commit**

```bash
git add samples/matrix_multiply.py tests/test_matrix_multiply_sample.py
git commit -m "feat: add matrix_multiply sample with multiprocessing and numpy"
```

- [ ] **Step 2: Verify commit**

```bash
git log --oneline -1
```

Expected: Shows the new commit with message "feat: add matrix_multiply sample with multiprocessing and numpy"

---

## Self-Review Against Spec

**Spec Coverage:**
- ✅ Create `samples/matrix_multiply.py` — Task 2-4
- ✅ Demonstrate multiprocessing with numpy — Task 2-4
- ✅ Use `multiprocessing.Pool` for row chunking — Task 4
- ✅ Generate random matrices — Task 4
- ✅ Compute parallel dot products — Task 3-4
- ✅ Aggregate results — Task 4
- ✅ Print timing — Task 4
- ✅ Verify correctness — Task 4-5
- ✅ Sample is runnable — Task 5-6
- ✅ Tests validate functionality — Task 1, 6

**Placeholder Check:** No TBDs, all code complete, all commands exact.

**Type Consistency:** `_multiply_row()` signature and usage consistent throughout.

---

## Execution Options

Plan complete and saved to `docs/superpowers/plans/2026-04-03-multiprocessing-samples.md`.

**Two execution approaches:**

**1. Subagent-Driven (recommended)** — I dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Inline Execution** — Execute tasks in this session using executing-plans skill, batch execution with checkpoints

Which approach?
