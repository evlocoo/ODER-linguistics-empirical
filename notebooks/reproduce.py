"""Execute the empirical notebooks from source, one fresh IPython process per notebook."""
import argparse
import base64
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "notebooks/source"
NUMBERS = ("05", "06", "07", "10", "11")


def execute(number, destination):
    import nbformat
    from IPython.core.interactiveshell import InteractiveShell
    from IPython.utils.capture import capture_output

    name, = SOURCE.glob(number + "_*.ipynb")
    book = nbformat.read(name, as_version=4)
    shell = InteractiveShell.instance()
    count = 0
    for cell in book.cells:
        if cell.cell_type == "markdown":
            # Sibling source links must also resolve from the saved reading copy.
            cell.source = re.sub(r"\]\((\d\d_[^/)]+\.ipynb)\)", r"](../source/\1)", cell.source)
        if cell.cell_type != "code":
            continue
        count += 1
        shell.execution_count = count
        with capture_output() as captured:
            result = shell.run_cell(cell.source, store_history=True)
        result.raise_error()
        cell.execution_count = count
        cell.outputs = []
        for label in ("stdout", "stderr"):
            value = getattr(captured, label)
            if value:
                cell.outputs.append(nbformat.v4.new_output("stream", name=label, text=value))
        for item in captured.outputs:
            data = {k: base64.b64encode(v).decode("ascii") if isinstance(v, bytes) else v
                    for k, v in item.data.items()}
            cell.outputs.append(nbformat.v4.new_output("display_data", data=data, metadata=item.metadata))
    nbformat.validate(book)
    destination.mkdir(parents=True, exist_ok=True)
    output = destination / (name.stem + "_executed.ipynb")
    with tempfile.NamedTemporaryFile(dir=destination, mode="w", encoding="utf-8", delete=False) as tmp:
        nbformat.write(book, tmp)
    os.replace(tmp.name, output)
    print(f"Reproduced {output.name} ({count} code cells)", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("numbers", nargs="*", help="Notebook numbers; default: 05 06 07")
    parser.add_argument("--output", type=Path, default=ROOT / "notebooks/reproduced",
                        help="Destination for fresh executed copies")
    parser.add_argument("--worker", choices=NUMBERS, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        execute(args.worker, args.output)
        return
    selected = args.numbers or NUMBERS[:3]
    if any(number not in NUMBERS for number in selected):
        parser.error("Choose from 05, 06, 07, 10, 11.")
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1",
               PYTHONDONTWRITEBYTECODE="1", MPLBACKEND="Agg")
    if (ROOT / "inputs/ucl/selfpacedreading.RT.txt").is_file():
        env.setdefault("UCL_DATA_DIR", str(ROOT / "inputs/ucl"))
    if (ROOT / "outputs/phase3").is_dir():
        env.setdefault("SEMANTIC_TIMING_RELEASE", str(ROOT))
    for number in selected:
        subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker", number,
                        "--output", str(args.output.resolve())], cwd=ROOT, env=env, check=True)


if __name__ == "__main__":
    main()
