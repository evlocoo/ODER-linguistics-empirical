"""Run the reading analyses and compare their outputs with the archived estimates."""
import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parent


def verify_files():
    manifest = BASE / "SHA256SUMS.txt"
    for entry in manifest.read_text().splitlines():
        expected, name = entry.split("  ", 1)
        with (BASE / name).open("rb") as handle:
            actual = hashlib.file_digest(handle, "sha256").hexdigest()
        if actual != expected:
            raise ValueError(f"Checksum mismatch: {name}")


def compare(actual, recorded, location):
    if isinstance(recorded, dict):
        if actual.keys() != recorded.keys():
            raise ValueError(f"Different result fields: {location}")
        for key, value in recorded.items():
            compare(actual[key], value, f"{location}.{key}")
    elif isinstance(recorded, list):
        if not isinstance(actual, list) or len(actual) != len(recorded):
            raise ValueError(f"Different result shape: {location}")
        for i, (value, reference) in enumerate(zip(actual, recorded)):
            compare(value, reference, f"{location}[{i}]")
    elif type(recorded) is float:
        if not math.isclose(actual, recorded, rel_tol=1e-7, abs_tol=1e-8):
            raise ValueError(f"Numerical mismatch: {location}: {actual} vs. {recorded}")
    elif actual != recorded:
        raise ValueError(f"Different result: {location}: {actual!r} vs. {recorded!r}")


def run(script, *args, env):
    result = subprocess.run([sys.executable, str(BASE / script), *map(str, args)], env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if result.returncode:
        sys.stderr.write(result.stdout)
        result.check_returncode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=BASE / "results")
    args = parser.parse_args()
    verify_files()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1",
               MKL_NUM_THREADS="1", VECLIB_MAXIMUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1")
    with tempfile.TemporaryDirectory(prefix="reading-profiles-") as temporary:
        work = Path(temporary)
        ucl = BASE / "external/ucl"
        print("Rebuilding usual reading speed and reader profiles from UCL word observations.", flush=True)
        run("rebuild_speed.py", env=env)
        run("speed/run.py", "--out", work / "speed.json", env=env)
        print("Separating lexical and positional contributions on the same UCL word pairs.", flush=True)
        run("lexical/run.py", "--ucl", ucl, "--raw-dir", ucl / "inputs", "--predictor-dir",
            ucl / "inputs", "--baseline", ucl / "earlier_lexical_results.json",
            "--output", work / "lexical.json", env=env)
        run_natural_stories(work, env)
        verified = {}
        for reference in sorted((BASE / "expected").glob("*.json")):
            generated = work / reference.name
            data = generated.read_text()
            compare(json.loads(data), json.loads(reference.read_text()), reference.name)
            verified[reference.name] = data
        for name, data in verified.items():
            (output / name).write_text(data)
            print(f"Reproduced {name}", flush=True)
    print(f"Saved verified results in {output}", flush=True)


def run_natural_stories(work, env):
    corpus = BASE / "data/naturalstories"
    design = work / "naturalstories_design"
    design.mkdir()
    env = dict(env, NATURAL_STORIES=str(corpus), SEMANTIC_TIMING_RELEASE=str(BASE / "external/release"),
               NATURAL_STORIES_PARSE=str(corpus / "dependency_parses/stories-aligned.conllx"),
               LOAD_RESULT_DIR=str(design))
    print("Aligning displayed words to their parses and reconstructing the Natural Stories word pairs.", flush=True)
    run("load/prepare.py", env=env)
    run("load/verify.py", env=env)
    run("calibration/calibration.py", "--design", design, "--scorer", BASE / "load",
        "--output", work / "calibration.json", env=env)
    print("Estimating the cross-story gain from the load interaction.", flush=True)
    run("load/score.py", env=env)
    run("load/check_score.py", design, env=env)
    for source, destination in [("results", "load"), ("support", "load_support"),
                                ("verification", "load_verification")]:
        (design / f"{source}.json").replace(work / f"{destination}.json")


if __name__ == "__main__":
    main()
