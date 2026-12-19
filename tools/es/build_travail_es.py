"""Construit data/es/travail_es.json : tout l'onglet Travail en espagnol d'Espagne.

Structure et textes français : fichiers néerlandais de data/roleplay (job_simulations, job_playbooks,
prep_kits, question_banks). Espagnol : tools/es/source/travail_*.txt, rédigés par Claude. Le champ « nl »
contient la langue étudiée, comme partout. « Mon vrai poste » (role reel, préfixe apr_) n'est pas repris.
Le script s'arrête si un identifiant ou un nombre d'éléments ne correspond pas, et signale le néerlandais restant.
"""
import json, re, sys
from travail_commun import R, blocks, load, pairs, split

POSTES = {
    'logistiek bediende / dispatcher': 'administrativo de logística / dispatcher',
    'logistiek bediende': 'administrativo de logística', 'junior business analist': 'analista de negocio júnior',
    'magazijnmedewerker / voorraadbeheerder': 'mozo de almacén / responsable de stock', 'receptionist / onthaalmedewerker': 'recepcionista',
    'transport planner / dispatcher': 'planificador de transporte / dispatcher', 'PMO-medewerker': 'asistente de PMO',
    'IT-supportmedewerker': 'técnico de soporte informático', 'administratief bediende / order entry': 'administrativo / introducción de pedidos',
    'administratief medewerker productie': 'administrativo de producción', 'bibliotheekmedewerker': 'auxiliar de biblioteca',
    'junior SAP-consultant': 'consultor SAP júnior', 'junior consultant': 'consultor júnior', 'junior data analist': 'analista de datos júnior',
    'junior functioneel consultant': 'consultor funcional júnior', 'junior projectmanager': 'jefe de proyecto júnior',
    'logistiek medewerker (retail mode, e-commerce)': 'operario de logística (moda, comercio electrónico)',
    'logistiek medewerker / goederenontvangst': 'operario de logística / recepción de mercancías'
}
# Textes français des fiches à changer pour l'Espagne : (id, rubrique, numéro) → texte.
FICHES_FR = {
    ('bib_inscription', 'a_eviter', 0): 'Parler vite ou en jargon (« plazo de préstamo », « sanción ») sans expliquer.',
    ('bib_inscription', 'a_eviter', 1): "Passer à une autre langue sans demander s'il préfère : beaucoup veulent pratiquer l'espagnol.",
    ('bib_retard_amende', 'a_eviter', 0): "Annuler la sanction de ta propre initiative si ce n'est pas prévu.",
    ('bib_retard_amende', 'titre', 0): 'Un lecteur conteste une sanction de retard',
}
# Remplacements dans tous les textes français repris (contextes, fiches, libellés).
FR = [(re.compile(a), b) for a, b in [
    (r'\bpakbon\b', 'albarán'), (r'\bleveringsbon\b', 'albarán'), (r'\bbestelbon\b', 'orden de pedido'), (r'\bdraaitabel\b', 'tabla dinámica'),
    (r'VERT\.ZOEKEN', 'BUSCARV'), (r'Entrepôt frigorifique / logistiek bediende', 'Entrepôt frigorifique'), (r'Administratief medewerker', 'Employé administratif'),
    (r'\bproductie, aankoop, onthaal\b', 'production, achats, accueil'), (r'\bnéerlandais\b', 'espagnol'),
]]
def fr(t):
    for a, b in FR: t = a.sub(b, t)
    return t

sim, books = load('data/roleplay/job_simulations.json'), load('data/roleplay/job_playbooks.json')['fiches']
kits, banks = load('data/roleplay/prep_kits.json'), load('data/roleplay/question_banks.json')['scenarios']
conj = {v['infinitief'] for v in load('data/es/conjugation_es.json')}

# ----- Situations et fiches réflexes -----
src = {}
for n in (1, 2, 3):
    for i, lines in blocks(f'travail_situations{n}.txt'):
        assert i not in src, i
        src[i] = lines
