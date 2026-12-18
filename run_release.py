"""Execute the public notebooks in scientific order from clean kernels."""

from __future__ import annotations

import csv
import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

import nbformat
from nbclient import NotebookClient


ROOT = Path(__file__).resolve().parent
NOTEBOOKS = [
    ("notebooks/source/00A_ERP_Surface_and_Operator_Verification.ipynb", "notebooks/executed/00A_ERP_Surface_and_Operator_Verification_executed.ipynb", "primary"),
    ("notebooks/source/00B_SPR_Surface_and_Operator_Verification.ipynb", "notebooks/executed/00B_SPR_Surface_and_Operator_Verification_executed.ipynb", "primary"),
    ("notebooks/source/01_ERP_Observer_Separated_Recovery.ipynb", "notebooks/executed/01_ERP_Observer_Separated_Recovery_executed.ipynb", "primary"),
    ("notebooks/source/02_SPR_Observer_Separated_Recovery.ipynb", "notebooks/executed/02_SPR_Observer_Separated_Recovery_executed.ipynb", "primary"),
    ("supporting_same_profile/notebooks/source/ODER_ERP_N400_verification_corrected_v2.ipynb", "supporting_same_profile/notebooks/executed/ODER_ERP_N400_verification_corrected_v2_executed.ipynb", "supporting"),
    ("supporting_same_profile/notebooks/source/ODER_SPR_Natural_Stories_verification_corrected_v2.ipynb", "supporting_same_profile/notebooks/executed/ODER_SPR_Natural_Stories_verification_corrected_v2_executed.ipynb", "supporting"),
    ("notebooks/source/03_Cross_Surface_Relational_Synthesis.ipynb", "notebooks/executed/03_Cross_Surface_Relational_Synthesis_executed.ipynb", "primary"),
    ("notebooks/source/04_ERP_Temporal_Compression.ipynb", "notebooks/executed/04_ERP_Temporal_Compression_executed.ipynb", "phase3"),
    ("secondary_sensitivities/notebooks/source/01_Unrectified_ERP_Sensitivity.ipynb", "secondary_sensitivities/notebooks/executed/01_Unrectified_ERP_Sensitivity_executed.ipynb", "secondary"),
    ("secondary_sensitivities/notebooks/source/02_SPR_Clipping_and_Signed_Slope_Sensitivity.ipynb", "secondary_sensitivities/notebooks/executed/02_SPR_Clipping_and_Signed_Slope_Sensitivity_executed.ipynb", "secondary"),
]


def require_data_root(variable: str) -> Path:
    value = os.getenv(variable, "").strip()
    if not value:
        raise SystemExit(f"Missing {variable}. See README.md for data-root instructions.")
    path = Path(value).expanduser().resolve()
    if not path.exists():
        raise SystemExit(f"{variable} does not exist: {path}")
    return path


def main() -> int:
    if sys.platform == "win32":
        # As in Notebook 09, give ZeroMQ a selector without a shutdown thread.
        import asyncio
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--secondary-only",
        action="store_true",
        help="Run only the two secondary-sensitivity notebooks without rewriting primary or Phase III artifacts.",
    )
    args = parser.parse_args()
    require_data_root("ODER_ERP_DATA_ROOT")
    require_data_root("ODER_SPR_DATA_ROOT")
    os.environ["ODER_EMPIRICAL_ROOT"] = str(ROOT)
    os.environ["ODER_PRIMARY_RELEASE_ROOT"] = str(ROOT)
    os.environ["ODER_ERP_GEOMETRY_OUTPUT_ROOT"] = str(ROOT / "outputs" / "erp")
    os.environ["ODER_SPR_OUTPUT_ROOT"] = str(ROOT / "outputs" / "spr")
    os.environ["ODER_PHASE3_OUTPUT_ROOT"] = str(ROOT / "outputs" / "phase3")
    os.environ["ODER_SECONDARY_SENSITIVITY_ROOT"] = str(ROOT / "secondary_sensitivities")
    os.environ["ODER_SECONDARY_ERP_OUTPUT_ROOT"] = str(ROOT / "secondary_sensitivities" / "outputs" / "erp")
    os.environ["ODER_SECONDARY_SPR_OUTPUT_ROOT"] = str(ROOT / "secondary_sensitivities" / "outputs" / "spr")
    os.environ["ODER_SUPPORTING_ERP_OUTPUT_ROOT"] = str(ROOT / "supporting_same_profile" / "outputs" / "erp")
    os.environ["ODER_SUPPORTING_SPR_OUTPUT_ROOT"] = str(ROOT / "supporting_same_profile" / "outputs" / "spr")
    os.environ["ODER_ERP_WINDOW_SENSITIVITY_CSV"] = str(
        ROOT / "supporting_same_profile" / "outputs" / "erp" / "erp_window_sensitivity.csv"
    )

    selected = [entry for entry in NOTEBOOKS if not args.secondary_only or entry[2] == "secondary"]
    rows = []
    for source_name, target_name, stage in selected:
        source = ROOT / source_name
        target = ROOT / target_name
        target.parent.mkdir(parents=True, exist_ok=True)
        if not source.is_file():
            raise SystemExit(f"Required source notebook is absent: {source}")
        notebook = nbformat.read(source, as_version=4)
        started = time.time()
        status, message = "PASS", ""
        try:
            client = NotebookClient(
                notebook,
                timeout=None,
                kernel_name=notebook.metadata.get("kernelspec", {}).get("name", "python3"),
                resources={"metadata": {"path": str(ROOT)}},
                allow_errors=False,
            )
            client.execute()
            nbformat.write(notebook, target)
        except Exception as exc:
            status, message = "FAIL", f"{type(exc).__name__}: {exc}"
            nbformat.write(notebook, target)
        rows.append({"notebook": source.relative_to(ROOT).as_posix(), "stage": stage, "status": status, "seconds": time.time() - started, "executed_path": target.relative_to(ROOT).as_posix(), "message": message})
        print(f"{status}: {source.relative_to(ROOT).as_posix()} ({rows[-1]['seconds']:.1f}s)")
        if status != "PASS":
            break

    notebooks_passed = len(rows) == len(selected) and all(row["status"] == "PASS" for row in rows)
    figure_status = "NOT RUN"
    figure_message = "notebooks did not complete"
    if notebooks_passed and not args.secondary_only:
        try:
            subprocess.check_call([sys.executable, str(ROOT / "tools" / "build_paper_figures.py")])
            figure_status = "PASS"
            figure_message = "11 paper-facing figures built"
        except Exception as exc:
            figure_status = "FAIL"
            figure_message = f"{type(exc).__name__}: {exc}"
    elif notebooks_passed:
        figure_status = "SKIPPED"
        figure_message = "secondary-only execution"

    prefix = "secondary_" if args.secondary_only else ""
    report = ROOT / "reports" / f"{prefix}notebook_execution_report.csv"
    with report.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["notebook", "stage", "status", "seconds", "executed_path", "message"])
        writer.writeheader(); writer.writerows(rows)
    with (ROOT / "reports" / f"{prefix}paper_figure_generation_report.csv").open(
        "w", newline="", encoding="utf-8"
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=["status", "message"])
        writer.writeheader()
        writer.writerow({"status": figure_status, "message": figure_message})
    return 0 if notebooks_passed and figure_status in {"PASS", "SKIPPED"} else 1


if __name__ == "__main__":
    sys.exit(main())

