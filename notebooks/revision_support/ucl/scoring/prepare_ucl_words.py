"""Extract only UCL participant-independent presented-word identities from the published file."""
import csv
from pathlib import Path

directory = Path(__file__).resolve().parent
words = {}
with (directory/'selfpacedreading.RT.txt').open(encoding='utf-8', newline='') as handle:
    header = handle.readline().rstrip('\r\n').split('\t')
    sid, pos, word = [header.index(x) for x in ('sent_nr','word_pos','word')]
    for line in handle:
        fields = line.rstrip('\r\n').split('\t')
        key = (int(fields[sid]),int(fields[pos]))
        assert words.setdefault(key,fields[word]) == fields[word]
assert len(words) == 4957 and len({key[0] for key in words}) == 361
with (directory/'displayed_words.tsv').open('w',newline='',encoding='utf-8') as handle:
    writer = csv.writer(handle,delimiter='\t',lineterminator='\n')
    writer.writerow(['sent_nr','word_pos','word'])
    writer.writerows((sid,pos,words[sid,pos]) for sid,pos in sorted(words))
