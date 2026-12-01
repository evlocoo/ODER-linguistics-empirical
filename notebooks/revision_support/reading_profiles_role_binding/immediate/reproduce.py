import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
from zipfile import ZipFile

os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
from design import construct, COMPANION

def main():
    parser = argparse.ArgumentParser(description="Reproduce the UCL immediate-only sensitivity from its companion.")
    parser.add_argument("--archive",required=True,type=Path,help="UCL_Frequency_Sensitivity.zip")
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    args.output.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory() as tmp, ZipFile(args.archive) as z:
        # Reuse the released cohort-independent split implementation, folds and exact profile reference.
        for module in ("run.py","models.py","profiles.py","rank_ci.py"):
            (Path(tmp)/module).write_bytes(z.read(COMPANION+module))
        sys.path.insert(0,tmp)
        sample=construct(args.archive,args.output)
        print("Design verified",flush=True)
        from prediction import evaluate
        results=evaluate(args.output)
    archive_sha256=hashlib.sha256(args.archive.read_bytes()).hexdigest()
    (args.output/"results.json").write_text(json.dumps(dict(sample=sample, input_archive_sha256=archive_sha256,
                                                           models=results),indent=2)+"\n")
    print("Prediction checks complete",flush=True)

if __name__ == "__main__":
    main()
