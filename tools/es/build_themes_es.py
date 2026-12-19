"""Construit data/es/THEMES_ES.csv : vocabulaire professionnel en espagnol d'Espagne (19 thèmes métier).

Sources : tools/es/source/travail_themes1.txt (dans l'ordre des THEME_*.csv néerlandais de la racine,
dont vient la traduction française) et travail_themes2.txt (« espagnol=français »).
Identifiant stable ES:<THEME>:<mot> : l'ordre des lignes est libre. Fréquence : wordfreq (Zipf).
"""
import csv, re, sys
from wordfreq import zipf_frequency
from travail_commun import R, SRC, split

themes, cur = {}, None
for name in ('travail_themes1.txt', 'travail_themes2.txt'):
    for line in open(SRC / name, encoding='utf-8'):
        line = line.strip()
        if line.startswith('## '):
            cur = themes.setdefault(line[3:], [])
        elif line and line[0] != '#':
            cur += split(line)
rows, seen = [], {}
for theme, items in themes.items():
    fr = None
    if not all('=' in x for x in items):
        with open(R / f'{theme}.csv', encoding='utf-8-sig') as f:
            fr = [r[1].strip() for r in list(csv.reader(f, delimiter=';'))[1:] if len(r) > 2]
        if len(fr) != len(items):
            sys.exit(f'{theme} : {len(items)} mots au lieu de {len(fr)}')
    for i, x in enumerate(items):
        es, sep, f = [y.strip() for y in x.partition('=')]
        f = f if sep else fr[i]
        assert es and f and ';' not in es + f, x
        key = (theme, es.lower())
        if key in seen:                       # même mot, autre sens dans ce thème : on réunit
            old = seen[key]
            if f.lower() not in old['fr'].lower():
                old['fr'] += ' / ' + f
            continue
        bare = re.sub(r'\s*\([^)]*\)', '', re.sub(r'^(el|la|los|las)\s+', '', es.lower()))
        z = zipf_frequency(bare, 'es') - (0.4 if ' ' in bare else 0)
        seen[key] = {'id': f'ES:{theme}:{es.lower()}', 'fr': f, 'es': es, 'freq': f'{max(z, 1.5):.2f}', 'theme': theme}
        rows.append(seen[key])
with open(R / 'data/es/THEMES_ES.csv', 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter=';', lineterminator='\n', quoting=csv.QUOTE_NONE, escapechar='\\')
    w.writeheader()
    w.writerows(rows)
assert len({r['id'] for r in rows}) == len(rows)
from collections import Counter
print(len(rows), dict(Counter(r['theme'] for r in rows)))
