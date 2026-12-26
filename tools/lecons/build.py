# Leçons « comme un prof » : verbes à fond (Conjugaison) et mots des modules.
# Sources à éditer : verbes.txt, adjectifs.txt, mots_a1.txt, mots_a2.txt, mots_b.txt. Sortie : data/curriculum/lecons.json
#   == clé            verbe (zijn), paire de verbes (doen+maken) ou étape de module (premier_contact:travail)
#   # titre           nouvelle partie
#   > nl | fr         phrase d'exemple
#   ? fr | nl         « à toi » : la question, un blanc, la réponse
#   autre ligne       le prof parle en français ; *mot* = dit en néerlandais
# Dans adjectifs.txt seulement (paires de contraires, groot+klein), pour les exercices d'après la leçon :
#   : a/variante a+e = fr | b b+e = fr             les deux formes de chaque adjectif (variantes acceptées à l'oral)
#   ~ de auto | fr avec a | fr avec b              le nom à décrire (« een grote auto » → « een kleine auto »)
#   @ indice | fr | 2e indice | fr | de x = le x | …   de quoi je parle ? La première des quatre réponses est la bonne
# Usage : python tools/lecons/build.py [--noms liste.txt] [--voir]
import csv, glob, json, os, re, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.join(ROOT, 'tools', 'lecons')
load = lambda p: json.load(open(os.path.join(ROOT, p), encoding='utf-8'))
norm = lambda s: re.sub(r'\s+', ' ', unicodedata.normalize('NFC', s).lower().replace('’', "'")).strip()
errs = []


def parse(name):
    out, key = {}, None
    for i, l in enumerate(open(os.path.join(HERE, name), encoding='utf-8'), 1):
        l = l.strip()
        if not l:
            continue
        where = f'{name}:{i}'
        if l.startswith('== '):
            key = l[3:].strip()
            if key in out:
                errs.append(f'{where} clé en double {key}')
            out[key] = []
            continue
        if l[0] in '>?' and (l[1:2] != ' ' or l.count(' | ') != 1 or not all(x.strip() for x in l[2:].split(' | '))):
            errs.append(f'{where} ligne mal formée : {l}')
        if l[0] not in '>?#' and l.count('*') % 2:
            errs.append(f'{where} étoile seule : {l}')
        if l[0] in '>?#:~@' and '*' in l:
            errs.append(f'{where} étoile dans un exemple : {l}')
        out[key].append(l)
    return out


verbes = parse('verbes.txt')
adjectifs = parse('adjectifs.txt')
paires = {k: verbes.pop(k) for k in [k for k in verbes if '+' in k]}
mots = {}
for f in ('mots_a1.txt', 'mots_a2.txt', 'mots_b.txt'):
    for k, v in parse(f).items():
        if k in mots:
            errs.append(f'{f} clé en double {k}')
        mots[k] = v

# Chaque question d'un verbe doit avoir été entendue dans la leçon (sauf dans les paires).
for k, ls in [*verbes.items(), *adjectifs.items()]:
    seen = {norm(l[2:].split(' | ')[0]) for l in ls if l[0] == '>'}
    for l in ls:
        if l[0] == '?' and norm(l[2:].split(' | ')[1]) not in seen:
            errs.append(f'{k} : question jamais entendue : {l}')
    if sum(l[0] == '?' for l in ls) < 3:
        errs.append(f'{k} : moins de 3 questions')

# Adjectifs : lignes d'exercice bien formées, articles vérifiés dans le vocabulaire, bonnes réponses distinctes.
genre = {}
for r in csv.DictReader(open(os.path.join(ROOT, 'NOMS_NL.csv'), encoding='utf-8-sig'), delimiter=';'):
    art, _, nom = r['nl'].partition(' ')
    genre.setdefault(nom, set()).add(art)
