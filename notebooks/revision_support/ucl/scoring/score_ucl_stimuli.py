"""Score displayed UCL words from an ID-only stimulus table with pinned CPU ONNX DistilGPT-2."""
import argparse
import csv
import unicodedata
from collections import defaultdict
from pathlib import Path

import numpy as np
import onnxruntime as ort
from scipy.special import logsumexp
from tokenizers import Tokenizer
from wordfreq import zipf_frequency

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--directory', type=Path, default=root)
args = parser.parse_args()
directory = args.directory
sentences = defaultdict(dict)
with (directory/'displayed_words.tsv').open(encoding='utf-8', newline='') as handle:
    for row in csv.DictReader(handle, delimiter='\t'):
        sid, pos = int(row['sent_nr']), int(row['word_pos'])
        assert pos not in sentences[sid] and row['word'] and not any(ch.isspace() for ch in row['word'])
        sentences[sid][pos] = row['word']
tokenizer = Tokenizer.from_file(str(directory/'tokenizer.json'))
opts = ort.SessionOptions()
opts.intra_op_num_threads = 3
opts.inter_op_num_threads = 1
session = ort.InferenceSession(str(directory/'distilgpt2_int8.onnx'), opts, providers=['CPUExecutionProvider'])
bos = tokenizer.token_to_id('<|endoftext|>')
assert bos == 50256
def lexical_lookup(word):
    stripped = word
    while stripped and unicodedata.category(stripped[0]).startswith('P'): stripped = stripped[1:]
    while stripped and unicodedata.category(stripped[-1]).startswith('P'): stripped = stripped[:-1]
    return stripped.casefold()
with (directory/'predictors.tsv.partial').open('w', newline='', encoding='utf-8') as handle:
    table = csv.writer(handle, delimiter='\t', lineterminator='\n')
    table.writerow(['sent_nr','word_pos','word','surprisal','zipf_frequency','word_length','lexical_form','n_subtokens'])
    for sid, positions in sorted(sentences.items()):
        assert sorted(positions) == list(range(1,len(positions)+1))
        words = [positions[p] for p in sorted(positions)]
        groups = [tokenizer.encode((' ' if j else '') + w, add_special_tokens=False).ids for j,w in enumerate(words)]
        assert all(groups) and sum(groups,[]) == tokenizer.encode(' '.join(words),add_special_tokens=False).ids
        prefix = [bos]
        for pos,(word,tokens) in enumerate(zip(words,groups),1):
            word_surprisal = 0.
            for token in tokens:
                ids = np.asarray([prefix], dtype=np.int64)
                logits = session.run(['logits'], {'input_ids':ids,'attention_mask':np.ones_like(ids)})[0][0,-1].astype(np.float64)
                word_surprisal += float(logsumexp(logits)-logits[token])
                prefix.append(token)
            assert np.isfinite(word_surprisal) and word_surprisal >= 0
            form = lexical_lookup(word)
            zipf = zipf_frequency(form, 'en', wordlist='best') if form else 0.
            table.writerow([sid,pos,word,format(word_surprisal,'.12g'),format(zipf,'.4f'),len(form),form,len(tokens)])
        if sid % 50 == 0: print('scored sentence',sid,flush=True)
(directory/'predictors.tsv.partial').replace(directory/'predictors.tsv')
