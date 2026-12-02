"""Download the original UCL supplement and extract only the files run.py needs."""
import hashlib
import io
from pathlib import Path
from urllib.request import Request, urlopen
from zipfile import ZipFile

SOURCE = 'https://static-content.springer.com/esm/art%3A10.3758%2Fs13428-012-0313-y/MediaObjects/13428_2012_313_MOESM1_ESM.zip'
SHA = '797ae59b8d7aaf80dd1653910eae1643f2bcf79cdacaf1611ccd51dbfc628e30'
if __name__ == '__main__':
    root = Path(__file__).resolve().parent / 'inputs'
    root.mkdir(exist_ok=True)
    with urlopen(Request(SOURCE,headers={'User-Agent':'UCL-research-reproduction/1.0'}), timeout=90) as f:
        body=f.read()
    if hashlib.sha256(body).hexdigest()!=SHA:
        raise ValueError('Unexpected source archive checksum')
    with ZipFile(io.BytesIO(body)) as archive:
        for name in ['selfpacedreading.RT.txt','selfpacedreading.subj.txt','README.txt']:
            paths = [p for p in archive.namelist() if Path(p).name == name and not p.startswith('__MACOSX/')]
            if len(paths)!=1:
                raise ValueError(f'Expected one {name}')
            (root/name).write_bytes(archive.read(paths[0]))
