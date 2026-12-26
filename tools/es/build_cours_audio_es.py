#!/usr/bin/env python3
"""Cours à écouter des séances B1 / B2 : tools/es/source/cours_audio.txt -> data/es/cours_audio_es.json.

Même forme que data/modules_conv/cours_audio.json (néerlandais) ; le champ « nl » = l'espagnol.
Source, par séance : === module:séance    R: rôle A     D A: es = fr / D B: es = fr     M: es = fr ; …
  G: titre de la règle :: explication (écrite pour être DITE)     E: es = fr ; …
  Q: question :: a | *bonne | c     X: fr :: es     T: phrase ___ :: réponse :: fr
  S: phrase à dire = fr     L: phrase à écouter = fr     W: question = fr :: exemple
Usage : python tools/es/build_cours_audio_es.py
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
errs, out, cur = [], {}, None


def paire(s, where):
    p = [x.strip() for x in s.split(' = ')]
    if len(p) != 2 or not all(p):
        errs.append(f'{where} paire mal formée : {s}')
        return {'nl': s, 'fr': ''}
    return {'nl': p[0], 'fr': p[1]}


for i, l in enumerate((ROOT / 'tools/es/source/cours_audio.txt').read_text(encoding='utf-8').splitlines(), 1):
    l = l.strip()
    if not l:
        continue
    w = f'ligne {i}'
    if l.startswith('=== '):
        cur = out[l[4:].strip()] = {'roles': {'B': 'Toi'}, 'dialogue': [], 'vocab': {'mots': []}, 'regle': {}, 'exercices': []}
        continue
    code, rest = l.split(':', 1)
    rest = rest.strip()
    part = [x.strip() for x in rest.split(' :: ')]
    ex = cur['exercices']
    if code == 'R':
        cur['roles'] = {'A': rest, 'B': 'Toi'}
    elif code in ('D A', 'D B'):
        cur['dialogue'].append({'qui': code[2], **paire(rest, w)})
    elif code == 'M':
        cur['vocab']['mots'] = [paire(x, w) for x in rest.split(' ; ')]
    elif code == 'G':
        cur['regle'] = {'titre': part[0], 'explication': part[1]}
    elif code == 'E':
        cur['regle']['exemples'] = [paire(x, w) for x in rest.split(' ; ')]
    elif code == 'Q':
        ch = [x.strip() for x in part[1].split(' | ')]
        if len(ch) != 3 or sum(c[0] == '*' for c in ch) != 1:
            errs.append(f'{w} choix : {rest}')
        good = next(k for k, c in enumerate(ch) if c[0] == '*')
        # La place de la bonne réponse change d'une séance à l'autre.
        ch = [c.lstrip('*') for c in ch]
        to = len(out) % 3
        ch.insert(to, ch.pop(good))
        ex.append({'type': 'qcm', 'q': re.sub(r'\s*:$', '', part[0]), 'choices': ch, 'answer': to})
    elif code == 'X':
        ex.append({'type': 'traduire', 'fr': part[0], 'answer': part[1]})
    elif code == 'T':
        if part[0].count('___') != 1 or len(part) != 3:
            errs.append(f'{w} trou : {rest}')
        ex.append({'type': 'trou', 'phrase': part[0], 'answer': part[1], 'fr': part[2]})
    elif code == 'S':
        ex.append({'type': 'dire', **paire(rest, w)})
    elif code == 'L':
        ex.append({'type': 'ecoute', **paire(rest, w)})
    elif code == 'W':
        q = paire(part[0], w)
        ex.append({'type': 'repondre', 'question': q['nl'], 'question_fr': q['fr'], 'exemple': part[1]})
    else:
        errs.append(f'{w} code inconnu {code}')

want = [m['id'] + ':' + s['id'] for m in json.loads((ROOT / 'data/es/seances_es.json').read_text(encoding='utf-8'))['modules'] for s in m['seances']]
errs += [f'séance absente {k}' for k in want if k not in out] + [f'séance en trop {k}' for k in out if k not in want]
for k, s in out.items():
    n = (len(s['dialogue']), len(s['vocab']['mots']), len(s['regle'].get('exemples', [])), len(s['exercices']))
    if not (11 <= n[0] <= 14 and n[1] == 10 and n[2] == 4 and n[3] == 6 and s['roles'].get('A')):
        errs.append(f'{k} : compte inattendu {n}')
if errs:
    print('\n'.join(errs))
    sys.exit(f'{len(errs)} erreur(s), rien écrit')
doc = {'_doc': "Cours à écouter des séances B1 / B2 en espagnol (clé = module:séance de seances_es.json). Généré par tools/es/build_cours_audio_es.py.",
       '_source': 'redige_claude', 'seances': out}
dest = ROOT / 'data/es/cours_audio_es.json'
dest.write_text(json.dumps(doc, ensure_ascii=False, separators=(',', ':')), encoding='utf-8', newline='\n')
print(f'{len(out)} séances, {dest.stat().st_size // 1024} Ko')