for k, ls in adjectifs.items():
    a, b = k.split('+')
    of = lambda c: [l[2:].split(' | ') for l in ls if l[0] == c]
    f = [[x.split('/') for x in side.split(' = ')[0].split(' ')] for side in (of(':')[0] if of(':') else [])]
    if len(of(':')) != 1 or len(f) != 2 or any(x.count(' = ') != 1 for x in of(':')[0]) or any(len(x) != 2 for x in f) or f[0][0][0] != a or f[1][0][0] != b:
        errs.append(f'{k} : ligne des formes mal formée')
        continue
    if len(of('~')) < 2 or len(of('@')) < 2:
        errs.append(f'{k} : il faut deux noms (~) et deux devinettes (@)')
    if {x[0].split(' ')[0] for x in of('~')} != {'de', 'het'}:
        errs.append(f'{k} : un nom en de et un nom en het (~)')
    for x in of('~') + [[c.split(' = ')[0], 1, 1] for q in of('@') for c in q[4:]]:
        art, _, nom = x[0].partition(' ')
        if len(x) != 3 or (art in ('de', 'het') and genre.get(nom) and art not in genre[nom]):
            errs.append(f'{k} : article ou ligne à revoir : {x}')
    for q in of('@'):
        c = [y.split(' = ') for y in q[4:]]
        if len(q) != 8 or any(len(y) != 2 for y in c) or len({y[0] for y in c}) != 4:
            errs.append(f'{k} : devinette mal formée : {q}')
    dit = norm(' '.join(l for l in ls if l[0] == '>'))
    for x in [a, b]:
        if not re.search(rf'\b{x}\b', dit):
            errs.append(f'{k} : {x} jamais dit dans un exemple')

# Tous les mots de chaque étape doivent être dans sa leçon.
bare = lambda s: re.sub(r'^(de|het|een) ', '', norm(s)).strip(' !?.')
want, soft = {}, []
for p in sorted(glob.glob(os.path.join(ROOT, 'data/modules_rp/*.json'))):
    m = json.load(open(p, encoding='utf-8'))
    for e in m['etapes']:
        want[m['id'] + ':' + e['id']] = e['vocab']
for k, s in load('data/modules_conv/cours_audio.json')['seances'].items():
    want[k] = s['vocab']
for k, v in want.items():
    if k not in mots:
        errs.append(f'pas de leçon pour {k}')
        continue
    text = norm(' '.join(mots[k])).replace('*', '')
    for w in v['mots']:
        parts = [x.strip() for x in re.split(r'\.\.\.|…', bare(w['nl'])) if x.strip()]
        if not all(x in text for x in parts):
            errs.append(f"{k} : mot absent {w['nl']}")
    soft += [f'{k}:{x}' for x in (v.get('verbes') or []) if bare(x).replace('zich ', '') not in text]
errs += [f'leçon sans étape : {k}' for k in mots if k not in want]

# Phrases réelles du projet pour les verbes sans leçon écrite (au plus 3 par verbe).
conj = load('data/curriculum/conjugation.json')
conj = conj if isinstance(conj, list) else list(conj.values())
pool, vus = [], set()


def add(nl, fr):
    if nl and fr and 3 <= len(nl.split()) <= 11 and norm(nl) not in vus and not re.search(r'[\[\]{}_…*/]|\.\.\.', nl + fr):
        vus.add(norm(nl))
        pool.append((nl.strip(), fr.strip()))


for src in (mots, verbes):
    for ls in src.values():
        for l in ls:
            if l[0] == '>':
                add(*l[2:].split(' | '))
for p in sorted(glob.glob(os.path.join(ROOT, 'data/modules_rp/*.json'))):
    for e in json.load(open(p, encoding='utf-8'))['etapes']:
        for x in e.get('dialogue', []) + e.get('regle', {}).get('exemples', []) + e['vocab'].get('phrases', []):
            add(x.get('nl'), x.get('fr'))

