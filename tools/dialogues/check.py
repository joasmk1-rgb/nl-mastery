"""Lit les conversations écrites à l'avance (source/*.txt), les contrôle et peut les écrire en JSON.

  python check.py [--noms FICHIER] [--json SORTIE]

Contrôles : chaque suite existe, chaque réplique est atteignable, chaque chemin finit en 10 réponses au plus,
3 cartes différentes par réplique, français partout, première réplique = celle de la situation, aucun nom
interdit. La liste des noms interdits (--noms, un par ligne) reste HORS du dépôt : elle contient les vrais.
"""
import argparse, glob, json, os, re, sys
from functools import lru_cache

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(os.path.dirname(ICI))
MAX = 10


def lire(chemin):
    sit, noeuds, cur = None, {}, None
    for no, l in enumerate(open(chemin, encoding='utf-8'), 1):
        l = l.strip()
        if not l or l.startswith('#'):
            continue
        ou = f'{os.path.basename(chemin)}:{no}'
        if l.startswith('situation:'):
            sit = l.split(':', 1)[1].strip()
        elif l.startswith('@'):
            mots = l[1:].split()
            if mots[0] in noeuds:
                sys.exit(f'{ou} : {mots[0]} existe deux fois')
            cur = noeuds[mots[0]] = {'fin': 'fin' in mots[1:], 'choix': []}
        elif l.startswith('= '):
            cur['comme'] = l[2:].strip()
        elif l.startswith('- '):
            m = re.fullmatch(r'- (.+?) \| (.+?) > (\w+)', l)
            if not m:
                sys.exit(f'{ou} : carte mal écrite : {l}')
            cur['choix'].append({'nl': m[1], 'fr': m[2], 'vers': m[3]})
        else:
            nl, sep, fr = l.partition(' | ')
            if not sep or 'nl' in cur:
                sys.exit(f'{ou} : réplique mal écrite : {l}')
            cur['nl'], cur['fr'] = nl, fr
    for n in noeuds.values():
        if 'comme' in n:
            n['choix'] = noeuds[n.pop('comme')]['choix']
    return sit, {'debut': next(iter(noeuds)), 'noeuds': noeuds}


def controler(sit, arbre, situations, noms):
    e, N = [], arbre['noeuds']
    cle = lambda s: re.sub(r'\W+', ' ', s.lower()).strip()
    if sit not in situations:
        e.append(f'situation inconnue : {sit}')
    elif situations[sit]['amorce'].strip() != N[arbre['debut']]['nl']:
        e.append('la première réplique n\'est pas celle de la situation')
    for i, n in N.items():
        if not n.get('nl') or not n.get('fr'):
            e.append(f'{i} : texte ou français manquant')
            continue
        if n['fin'] and (n['choix'] or '?' in n['nl']):
            e.append(f'{i} : une fin ne pose pas de question et n\'a pas de carte')
        if not n['fin'] and (len(n['choix']) != 3 or '?' not in n['nl']):
            e.append(f'{i} : il faut 3 cartes et une question')
        if len({cle(c['nl']) for c in n['choix']}) < len(n['choix']) or len({c['vers'] for c in n['choix']}) < len(n['choix']):
            e.append(f'{i} : deux cartes pareilles, ou deux cartes avec la même suite')
        e += [f'{i} : suite inconnue {c["vers"]}' for c in n['choix'] if c['vers'] not in N]
        e += [f'{i} : carte trop longue : {c["nl"]}' for c in n['choix'] if len(c['nl'].split()) > 16]
        tout = ' '.join([n['nl'], n['fr']] + [c[k] for c in n['choix'] for k in ('nl', 'fr')])
        e += [f'{i} : nom interdit' for m in noms if re.search(r'\b' + re.escape(m) + r'\b', tout, re.I)]
    if e:
        return e, None

    @lru_cache(None)
    def vues(i):  # (nombre de chemins, plus court, plus long)
        n = N[i]
        if n['fin']:
            return 1, 0, 0
        v = [vues(c['vers']) for c in n['choix']]
        return sum(x[0] for x in v), 1 + min(x[1] for x in v), 1 + max(x[2] for x in v)

    try:
        total, court, long = vues(arbre['debut'])
    except RecursionError:
        return ['la conversation tourne en rond'], None
    if long > MAX:
        e.append(f'un chemin demande {long} réponses (maximum {MAX})')
    atteint, pile = set(), [arbre['debut']]
    while pile:
        i = pile.pop()
        if i not in atteint:
            atteint.add(i)
            pile += [c['vers'] for c in N[i]['choix']]
    e += [f'{i} : jamais atteinte' for i in N if i not in atteint]
    cartes = len({c['nl'] for n in N.values() for c in n['choix']})
    return e, f'{len(N)} répliques, {cartes} cartes, {total} chemins, {court} à {long} réponses'


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    a = argparse.ArgumentParser()
    a.add_argument('--noms')
    a.add_argument('--json')
    a = a.parse_args()
    d = json.load(open(os.path.join(RACINE, 'data/roleplay/job_simulations.json'), encoding='utf-8'))
    situations = {s['id']: s for s in d['situations']}
    noms = [x.strip() for x in open(a.noms, encoding='utf-8') if x.strip()] if a.noms else []
    sortie, rate = {}, False
    for f in sorted(glob.glob(os.path.join(ICI, 'source', '*.txt'))):
        sit, arbre = lire(f)
        e, bilan = controler(sit, arbre, situations, noms)
        print(f'{sit} : ' + (bilan if not e else 'À CORRIGER'))
        for x in e:
            print('  -', x)
        rate |= bool(e)
        sortie[sit] = arbre
    if not noms:
        print('(aucune liste de noms interdits donnée)')
    if rate:
        sys.exit(1)
    if a.json:
        json.dump(sortie, open(a.json, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