situations, fiches = [], {}
for s in sim['situations']:
    if s.get('role') == 'reel': continue
    lines = src.pop(s['id'])
    d = {l[0]: l[3:] for l in lines if l[1:3] == ': '}
    phrases = [l[2:].strip() for l in lines if l.startswith('- ')]
    out = {k: s[k] for k in ('id', 'role', 'metier') if k in s}
    if s['poste'] not in POSTES: sys.exit('Poste sans traduction : ' + s['poste'])
    out.update({'poste': POSTES[s['poste']], 'canal': s['canal'], 'type': s['type'], 'niveau': 'B1', 'contexte': d.get('C') or fr(s['contexte']),
                'amorce': d['A'], 'vocabulaire_cible': split(d['V'], ';'), '_source': 'redige_claude'})
    if s.get('entreprise'): out['entreprise'] = s['entreprise']
    situations.append(out)
    f = books.get(s['id'])
    if not f:
        if phrases: sys.exit('Phrases sans fiche : ' + s['id'])
        continue
    k, etapes = 0, []
    for n, e in enumerate(f['etapes']):
        x = {'fr': FICHES_FR.get((s['id'], 'etapes', n)) or fr(e['fr'])}
        if e.get('phrase'): x['phrase'] = phrases[k]; k += 1
        etapes.append(x)
    if k != len(phrases): sys.exit(f'{s["id"]} : {len(phrases)} phrases au lieu de {k}')
    fiches[s['id']] = {'titre': d.get('T') or FICHES_FR.get((s['id'], 'titre', 0)) or fr(f['titre']), 'etapes': etapes,
                       'a_eviter': [FICHES_FR.get((s['id'], 'a_eviter', n)) or fr(x) for n, x in enumerate(f.get('a_eviter') or [])]}
if src: sys.exit('Situations inconnues : ' + ', '.join(src))
ids = {s['id'] for s in situations}
journees = [{**j, 'label': fr(j['label'])} for j in sim['journees'] if all(i in ids for i in j['sequence'])]

# ----- Kits de préparation -----
themes, noverb = {}, set()
for t, lines in blocks('travail_kits.txt'):
    o, d = kits['themes'][t], {l[0]: l[3:] for l in lines}
    themes[t] = {'label': fr(o['label']), 'verbes': split(d['V'], ','), 'mots': pairs(d['M'], o['mots'], t + ' M'), 'phrases': pairs(d['P'], o['phrases'], t + ' P')}
    for x in themes[t]['mots'] + themes[t]['phrases']: x['fr'] = fr(x['fr'])
    noverb |= {v for v in themes[t]['verbes'] if v not in conj}
keep = lambda m: {k: v for k, v in m.items() if all(t in themes for t in v)}
scen = {k: v for k, v in keep(kits['scenarios']).items() if k.startswith('bank:')}

# ----- Banques de questions (Je suis candidat) -----
TYPES = ['accroche', 'verif_cv', 'clarification_poste', 'technique', 'motivation', 'vision_carriere', 'objections', 'perso', 'dispo', 'cloture']
bsrc = {h.split(' | ')[0]: (h.split(' | '), lines) for h, lines in blocks('travail_banques.txt')}
banques = []
for b in banks:
    (i, label, poste), lines = bsrc[b['id']]
    d = dict(l.split(': ', 1) for l in lines)
    x = {'id': i, 'label': label, 'poste': poste, 'contexte': d['C'], 'niveau': b['niveau'] if b['niveau'].startswith('B') else 'B1', 'langue': 'es',
         '_source': 'redige_claude', 'welcome': d['W'], 'questions': {t: split(d[t]) for t in TYPES if t in d}}
    if b.get('metier'): x['metier'] = b['metier']
    if 'VOC' in d: x['vocabulaire'] = split(d['VOC'])
    if 'BEQ' in d: x['bequilles'] = split(d['BEQ'])
    if 'TIR' in d: x['tirage'] = dict(zip(('min', 'max'), map(int, d['TIR'].split(','))))
    if 'FAC' in d: x['difficultes'] = {'facile': d['FAC'], 'moyen': d['MOY'], 'difficile': d['DIF']}
    if 'CRIT' in d: x['criteres'] = split(d['CRIT'])
    if 'ERR' in d: x['erreurs_frequentes'] = [dict(zip(('faux', 'correct'), [y.strip() for y in e.split('=>')])) for e in split(d['ERR'])]
    banques.append(x)

