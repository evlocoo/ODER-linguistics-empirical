"""Reject a corrupted temporary output under ordinary and optimized Python."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
PAIRS = [('immediate/expected/results.json', 'immediate/results.json'),
         ('depth/results.json', 'depth.json'),
         ('role/operating_characteristics.csv', 'role/operating_characteristics.csv'),
         ('role/run_metadata.json', 'role/run_metadata.json'),
         ('role/variance_check.csv', 'role/variance_check.csv'),
         ('verification/behavioral_check.json', 'behavioral_check.json'),
         ('verification/role_check.json', 'role_check.json'),
         ('inputs/role_witness/results.json', 'role_witness.json')]


def main():
    with tempfile.TemporaryDirectory(prefix='verification-guard-') as folder:
        output = Path(folder)
        for source, target in PAIRS:
            dest = output/target
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT/source, dest)
        path = output/'immediate/results.json'
        data = json.loads(path.read_text())
        archive = ROOT/'inputs/UCL_Frequency_Sensitivity.zip'
        data['input_archive_sha256'] = hashlib.sha256(archive.read_bytes()).hexdigest()
        path.write_text(json.dumps(data), encoding='utf-8')
        command = [str(ROOT/'reproduce_all.py'), '--compare-only', '--output', str(output)]
        env = dict(os.environ, PYTHONUTF8='1')
        env.pop('PYTHONOPTIMIZE', None)
        good = subprocess.run([sys.executable, *command], env=env, capture_output=True, text=True)
        if good.returncode or '"status": "PASS"' not in good.stdout:
            raise RuntimeError('Unaltered control failed')
        (output/'comparison.json').unlink()
        data['models']['flexible']['augmented_vs_rival']['joint']['gain_percent'] += 1.0
        path.write_text(json.dumps(data), encoding='utf-8')
        for options in ([], ['-O']):
            result = subprocess.run([sys.executable, *options, *command], env=env, capture_output=True, text=True)
            if result.returncode == 0 or '"status": "PASS"' in result.stdout or (output/'comparison.json').exists():
                raise RuntimeError(f'Corrupted temporary output falsely passed: {options}')
            print(f'{"python -O" if options else "python"}: corrupted temporary output rejected')
    print('PASS: unaltered control accepted; both corrupt-output invocations rejected')


if __name__ == '__main__':
    main()
