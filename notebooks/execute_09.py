"""Execute Notebook 09 unchanged in a fresh kernel and save its reading copy."""
import json
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def clean_outputs(notebook):
    for cell in notebook.cells:
        cell.metadata.pop('execution', None)
        for output in cell.get('outputs', []):
            plain = output.get('data', {}).get('text/plain', '')
            if output.output_type == 'execute_result' and plain.startswith('CompletedProcess(args=') and plain.endswith('returncode=0)'):
                output.data['text/plain'] = 'Companion runner completed successfully (returncode 0).'


def main():
    if not __debug__:
        raise RuntimeError('Run verification without Python optimization')
    if sys.platform == 'win32':
        # ZeroMQ needs add_reader. Use a selector directly so Tornado does
        # not need a second event loop thread during Windows kernel shutdown.
        import asyncio
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    import nbformat
    from nbclient import NotebookClient
    source = ROOT/'notebooks/source/09_Reading_Profiles_and_Role_Binding.ipynb'
    target = ROOT/'notebooks/executed/09_Reading_Profiles_and_Role_Binding_executed.ipynb'
    notebook = nbformat.read(source, as_version=4)
    originals = [(c.cell_type, c.source) for c in notebook.cells]
    if 'COMPARE_ONLY = False' not in notebook.cells[1].source:
        raise ValueError('Notebook must retain the default full-run path')
    with tempfile.TemporaryDirectory(prefix='reading-role-kernel-') as temp:
        kernel = Path(temp)/'kernels/python3'
        kernel.mkdir(parents=True)
        (kernel/'kernel.json').write_text(json.dumps(dict(argv=[sys.executable, '-m', 'ipykernel_launcher', '-f', '{connection_file}'], display_name='Python 3', language='python')), encoding='utf-8')
        os.environ['JUPYTER_PATH'] = temp
        os.environ['JUPYTER_RUNTIME_DIR'] = str(Path(temp)/'runtime')
        os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
        os.environ['PYTHONUTF8'] = '1'
        NotebookClient(notebook, timeout=None, startup_timeout=60, kernel_name='python3', resources={'metadata': {'path': str(ROOT)}}).execute()
    clean_outputs(notebook)
    if originals != [(c.cell_type, c.source) for c in notebook.cells]:
        raise ValueError('Notebook cell sources changed during execution')
    target.parent.mkdir(parents=True, exist_ok=True)
    nbformat.write(notebook, target)
    print(f'Executed {target.name} through the default full-run path')


if __name__ == '__main__':
    main()
