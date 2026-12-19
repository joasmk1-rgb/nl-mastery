"""Construit data/es/situations_es.json (même format que data/roleplay/situations_library.json).

Sources : tools/es/source/situations1.txt et situations2.txt, rédigées à la main (vie courante en
Espagne). Les erreurs de format arrêtent le script ; les verbes absents de conjugation_es.json et les
mots absents du vocabulaire sont signalés (ils marchent quand même, sans fiche de conjugaison).
"""
import csv, json, pathlib, sys
R = pathlib.Path(__file__).resolve().parents[2]
conj = {v['infinitief'] for v in json.load(open(R / 'data/es/conjugation_es.json', encoding='utf-8'))}
voc = {r['es'].lower() for r in csv.DictReader(open(R / 'data/es/VOCAB_ES.csv', encoding='utf-8-sig'), delimiter=';')}
FAM = {'demarches': '🏛️ Démarches', 'logement': '🏠 Logement', 'sante': '🩺 Santé et urgences', 'courses': '🛒 Courses et services',
       'sorties': '🍽️ Sorties', 'social': '🤝 Vie sociale', 'telephone': '☎️ Au téléphone', 'transport': '🚆 Transports'}
out, cur, noverb, noword = [], None, {}, 0
def pairs(t):
    res = []
    for x in t.split(' ; '):
        a, sep, b = x.partition(' = ')
        if not sep or not a.strip() or not b.strip(): sys.exit(f'Paire illisible dans {cur["id"]} : {x}')
        res.append({'nl': a.strip(), 'fr': b.strip()})
    return res
for f in ('situations1.txt', 'situations2.txt'):
    for line in open(R / 'tools/es/source' / f, encoding='utf-8'):
        line = line.strip()
        if not line: continue
        if line.startswith('# '):
            i, fam, label = [x.strip() for x in line[2:].split(' | ')]
            assert fam in FAM, fam
            cur = {'id': 'es_' + i, 'theme': 'quotidien', 'famille': fam, 'label': label, '_source': 'redige_claude', 'kit': {}}
            out.append(cur); continue
        k, v = line[0], line[3:]
        if k == 'C': cur['contexte'] = v
        elif k == 'R': cur['role'] = v
        elif k == 'W': cur['welcome'] = v
        elif k == 'V':
            cur['kit']['verbes'] = [x.strip() for x in v.split(',')]
            for x in cur['kit']['verbes']:
                if x not in conj: noverb.setdefault(x, []).append('' if x in voc else 'HORS VOCABULAIRE')
        elif k == 'M':
            cur['kit']['mots'] = pairs(v); noword += sum(m['nl'].lower() not in voc for m in cur['kit']['mots'])
        elif k == 'P': cur['kit']['phrases'] = pairs(v)
        else: sys.exit('Ligne inconnue : ' + line)
for s in out:
    for k in ('contexte', 'role', 'welcome'): assert s.get(k), (s['id'], k)
    assert s['kit'].get('verbes') and s['kit'].get('mots') and s['kit'].get('phrases'), s['id']
assert len({s['id'] for s in out}) == len(out)
doc = {'_doc': "Situations de la vie courante en Espagne, rédigées par Claude (décembre 2026). Construit par tools/es/build_situations_es.py : ne pas éditer à la main. Le champ « nl » contient la langue étudiée (espagnol).",
       'themes': {'quotidien': '🏠 Vie courante en Espagne'}, 'familles': FAM, 'situations': out}
json.dump(doc, open(R / 'data/es/situations_es.json', 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print(len(out), 'situations ;', noword, 'mots de kit absents du vocabulaire')
print('Verbes sans conjugaison :', {k: v for k, v in noverb.items()})
