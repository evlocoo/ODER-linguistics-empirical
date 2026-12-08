"""Stage verified study inputs and run each analysis in a separate Python process."""
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SUPPORT = HERE.parent
STEPS = {
    "transfer": ["transfer.py", "persistence.py", "surfaces.py", "oracle.py"],
    "items": ["check.py", "verify.py"],
    "adjust": ["decompose.py", "paired.py", "precision.py"],
    "speed": ["check.py", "verify.py"],
    "erp": ["run.py"],
    "words": ["words.py", "verify.py"],
    "measure": ["measurement.py"],
}


def assert_result(actual, expected, key):
    """Compare nested scientific outputs, allowing for numerical-library rounding."""
    if isinstance(expected, dict):
        if actual.keys() != expected.keys():
            raise ValueError(f"Result fields differ at {key}")
        for name in expected:
            assert_result(actual[name], expected[name], f"{key}.{name}")
    elif isinstance(expected, list):
        if len(actual) != len(expected):
            raise ValueError(f"Result dimensions differ at {key}")
        for i, (left, right) in enumerate(zip(actual, expected)):
            assert_result(left, right, f"{key}[{i}]")
    elif isinstance(expected, float):
        if not math.isclose(actual, expected, rel_tol=1e-7, abs_tol=1e-9):
            raise ValueError(f"{key}: computed {actual}, expected {expected}")
    elif actual != expected:
        raise ValueError(f"{key}: computed {actual}, expected {expected}")


def check_file(path, digest):
    with path.open("rb") as stream:
        observed = hashlib.file_digest(stream, "sha256").hexdigest()
    if observed != digest:
        raise ValueError(f"Source checksum differs for {path.name}")


def prepare(workspace, release):
    workspace = Path(workspace).resolve()
    release = Path(release).resolve()
    inputs = json.loads((HERE / "input_hashes.json").read_text())
    for name, digest in inputs["release"].items():
        check_file(release / name, digest)
    # Stage the fixed study code and word predictors. Human observations come
    # from the supplied verbatim corpus files or the publisher's supplement.
    ucl = workspace / "ucl"
    shutil.copytree(SUPPORT / "ucl", ucl, ignore=shutil.ignore_patterns("__pycache__"))
    cache = os.environ.get("UCL_DATA_DIR")
    if not cache and (release / "inputs/ucl/selfpacedreading.RT.txt").is_file():
        cache = release / "inputs/ucl"
    if cache:
        for name in inputs["ucl"]:
            shutil.copyfile(Path(cache).expanduser() / name, ucl / "inputs" / name)
    else:
        raise ValueError("Prepare the UCL inputs using the repository quick start first.")
    for name, digest in inputs["ucl"].items():
        check_file(ucl / "inputs" / name, digest)
    check_file(ucl / "inputs/predictors.tsv", inputs["predictors_sha256"])
    return dict(os.environ, UCL_WORK=str(ucl), SEMANTIC_TIMING_RELEASE=str(release),
                OPERATOR_CHECKS=str(SUPPORT / "operator_checks"), OPENBLAS_NUM_THREADS="1",
                OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1")


def run_section(section, workspace, env):
    result_dir = Path(workspace).resolve() / "results" / section
    result_dir.mkdir(parents=True, exist_ok=False)
    for name in STEPS[section]:
        completed = subprocess.run([sys.executable, str(HERE / section / name)],
                                   cwd=result_dir, env=dict(env, RESULT_DIR=str(result_dir)),
                                   capture_output=True, text=True)
        if completed.returncode:
            raise RuntimeError(f"{section}/{name} failed:\n{completed.stderr}\n{completed.stdout}")
    expected_dir = HERE / "expected" / section
    expected = sorted(f.name for f in expected_dir.glob("*.json"))
    actual = sorted(f.name for f in result_dir.glob("*.json"))
    if not expected or actual != expected:
        raise ValueError(f"Missing or extra result files in {section}: {actual}")
    for name in expected:
        assert_result(json.loads((result_dir / name).read_text()),
                      json.loads((expected_dir / name).read_text()), f"{section}/{name}")
