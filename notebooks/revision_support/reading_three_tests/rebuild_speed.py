"""Reconstruct reader-level speed and profiles directly from the word observations."""
import os
import sys
from pathlib import Path

import numpy as np

from importlib.util import module_from_spec, spec_from_file_location

ROOT = Path(__file__).resolve().parent
os.environ["UCL_WORK"] = str(ROOT / "external/ucl")
spec = spec_from_file_location("original_speed_analysis", ROOT / "external/speed/check.py")
analysis = module_from_spec(spec)
spec.loader.exec_module(analysis)

if __name__ == "__main__":
    calibration, readers, profile, speed, _ = analysis.load_design()
    with np.load(ROOT / "speed/design.npz") as reference:
        np.testing.assert_array_equal(calibration, reference["cal"])
        np.testing.assert_array_equal(readers, reference["ids"])
        np.testing.assert_allclose(profile, reference["profiles"], atol=1e-12, rtol=1e-10)
        np.testing.assert_allclose(speed, reference["median_log_speed"], atol=1e-12, rtol=1e-10)
    print("Verified speed, profile coordinates, reader IDs, and calibration sentences from word observations.")
