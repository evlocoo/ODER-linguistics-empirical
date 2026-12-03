"""Run the supplied analyses and compare every reference field without overwriting it."""
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys

if not __debug__:
    raise RuntimeError('Verification requires assertions enabled; run Python without -O, -OO, or PYTHONOPTIMIZE.')

ROOT = Path(__file__).resolve().parent
UCL_ARCHIVE = ROOT / 'inputs/UCL_Frequency_Sensitivity.zip'
ATOL, RTOL = 1e-8, 1e-9


def compare(expected, actual, location, stats, *, atol=ATOL, rtol=RTOL):
    """Require identical structure/text and compare every finite numerical leaf."""
    if isinstance(expected, dict):
        assert isinstance(actual, dict) and expected.keys() == actual.keys(), location
        for key in expected:
            compare(expected[key], actual[key], f'{location}.{key}', stats, atol=atol, rtol=rtol)
    elif isinstance(expected, list):
        assert isinstance(actual, list) and len(expected) == len(actual), location
        for i, (a, b) in enumerate(zip(expected, actual)):
            compare(a, b, f'{location}[{i}]', stats, atol=atol, rtol=rtol)
    elif isinstance(expected, bool) or expected is None:
        assert expected == actual and type(expected) is type(actual), location
    elif isinstance(expected, (int, float)):
        assert isinstance(actual, (int, float)) and not isinstance(actual, bool), location
        assert math.isfinite(expected) and math.isfinite(actual), location
        if isinstance(expected, int):
            assert expected == actual, (location, expected, actual)
        else:
            assert math.isclose(expected, actual, abs_tol=atol, rel_tol=rtol), (location, expected, actual)
        stats['numbers'] += 1
        stats['max_absolute_difference'] = max(stats['max_absolute_difference'], abs(expected-actual))
    else:
        assert expected == actual, (location, expected, actual)


def csv_rows(path):
    with path.open(newline='', encoding='utf-8') as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        for key, value in row.items():
            try:
                row[key] = float(value)
            except ValueError:
                pass  # Preserve blanks and the literal model label "null".
    return rows


def compare_outputs(output):
    pairs = [
        ('immediate/expected/results.json', 'immediate/results.json'),
        ('depth/results.json', 'depth.json'),
        ('role/operating_characteristics.csv', 'role/operating_characteristics.csv'),
        ('role/run_metadata.json', 'role/run_metadata.json'),
        ('role/variance_check.csv', 'role/variance_check.csv'),
        ('verification/behavioral_check.json', 'behavioral_check.json'),
        ('verification/role_check.json', 'role_check.json'),
        ('inputs/role_witness/results.json', 'role_witness.json'),
    ]
    report = {'absolute_tolerance': ATOL, 'relative_tolerance': RTOL, 'comparisons': {}}
    for reference, generated in pairs:
        loader = csv_rows if reference.endswith('.csv') else lambda p: json.loads(p.read_text(encoding='utf-8'))
        stats = {'numbers': 0, 'max_absolute_difference': 0.0}
        expected = loader(ROOT/reference)
        if reference == 'immediate/expected/results.json':
            # The transport ZIP is regenerated locally. Its checksum records the
            # actual run input, while the archived numerical reference stays frozen.
            expected['input_archive_sha256'] = hashlib.sha256(UCL_ARCHIVE.read_bytes()).hexdigest()
        compare(expected, loader(output/generated), reference, stats)
        report['comparisons'][reference] = stats
    report['status'] = 'PASS'
    (output/'comparison.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT/'rerun')
    parser.add_argument('--compare-only', action='store_true', help='Compare an existing completed run; do not rerun analyses.')
    args = parser.parse_args()
    output = args.output.resolve()
    allowed = output != ROOT and ROOT not in output.parents
    allowed = allowed or output == ROOT/'rerun' or ROOT/'rerun' in output.parents
    if not allowed:
        raise ValueError('Use rerun/ or a directory outside the companion.')
    if args.compare_only:
        print(json.dumps(compare_outputs(output), indent=2))
        return
    if output.exists() and any(output.iterdir()):
        raise ValueError('Output directory must be empty for a fresh run; choose another location or use --compare-only.')
    output.mkdir(parents=True, exist_ok=True)
    for line in (ROOT/'SHA256SUMS').read_text().splitlines():
        expected, name = line.split(maxsplit=1)
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest() == expected, name
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1')
    def run(label, script, *arguments, json_output=None):
        print(f'Running {label}', flush=True)
        completed = subprocess.run([sys.executable, str(script), *map(str, arguments)], cwd=ROOT, env=env, capture_output=True, text=True, encoding='utf-8')
        (output/f'{label}.log').write_text(completed.stdout+completed.stderr, encoding='utf-8')
        completed.check_returncode()
        if json_output:
            json.loads(completed.stdout)
            (output/json_output).write_text(completed.stdout, encoding='utf-8')
        print(f'Completed {label}', flush=True)
    archive = UCL_ARCHIVE
    run('immediate', ROOT/'immediate/reproduce.py', '--archive', archive, '--output', output/'immediate')
    run('depth', ROOT/'depth/run.py', '--inputs', archive, '--output', output/'depth.json')
    shutil.copytree(ROOT/'role', output/'role')
    run('role_simulation', output/'role/simulate.py')
    run('role_variance', output/'role/validate.py')
    run('independent_behavioral', ROOT/'verification/verify_benchmarks.py', '--input', archive, '--immediate-design', output/'immediate/design.npz', json_output='behavioral_check.json')
    run('independent_role', ROOT/'verification/verify_role.py', output/'role/operating_characteristics.csv', json_output='role_check.json')
    run('role_witness', ROOT/'inputs/role_witness/verify.py', json_output='role_witness.json')
    print(json.dumps(compare_outputs(output), indent=2))


if __name__ == '__main__':
    main()