PRON = 'ik|je|jij|hij|ze|zij|we|wij|u|jullie|het|er'
AUX = {'heb', 'hebt', 'heeft', 'hebben', 'ben', 'bent', 'is', 'zijn', 'had', 'hadden', 'was', 'waren', 'wordt', 'worden'}
MOD = {'kan', 'kunt', 'kunnen', 'moet', 'moeten', 'wil', 'wilt', 'willen', 'mag', 'mogen', 'zal', 'zullen', 'ga', 'gaat', 'gaan', 'zou', 'kom', 'komt', 'te', 'laat', 'laten'}
toks = lambda s: re.findall(r"[a-zà-ÿ']+", norm(s))
names = {v['infinitief'] for v in conj}
parts_of = {}
for v in conj:
    ik = v['present']['ik'].split()
    if len(ik) == 2 and v['infinitief'].startswith(ik[1]):
        parts_of.setdefault(v['infinitief'][len(ik[1]):], set()).add(ik[1])
PARTS = set().union(*parts_of.values()) | {'terug', 'mee', 'weg', 'los', 'vast', 'open', 'dicht'}
PAS = {'zakken', 'menen', 'omgaan', 'aanmelden'}  # trouvés à tort (de zak, la ville de Menen…)
phrases = {}
for v in conj:
    inf = v['infinitief']
    if inf in verbes or ' ' in inf or inf in PAS:
        continue
    fin = [v['present'][p].split() for p in ('ik', 'jij', 'hij', 'wij')] + [v['preteritum'].split()]
    sep = len(fin[0]) == 2 and inf.startswith(fin[0][1])
    got = []
    for nl, fr in pool:
        t = toks(nl)
        s = ' '.join(t)
        ok = False
        for f in fin:
            pr = PRON if f[0] != fin[0][0] else 'ik|je|jij'  # « het werk », « de vraag » ne sont pas des verbes
            if re.search(rf'\b({pr}) {re.escape(f[0])}\b|\b{re.escape(f[0])} ({pr})\b', s):
                rest = t[t.index(f[0]) + 1:]
                ok = ok or ((len(f) == 2 and re.search(rf'\b{f[1]}($|[.,!?;]| en )', norm(nl)) is not None) if sep else not (set(rest) & PARTS))
        pp = v['participePasse']
        ok = ok or (pp in t and pp != inf and pp not in [f[0] for f in fin] and bool(set(t) & AUX))
        ok = ok or (t[-1] == inf and bool(set(t) & MOD))
        if ok:
            got.append([nl, fr])
    got = [g for g in got if norm(g[0]) != norm(v.get('exempleNl') or '')]
    got.sort(key=lambda g: len(re.findall(r'[.!?;]', g[0])))  # une seule phrase de préférence
    if got:
        phrases[inf] = got[:3]

if '--noms' in sys.argv:
    noms = [n.strip() for n in open(sys.argv[sys.argv.index('--noms') + 1], encoding='utf-8') if n.strip() and not n.startswith('#')]
    tout = json.dumps([verbes, paires, adjectifs, mots, phrases], ensure_ascii=False).lower()
    errs += [f'NOM INTERDIT : {n}' for n in noms if re.search(r'(?<!\w)' + re.escape(n.lower()) + r'(?!\w)', tout)]

if errs:
    print('\n'.join(errs))
    sys.exit(f'{len(errs)} erreur(s), rien écrit')
out = {'verbes': verbes, 'paires': paires, 'adjectifs': adjectifs, 'mots': mots, 'phrases': phrases}
dest = os.path.join(ROOT, 'data', 'curriculum', 'lecons.json')
json.dump(out, open(dest, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':'))
print(f'{len(verbes)} verbes, {len(paires)} paires, {len(adjectifs)} paires d\'adjectifs, {len(mots)} étapes, phrases pour {len(phrases)} autres verbes, {os.path.getsize(dest) // 1024} Ko')
print('verbes de module absents de leur leçon :', ', '.join(soft) or 'aucun')
if '--voir' in sys.argv:
    for v in sorted(conj, key=lambda v: -(v.get('freq') or 0)):
        if v['infinitief'] in phrases:
            print(v['infinitief'], '|', ' ## '.join(g[0] + ' = ' + g[1] for g in phrases[v['infinitief']]))
