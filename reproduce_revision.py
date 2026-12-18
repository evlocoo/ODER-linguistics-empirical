"""Reproduce the empirical revision offline with the active Python 3.12 interpreter."""
import csv
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
SUPPORT = 'notebooks/revision_support'
COMPANION = f'{SUPPORT}/reading_profiles_role_binding'

STAGES = [
    ('Notebooks 05–07', ['notebooks/reproduce.py', '05', '06', '07']),
    ('Three reading tests', [f'{SUPPORT}/reading_three_tests/reproduce.py']),
    ('Operator checks', [f'{SUPPORT}/operator_checks/checks.py', '--release', '.',
                         '--corpus', f'{SUPPORT}/reading_three_tests/data/naturalstories',
                         '--output', 'notebooks/reproduced/operator_checks.json']),
    ('Operator verifier', [f'{SUPPORT}/operator_checks/verify.py', 'notebooks/reproduced/operator_checks.json']),
    ('Notebook 09 full run', ['notebooks/execute_09.py']),
    ('Frequency comparison', [f'{COMPANION}/verify_frequency.py']),
    ('Reverse comparison', [f'{COMPANION}/reverse_prediction.py']),
    ('Corrupt-output test', [f'{COMPANION}/test_verification_guard.py']),
    ('Vertical-blink correction test', [f'{SUPPORT}/vertical_blink/test_blink.py']),
    ('Vertical-blink estimates and intervals', [f'{SUPPORT}/vertical_blink/verify_statistics.py']),
    ('Exact timing and matched reading analyses', ['notebooks/reproduce.py','10','11']),
    ('Root release verifier', ['verify_release.py']),
]


def preserve_previous(history):
    """Archive generated folders; copy the reading copy and reports before rewriting."""
    folders = ['notebooks/reproduced', f'{SUPPORT}/reading_three_tests/results', f'{COMPANION}/rerun']
    files = ['notebooks/executed/09_Reading_Profiles_and_Role_Binding_executed.ipynb',
             'reports/release_integrity_report.csv', 'reports/RELEASE_VALIDATION_REPORT.md']
    preserved = []
    for name in folders + files:
        source = ROOT/name
        if not source.exists():
            continue
        destination = history/'previous'/name
        # Only these named paths inside this checkout may be archived.
        if source.is_symlink() or ROOT not in source.resolve().parents or history not in destination.resolve().parents:
            raise ValueError(f'Cannot archive a path outside this checkout: {name}')
        destination.parent.mkdir(parents=True, exist_ok=True)
        if name in folders:
            shutil.move(str(source), str(destination))
        else:
            shutil.copy2(source, destination)
        preserved.append(name)
    return preserved


def run_stage(index, name, arguments, history, env):
    print(f'[{index}/{len(STAGES)}] {name}', flush=True)
    with (history/f'{index:02d}.log').open('w', encoding='utf-8') as log:
        process = subprocess.Popen([sys.executable, *arguments], cwd=ROOT, env=env,
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   text=True, encoding='utf-8', errors='replace')
        for line in process.stdout:
            print(line, end='', flush=True)
            log.write(line)
            log.flush()
        code = process.wait()
    if code:
        raise subprocess.CalledProcessError(code, arguments)


def summarize():
    with (ROOT/'reports/release_integrity_report.csv').open(newline='', encoding='utf-8') as handle:
        rows = list(csv.DictReader(handle))
    failures = sum(row['status'] != 'PASS' for row in rows)
    original = json.loads((ROOT/COMPANION/'rerun/comparison.json').read_text(encoding='utf-8'))
    frequency = json.loads((ROOT/COMPANION/'rerun/frequency/comparison.json').read_text(encoding='utf-8'))
    reverse = json.loads((ROOT/COMPANION/'rerun/reverse_prediction.json').read_text(encoding='utf-8'))
    count = sum(item['numbers'] for item in original['comparisons'].values())
    if failures or original['status'] != 'PASS' or len(original['comparisons']) != 8 or count != 2412:
        raise ValueError('Root or original companion comparison did not pass in full')
    if frequency['status'] != 'PASS' or frequency['numbers'] != 222:
        raise ValueError('Frequency comparison did not pass all 222 values')
    return {'status': 'PASS', 'python': sys.version.split()[0], 'stages_passed': len(STAGES),
            'original_reference_files': 8, 'original_numerical_values': count,
            'frequency_numerical_values': frequency['numbers'], 'reverse_comparison': reverse['models'],
            'root_checks': len(rows), 'root_nonpassing': failures}


def main():
    if sys.version_info[:2] != (3, 12) or not __debug__:
        print('FAILED: environment — use Python 3.12 without -O, -OO, or PYTHONOPTIMIZE.', file=sys.stderr)
        return 2
    runs = ROOT/'.revision-runs'
    runs.mkdir(exist_ok=True)
    history = Path(tempfile.mkdtemp(prefix=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ-'), dir=runs))
    stage = 'Preserve previous results'
    try:
        stage = 'Verify local UCL inputs'
        subprocess.run([sys.executable, str(ROOT / SUPPORT / 'ucl/fetch_source.py'), '--offline'],
                       cwd=ROOT, check=True)
        stage = 'Preserve previous results'
        previous = preserve_previous(history)
        print(f'Run records: {history.relative_to(ROOT).as_posix()}', flush=True)
        print(f'Preserved {len(previous)} existing result paths under this run’s previous/ directory.', flush=True)
        env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1',
                   PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1', MPLBACKEND='Agg',
                   SEMANTIC_TIMING_RELEASE=str(ROOT), UCL_DATA_DIR=str(ROOT/'inputs/ucl'))
        for index, (stage, arguments) in enumerate(STAGES, 1):
            run_stage(index, stage, arguments, history, env)
        stage = 'Summarize verification'
        summary = summarize()
        summary['preserved_previous_paths'] = previous
        (history/'summary.json').write_text(json.dumps(summary, indent=2)+'\n', encoding='utf-8')
        print(f'PASS: {len(STAGES)} stages; 8 original files / 2,412 values; 222 frequency values; reverse comparison and corrupt-output test passed.', flush=True)
        print(f'Root verifier: {summary["root_checks"]} PASS, 0 nonpassing. Run records: {history.relative_to(ROOT).as_posix()}', flush=True)
        return 0
    except Exception as error:
        print(f'FAILED: {stage}: {error}', file=sys.stderr, flush=True)
        print(f'Prior results and logs are preserved in {history.relative_to(ROOT).as_posix()}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
