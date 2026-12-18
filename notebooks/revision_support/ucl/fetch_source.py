"""Acquire the verified publisher supplement and prepare local UCL inputs."""
import argparse
import csv
import hashlib
import io
from pathlib import Path
import unicodedata
from urllib.request import Request, urlopen
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

SOURCE = 'https://static-content.springer.com/esm/art%3A10.3758%2Fs13428-012-0313-y/MediaObjects/13428_2012_313_MOESM1_ESM.zip'
SHA = '797ae59b8d7aaf80dd1653910eae1643f2bcf79cdacaf1611ccd51dbfc628e30'
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RAW = ROOT / 'inputs/ucl'
CACHE = RAW / 'publisher-supplement.zip'
NAMES = ('selfpacedreading.RT.txt', 'selfpacedreading.subj.txt', 'README.txt')
PREDICTOR_SHA = '65fe957176dc04e7bd5443a2464c1a55a1dc6413675844ee813a797491b521ab'
WORDS_SHA = 'ff13ccb288d7c445b6bd4b4132ed4d8106ef6b241adeddd8adb4b2e1ecc6b66b'


def checked(data, digest, label):
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f'Unexpected {label} checksum')
    return data


def extract(body):
    checked(body, SHA, 'source archive')
    files = {}
    with ZipFile(io.BytesIO(body)) as archive:
        for name in NAMES:
            paths = [p for p in archive.namelist()
                     if Path(p).name == name and not p.startswith('__MACOSX/')]
            if len(paths) != 1:
                raise ValueError(f'Expected one {name}')
            files[name] = archive.read(paths[0])
    return files


def lexical_form(word):
    while word and unicodedata.category(word[0]).startswith('P'):
        word = word[1:]
    while word and unicodedata.category(word[-1]).startswith('P'):
        word = word[:-1]
    return word.casefold()


def tsv(rows):
    handle = io.StringIO(newline='')
    csv.writer(handle, delimiter='\t', lineterminator='\n').writerows(rows)
    return handle.getvalue().encode()


def reconstruct(raw):
    words = {}
    rows = csv.DictReader(io.StringIO(raw.decode()), delimiter='\t', quoting=csv.QUOTE_NONE)
    for row in rows:
        key = int(row['sent_nr']), int(row['word_pos'])
        if words.setdefault(key, row['word']) != row['word']:
            raise ValueError(f'Inconsistent displayed word at {key}')
    displayed = tsv([('sent_nr', 'word_pos', 'word'),
                     *((sid, pos, words[sid, pos]) for sid, pos in sorted(words))])
    values = HERE / 'inputs/predictor_values.tsv'
    with values.open(encoding='utf-8', newline='') as handle:
        predictor_rows = [('sent_nr', 'word_pos', 'word', 'surprisal', 'zipf_frequency',
                           'word_length', 'lexical_form', 'n_subtokens')]
        for row in csv.DictReader(handle, delimiter='\t'):
            word = words[int(row['sent_nr']), int(row['word_pos'])]
            form = lexical_form(word)
            predictor_rows.append((row['sent_nr'], row['word_pos'], word, row['surprisal'],
                                   row['zipf_frequency'], len(form), form, row['n_subtokens']))
    return (checked(displayed, WORDS_SHA, 'displayed words'),
            checked(tsv(predictor_rows), PREDICTOR_SHA, 'reconstructed predictors'))


def prepare(body):
    files = extract(body)
    displayed, predictors = reconstruct(files[NAMES[0]])
    support = HERE.parent
    earlier = support / 'reading_three_tests/external/ucl/inputs'
    frequency = support / 'reading_profiles_role_binding/inputs'
    # The unchanged analysis programs expect the original local file layout.
    buffer = io.BytesIO()
    with ZipFile(frequency / 'UCL_Frequency_Code_and_Reference.zip') as src:
        with ZipFile(buffer, 'w', ZIP_DEFLATED) as dst:
            for entry in src.infolist():
                dst.writestr(entry, src.read(entry))
            for name, data in dict(files, **{'predictors.tsv': predictors}).items():
                member = ZipInfo('external/ucl/inputs/' + name, date_time=(1980, 1, 1, 0, 0, 0))
                member.create_system = 3
                dst.writestr(member, data, compress_type=ZIP_DEFLATED)
    RAW.mkdir(parents=True, exist_ok=True)
    for directory in (RAW, HERE / 'inputs', earlier):
        for name, data in files.items():
            (directory / name).write_bytes(data)
    for directory in (HERE / 'inputs', earlier):
        (directory / 'predictors.tsv').write_bytes(predictors)
    (HERE / 'inputs/displayed_words.tsv').write_bytes(displayed)
    (frequency / 'UCL_Frequency_Sensitivity.zip').write_bytes(buffer.getvalue())
    CACHE.write_bytes(body)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--archive', type=Path, help='Previously downloaded publisher ZIP')
    source.add_argument('--offline', action='store_true', help='Use only the local verified cache')
    args = parser.parse_args()
    if args.archive:
        body = args.archive.read_bytes()
    elif CACHE.is_file():
        body = CACHE.read_bytes()
    elif args.offline:
        parser.error('Run notebooks/revision_support/ucl/fetch_source.py first to prepare UCL inputs.')
    else:
        request = Request(SOURCE, headers={'User-Agent': 'UCL-research-reproduction/1.0'})
        with urlopen(request, timeout=90) as response:
            body = response.read()
    try:
        prepare(body)
    except ValueError as error:
        parser.exit(1, f'UCL setup failed: {error}\n')
    print('Verified publisher supplement and prepared local UCL inputs.')


if __name__ == '__main__':
    main()
