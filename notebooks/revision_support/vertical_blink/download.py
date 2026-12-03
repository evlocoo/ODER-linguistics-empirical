"""Fetch the 40 public NEMAR mirror records using HTTPS and verify data integrity."""
import argparse
import concurrent.futures
import csv
import hashlib
import time
from pathlib import Path
from urllib.request import urlopen

REFERENCE = Path(__file__).resolve().parent / "reference"
BASE = "https://data.nemar.org/nm000132/v1.1.1/"


def download(item):
    remote, local, digest = item
    local.parent.mkdir(parents=True, exist_ok=True)
    if local.is_file() and digest:
        with local.open("rb") as fh:
            if hashlib.file_digest(fh,"sha256").hexdigest() == digest:
                return
    partial = local.with_suffix(local.suffix+".partial")
    for attempt in range(4):
        try:
            with urlopen(BASE+remote, timeout=100) as response, partial.open("wb") as out:
                computed = hashlib.sha256()
                while chunk := response.read(1024*1024):
                    computed.update(chunk)
                    out.write(chunk)
            if digest and computed.hexdigest() != digest:
                raise ValueError(f"Hash mismatch for {remote}")
            partial.replace(local)
            return
        except (OSError, ValueError):
            partial.unlink(missing_ok=True)
            if attempt == 3:
                raise
            time.sleep(2**attempt)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw",type=Path)
    args = parser.parse_args()
    with (REFERENCE/"phase3_erp_input_manifest_frozen.csv").open() as f:
        original = list(csv.DictReader(f))
    with (REFERENCE/"nemar_acquisition_integrity.csv").open() as f:
        headers = {r["subject"]:r["NEMAR_set_SHA256"] for r in csv.DictReader(f)}
    items = []
    for row in original:
        rel, role = row["relative_path"], row["file_role"]
        dest = args.raw/rel
        if role == "continuous EEG samples":
            items.append((rel,dest,row["sha256"]))
        elif role == "event table":
            items.append((rel,dest.with_name(dest.stem+"_nemar.tsv"),row["sha256"]))
        elif role == "EEGLAB header":
            items.append((rel,dest.with_name(dest.stem+"_nemar.set"),headers[row["subject"]]))
            channels = rel.replace("_eeg.set","_channels.tsv")
            items.append((channels,args.raw/channels,None))
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(download,items))
    print(f"Retrieved {len(items)} files; run.py checks channel metadata against each verified header.")


if __name__ == "__main__":
    main()
