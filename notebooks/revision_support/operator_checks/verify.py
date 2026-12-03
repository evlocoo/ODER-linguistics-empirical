"""Compare a reproduced aggregate JSON with the bundled reference."""
import json
import math
from pathlib import Path
import sys


def compare(actual, expected, field="results"):
    if isinstance(expected, dict):
        if not isinstance(actual, dict) or actual.keys() != expected.keys():
            raise ValueError(f"Different output fields in {field}")
        for key in expected:
            compare(actual[key], expected[key], f"{field}.{key}")
    elif isinstance(expected, list):
        if not isinstance(actual, list) or len(actual) != len(expected):
            raise ValueError(f"Different output lengths in {field}")
        for i, (a, b) in enumerate(zip(actual, expected)):
            compare(a, b, f"{field}[{i}]")
    elif not math.isclose(actual, expected, rel_tol=1e-9, abs_tol=1e-10):
        raise ValueError(f"{field} differs: {actual} vs {expected}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python verify.py reproduced.json")
    compare(json.loads(Path(sys.argv[1]).read_text()),
            json.loads(Path(__file__).with_name("results.json").read_text()))
    print("Aggregate results agree within numerical tolerance.")