# ----- Entretiens complets (Rejouer, Traduction guidée) -----
dialogues = []
for h, lines in blocks('travail_entretiens.txt'):
    i, label, wpm = h.split(' | ')
    cur = {'id': i, 'label': label, 'contexte': '', '_source': "Transposition en espagnol par Claude d'un entretien anonymisé (ce n'est pas une transcription).", 'wpm': int(wpm), 'turns': []}
    for l in lines:
        if l.startswith('C: '): cur['contexte'] = l[3:]
        elif l[0] == '[':
            who, _, text = l[1:].partition('] ')
            cur['turns'].append({'speaker': who, 'nl_original': text})
        else: cur['turns'][-1][{'F': 'fr_cue', 'R': 'candidate_reply', 'I': 'suggestion_fr'}[l[0]]] = l[3:]
    for n, t in enumerate(cur['turns']):
        if set(t) != {'speaker', 'nl_original', 'fr_cue', 'candidate_reply', 'suggestion_fr'}: sys.exit(f'{i}, réplique {n + 1} incomplète : {t}')
    dialogues.append(cur)

# ----- Au boulot, en vrai : scènes et mails -----
scenes, mails = [], []
for h, lines in blocks('travail_scenes.txt'):
    lines = [l for l in lines]
    i, titre = h.split(' | ')
    sc, in_mail = {'id': i, 'titre': titre, 'contexte': '', 'roles': {}, 'lignes': []}, None
    for l in lines:
        if l.startswith('& '):
            m = [x.strip() for x in l[2:].split(' | ')]
            in_mail = dict(zip(('id', 'cat', 'de', 'a', 'sujet_nl', 'sujet_fr'), m)); mails.append(in_mail)
            if len(m) != 6: sys.exit('Mail illisible : ' + l)
        elif in_mail is not None:
            k, _, v = l.partition(': '); in_mail[{'N': 'nl', 'F': 'fr', 'RN': 'reponse_nl', 'RF': 'reponse_fr'}[k]] = v.replace('\\n', '\n')
        elif l.startswith('C: '): sc['contexte'] = l[3:]
        elif re.match(r'[A-D] = ', l): sc['roles'][l[0]] = l[4:]
        else:
            es, _, f = l[3:].partition(' || ')
            if l[1:3] != '> ' or not f: sys.exit('Réplique illisible : ' + l)
            sc['lignes'].append({'qui': l[0], 'nl': es, 'fr': f})
    scenes.append(sc)
cats = load('data/roleplay/work_audio.json')['categories_mails']
for m in mails:
    assert m['cat'] in cats and m.get('nl') and m.get('fr') and (m['de'] == 'jij' or m.get('reponse_nl')), m

doc = {'_doc': "Travail en espagnol d'Espagne (décembre 2026). Construit par tools/es/build_travail_es.py : ne pas éditer à la main. Le champ « nl » contient la langue étudiée.",
       'situations': situations, 'journees': journees, 'fiches': fiches, 'kits': {'themes': themes, 'scenarios': scen, 'situations': keep(kits['situations'])},
       'banques': banques, 'dialogues': dialogues, 'boulot': {'categories_mails': cats, 'scenes': scenes, 'mails': mails}}
json.dump(doc, open(R / 'data/es/travail_es.json', 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print(len(situations), 'situations,', len(journees), 'journées,', len(fiches), 'fiches,', len(themes), 'kits,', len(banques), 'banques,', len(dialogues), 'entretiens,', len(scenes), 'scènes,', len(mails), 'mails')
print('Verbes de kit sans conjugaison :', sorted(noverb))

# ----- Néerlandais (ou Belgique) restant -----
NL = re.compile(r"\b(de|het|een) (klant|leverancier|planning|bestelling|voorraad|afspraak)\b|\b(ik|jij|niet|voor|wij|hoe|wat|waarom|bediende|medewerker|magazijn|voorraad|bestel\w*|lever\w*|goede\w*|dag|maar|zijn|heb|kan|ook|uit|bij|naar|belg\w*|flam\w*|flandre|néerl\w*|nederl\w*|uitstel|artikel\w*|knip\w*|lakk\w*|zag\w*|op|al)\b", re.I)
def scan(o, path=''):
    if isinstance(o, dict):
        for k, v in o.items():
            if k not in ('id', 'cat', '_source', '_doc', 'metier', 'canal', 'type', 'de', 'a'): scan(v, path + '/' + str(o.get('id') or '') + '.' + k)
    elif isinstance(o, list):
        for n, v in enumerate(o): scan(v, path + f'[{n}]')
    elif isinstance(o, str):
        m = [x.group(0) for x in NL.finditer(o) if x.group(0) not in ('a', 'al', 'op')]
        if m: print('  ?', path[-60:], m, '|', o[:170].replace('\n', ' '))
scan(doc)
