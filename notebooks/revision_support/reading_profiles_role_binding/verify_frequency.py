"""Reproduce and separately compare all 222 values in the included frequency archive."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile
from reproduce_all import compare, ROOT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT/'rerun/frequency')
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists() and any(output.iterdir()):
        raise ValueError('Choose an empty frequency output directory')
    output.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(ROOT/'inputs/UCL_Frequency_Sensitivity.zip') as archive:
        for info in archive.infolist():
            if info.is_dir():
                continue
            dest = (output/info.filename).resolve()
            if output not in dest.parents:
                raise ValueError('Archive member leaves output directory')
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(archive.read(info))
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1')
    subprocess.run([sys.executable, str(output/'run_frequency.py'), str(output), str(output/'reproduced.json')], env=env, check=True)
    stats = {'numbers': 0, 'max_absolute_difference': 0.0}
    compare(json.loads((output/'results.json').read_text()), json.loads((output/'reproduced.json').read_text()), 'frequency', stats, atol=1e-8, rtol=1e-7)
    if stats['numbers'] != 222:
        raise ValueError(f'Expected 222 numerical reference values, found {stats["numbers"]}')
    report = {'status': 'PASS', 'absolute_tolerance': 1e-8, 'relative_tolerance': 1e-7, **stats}
    (output/'comparison.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
