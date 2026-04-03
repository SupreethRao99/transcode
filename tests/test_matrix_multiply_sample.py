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
