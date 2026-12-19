#!/usr/bin/env python3
"""Construit data/es/chunks_es.json à partir de tools/es/source/blocs*.txt (blocs rédigés à la main,
espagnol parlé d'Espagne : pas de phrases Tatoeba, trop écrites pour apprendre à parler).
Une ligne = mot|bloc|phrase|traduction. Le bloc doit se retrouver tel quel dans la phrase.
Même format que data/chunks/chunks_nl.json. Usage : python tools/es/build_chunks_es.py"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
low = lambda s: ' ' + re.sub(r"[^\wáéíóúüñ]+", ' ', s.lower()).strip() + ' '
out, bad, n = {}, [], 0
for p in sorted((ROOT / 'tools/es/source').glob('blocs*.txt')):
    for i, line in enumerate(p.read_text(encoding='utf-8').splitlines(), 1):
        if not line.strip():
            continue
        parts = [x.strip() for x in line.split('|')]
        if len(parts) != 4:
            bad.append(f'{p.name}:{i} {line}'); continue
        w, c, ex, fr = parts
        c = c.strip('¿?¡! ')
        if low(c) not in low(ex):
            bad.append(f'{p.name}:{i} bloc absent : {c} / {ex}'); continue
        lst = out.setdefault(w, [])
        if any(k['c'] == c for k in lst):
            continue
        lst.append({'c': c, 'n': 20 - len(lst), 'ex': ex, 'fr': fr}); n += 1
if bad:
    print('\n'.join(bad))
vocab = {re.sub(r'^(el|la|los|las)\s+', '', l.split(';')[2].lower()) for l in open(ROOT / 'data/es/VOCAB_ES.csv', encoding='utf-8')}
print('mots hors vocabulaire :', [w for w in out if w not in vocab])
json.dump({'_doc': "Blocs de mots espagnols rédigés par Claude (espagnol parlé d'Espagne). Généré par tools/es/build_chunks_es.py : "
                   'ne pas modifier à la main.', 'chunks': out},
          open(ROOT / 'data/es/chunks_es.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(len(out), 'mots,', n, 'blocs')
sys.exit(1 if bad else 0)
