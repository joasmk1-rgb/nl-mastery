# Leçons « comme un prof » en espagnol. Même format et mêmes contrôles que build.py (néerlandais).
# Sources à éditer : es/verbes.txt, es/mots_a1.txt, es/mots_a2.txt, es/mots_b.txt. Sortie : data/es/lecons_es.json
# Après un changement : LANG_DATA_V.es dans js/lang.js. Lancer d'abord tools/es/build_cours_audio_es.py.
# Usage : python tools/lecons/build_es.py [--noms liste.txt] [--voir]
import json, os, re, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.join(ROOT, 'tools', 'lecons', 'es')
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
        if l[0] in '>?#' and '*' in l:
            errs.append(f'{where} étoile dans un exemple : {l}')
        if l[0] not in '>?#' and re.search(r'[¿¡ñ]', re.sub(r'\*[^*]+\*', '', l)):
            errs.append(f'{where} espagnol lu par la voix française : {l}')
        out[key].append(l)
    return out


verbes = parse('verbes.txt')
paires = {k: verbes.pop(k) for k in [k for k in verbes if '+' in k]}
for k in paires:
    errs += [f'paire {k} : pas de leçon pour {x}' for x in k.split('+') if x not in verbes]
mots = {}
for f in ('mots_a1.txt', 'mots_a2.txt', 'mots_b.txt'):
    for k, v in parse(f).items():
        if k in mots:
            errs.append(f'{f} clé en double {k}')
        mots[k] = v

# Chaque question doit avoir été entendue dans la leçon (sauf dans les paires).
for src, least in ((verbes, 3), (mots, 2)):
    for k, ls in src.items():
        seen = {norm(l[2:].split(' | ')[0]) for l in ls if l[0] == '>'}
        for l in ls:
            if l[0] == '?' and norm(l[2:].split(' | ')[1]) not in seen:
                errs.append(f'{k} : question jamais entendue : {l}')
        if sum(l[0] == '?' for l in ls) < least:
            errs.append(f'{k} : moins de {least} questions')

# Tous les mots de chaque étape doivent être dans sa leçon.
bare = lambda s: re.sub(r'^(el|la|los|las|un|una) ', '', re.sub(r'\s*\([^)]*\)', '', norm(s))).strip(' ¿?¡!.')
want, soft = {}, []
modules = load('data/es/modules_es.json')['modules']
for m in modules:
    for e in m['etapes']:
        want[m['id'] + ':' + e['id']] = e['vocab']
audio = load('data/es/cours_audio_es.json')['seances']
for k, s in audio.items():
    want[k] = s['vocab']
for k, v in want.items():
    if k not in mots:
        errs.append(f'pas de leçon pour {k}')
        continue
    text = norm(' '.join(mots[k])).replace('*', '')
    for w in v['mots']:
        for x in [x.strip() for x in re.split(r'\.\.\.|…', bare(w['nl'])) if x.strip()]:
            if not re.search(r'(?<!\w)' + re.escape(x) + r'(?!\w)', text):
                errs.append(f"{k} : mot absent {w['nl']}")
    soft += [f'{k}:{x}' for x in (v.get('verbes') or []) if bare(x) not in text]
errs += [f'leçon sans étape : {k}' for k in mots if k not in want]

# Phrases réelles du projet pour les verbes sans leçon écrite (au plus 3 par verbe).
conj = load('data/es/conjugation_es.json')
pool, vus = [], set()


def add(nl, fr):
    if nl and fr and 3 <= len(nl.split()) <= 11 and norm(nl) not in vus and not re.search(r'[\[\]{}_…*/|]|\.\.\.', nl + fr):
        vus.add(norm(nl))
        pool.append((nl.strip(), fr.strip()))


for src in (mots, verbes):
    for ls in src.values():
        for l in ls:
            if l[0] == '>':
                add(*l[2:].split(' | '))
for e in [e for m in modules for e in m['etapes']] + list(audio.values()):
    for x in e.get('dialogue', []) + e.get('regle', {}).get('exemples', []) + e['vocab'].get('phrases', []):
        add(x.get('nl'), x.get('fr'))

