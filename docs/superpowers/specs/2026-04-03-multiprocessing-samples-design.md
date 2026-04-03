# Multiprocessing Sample Files Design

**Date:** 2026-04-03  
**Scope:** Add sample files demonstrating multiprocessing/concurrency with external dependencies

## Overview

Expand the `samples/` directory with a new example that tests the agent's reasoning about translating multiprocessing patterns and external library dependencies (numpy → ndarray/stdlib equivalents) across Python, Go, and Rust.

## Current State

Existing samples:
- `fibonacci.py` — Standard library with functools memoization
- `web_scraper.py` — Asyncio concurrency with stdlib urllib

**Gap:** No examples demonstrating CPU-bound parallelism with external dependencies.

## Design

### New Sample: `matrix_multiply.py`

**Purpose:** Demonstrate multiprocessing with numpy for parallel matrix multiplication by chunking rows.

**Implementation:**
1. Generate two random NxN matrices (e.g., 1000×1000)
2. Split matrix B into row chunks equal to CPU count
3. Use `multiprocessing.Pool` to compute partial dot products in parallel
4. Aggregate results into final matrix
5. Print timing and verify correctness

**Key patterns tested:**
- `multiprocessing.Pool.map()` for task distribution
- External dependency (`numpy`) for efficient matrix operations
- Worker function isolation and serialization
- Result aggregation across processes

**Dependencies:**
- Python: `numpy` (via uv.lock)
- Go: stdlib `math/rand`, potentially use goroutines as parallel equivalent
- Rust: `ndarray` crate for matrix operations, std::thread for parallelism

### Why This Works

- **Straightforward translation:** Multiprocessing → goroutines (Go) or threads/rayon (Rust)
- **External lib reasoning:** Agent must reason about numpy → ndarray mapping
- **Complexity sweet spot:** More complex than fibonacci, simpler than web scraper; focuses on parallelism
- **Verification friendly:** Easy to assert output correctness (matrix multiplication is deterministic)

### Success Criteria

- Sample file is runnable: `uv run python samples/matrix_multiply.py`
- Demonstrates clear multiprocessing pattern with Pool
- Includes numpy for external dependency test case
- Agent can translate to Go and Rust with correct parallel semantics
- Translated binaries produce numerically equivalent results

### Testing Strategy

No new unit tests needed. Validation happens through:
1. Sample runs correctly in Python
2. Agent translates to Go and Rust
3. Translated code compiles and runs with matching output
4. Manual smoke test: run translated binaries and verify matrix logic

## Files Created

- `samples/matrix_multiply.py` — New multiprocessing sample with numpy

## Files Modified

None (samples are standalone additions)

## Rollout

1. Create `matrix_multiply.py` with multiprocessing + numpy
2. Test Python sample locally
3. Commit to git
4. (Future) Manually test agent translation to Go/Rust via REPL

---

**Implementation blocked until user review.**