names = {v['infinitief'] for v in conj}
REFL = {'me', 'te', 'se', 'nos', 'os'}
DET = set('el la los las un una unos unas mi mis tu tus su sus este esta ese esa otro otra de del al en con sin por mucho mucha poco poca buen buena cada qué muy lo le hay'.split())
# Formes qui sont aussi un nom, un adjectif ou un petit mot : jamais prises pour le verbe.
NOMS = set('como para nada entre cuenta sobre cerca trabajo cocina ducha compra cambio cena desayuno comida bebida vino casa caso parte pinta regalo uso saco falta toca'
           ' visita mejora reserva firma pesa busca paso descuento encuentro marca duda gracias seguro cansado ocupado sentido parecido junto juntos libre limpia limpio seco sola solo'
           ' llamada salida entrada llegada vuelta vista pedido hecho puesto roto bajo baja cerrado abierto incluido adelante sucio lleno perdido helada helado plancha listo forma informe'
           ' corte cargo anuncio aviso medida cola pica lava gusto recuerdo salto nado crea creo dirección suelo'.split())
OK = {('comer', 'como'), ('creer', 'creo'), ('buscar', 'busca'), ('buscar', 'busco'), ('tocar', 'toca'), ('faltar', 'falta')}
toks = lambda s: re.findall(r"[a-zà-ÿñ]+", norm(s))
strip = lambda f: re.sub(r'^(me|te|se|nos|os) ', '', f)
TENSES = ('present', 'perfectum', 'imperfectum', 'imperfecto', 'futur', 'condicional', 'subjuntivo')
# Formes trouvées à tort (« buenas tardes » n'est pas tardar), verbe par verbe.
PAS = {'ganar': 'ganas', 'valer': 'vale', 'pesar': 'pesar', 'partir': 'partes', 'unir': 'una uno unas unos', 'freír': 'frío fríe', 'cortar': 'corto', 'lograr': 'logro',
       'tardar': 'tardes tarde', 'coser': 'cosas', 'calentar': 'caliente', 'secar': 'seca', 'firmar': 'firme', 'conocerse': 'conocerte'}
phrases = {}
for v in conj:
    inf, refl = v['infinitief'], v['pronominal']
    if inf in verbes:
        continue
    base = inf[:-2] if refl else inf
    singles = {strip(f) for t in TENSES if t != 'perfectum' for f in v[t].values()} | {v['gerundio'], base}
    full = {f for t in TENSES for f in v[t].values()}
    got = []
    for nl, fr in pool:
        t = toks(nl)
        ok = False
        if refl and re.search(rf'\b{base}(me|te|se|nos|os)\b', ' '.join(t)) and not set(t) & set(PAS.get(inf, '').split()):
            ok = True
        for i, w in enumerate(t):
            prev = t[i - 1] if i else ''
            if w in PAS.get(inf, '').split() or (inf == 'costar' and t[i + 1:i + 2] == ['arriba']):
                continue
            if w in singles and (w not in NOMS or (inf, w) in OK):
                if refl:
                    ok = ok or f'{prev} {w}' in full  # « te llamo » n'est pas llamarse
                else:
                    ok = ok or (prev not in DET and not (prev in REFL and inf + 'se' in names))
            if w == v['participePasse'] and prev in ('he', 'has', 'ha', 'hemos', 'habéis', 'han', 'había', 'habíamos', 'haber', 'habría', 'habido'):
                p2 = t[i - 2] if i > 1 else ''
                ok = ok or ((f'{p2} {prev} {w}' in full or t[max(0, i - 3):i - 1] == ['se', 'me']) if refl else not (p2 in REFL and inf + 'se' in names))
        if ok:
            got.append([nl, fr])
    got.sort(key=lambda g: len(re.findall(r'[.!?;]', g[0])))  # une seule phrase de préférence
    if got:
        phrases[inf] = got[:3]

if '--noms' in sys.argv:
    noms = [n.strip() for n in open(sys.argv[sys.argv.index('--noms') + 1], encoding='utf-8') if n.strip() and not n.startswith('#')]
    tout = json.dumps([verbes, paires, mots, phrases, audio], ensure_ascii=False).lower()
    errs += [f'NOM INTERDIT : {n}' for n in noms if re.search(r'(?<!\w)' + re.escape(n.lower()) + r'(?!\w)', tout)]

if errs:
    print('\n'.join(errs))
    sys.exit(f'{len(errs)} erreur(s), rien écrit')
dest = os.path.join(ROOT, 'data', 'es', 'lecons_es.json')
json.dump({'verbes': verbes, 'paires': paires, 'mots': mots, 'phrases': phrases}, open(dest, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':'))
print(f'{len(verbes)} verbes, {len(paires)} paires, {len(mots)} étapes, phrases pour {len(phrases)} autres verbes, {os.path.getsize(dest) // 1024} Ko')
print('verbes de module absents de leur leçon :', ', '.join(soft) or 'aucun')
if '--voir' in sys.argv:
    for v in conj:
        if v['infinitief'] in phrases:
            print(v['infinitief'], '|', ' ## '.join(g[0] for g in phrases[v['infinitief']]))
