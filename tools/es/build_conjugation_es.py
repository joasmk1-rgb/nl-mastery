#!/usr/bin/env python3
"""Construit data/es/conjugation_es.json (verbes espagnols les plus courants, 7 temps, 6 personnes)
et data/es/conjugation_fr_es.json (traduction française de chaque forme, sans Gemini).

Formes : UniMorph espagnol (tuteo + vosotros : espagnol d'Espagne, pas de voseo), complété par
verbecc pour les verbes absents d'UniMorph (tener, querer, poner, venir...) ; les deux sources sont
comparées et les écarts affichés. Verbes pronominaux
(levantarse...) : pronom + forme. Verbes choisis : ceux de data/es/VOCAB_ES.csv, par fréquence, sauf
les verbes qui ne se conjuguent pas à toutes les personnes (gustar, llover...).
Clés des temps (celles de l'app) : present, perfectum = pretérito perfecto, imperfectum = pretérito
indefinido, imperfecto = pretérito imperfecto, futur, condicional, subjuntivo = présent du subjonctif.
Français : « aujourd'hui, j'ai parlé » = perfecto, « hier, j'ai parlé » = indefinido (usage d'Espagne).

Usage : python tools/es/build_conjugation_es.py"""
import csv, json, logging, re, sys
from pathlib import Path
logging.disable(logging.CRITICAL)
from verbecc import CompleteConjugator, LangCodeISO639_1 as Lang

ROOT = Path(__file__).resolve().parents[2]
MAX = 320
PERSONS = {'ik': ('1', 'SG'), 'jij': ('2', 'SG'), 'hij': ('3', 'SG'), 'wij': ('1', 'PL'), 'jullie': ('2', 'PL'), 'zij': ('3', 'PL')}
REFL = {'ik': 'me', 'jij': 'te', 'hij': 'se', 'wij': 'nos', 'jullie': 'os', 'zij': 'se'}
HABER = {'ik': 'he', 'jij': 'has', 'hij': 'ha', 'wij': 'hemos', 'jullie': 'habéis', 'zij': 'han'}
TENSES = {'present': 'V;IND;PRS', 'imperfectum': 'V;IND;PST;PFV', 'imperfecto': 'V;IND;PST;IPFV',
          'futur': 'V;IND;FUT', 'condicional': 'V;COND', 'subjuntivo': 'V;SBJV;PRS'}
# Pas toutes les personnes, ou un sens qui ne se conjugue pas (me gusta, llueve...)
SKIP = {'gustar', 'encantar', 'doler', 'apetecer', 'llover', 'nevar', 'ocurrir', 'suceder', 'soler', 'molar', 'interesar',
        'importar', 'bastar', 'sobrar', 'consistir', 'acabarse', 'resultar', 'surgir', 'coincidir', 'podrir', 'derretirse',
        'proceder', 'caber', 'requerir', 'durar', 'extrañar', 'parecerse'}
# Plusieurs formes possibles dans UniMorph : celle de l'usage en Espagne
FIX = {('oír', 'present', 'wij'): 'oímos'}
PART = {'imprimir': 'impreso', 'freír': 'frito', 'haber': 'habido'}
EXTRA_FR = {'haber': 'avoir', 'estar': 'être', 'ser': 'être', 'marcharse': 'partir', 'freír': 'faire frire',
            'descargar': 'décharger', 'escanear': 'numériser'}


def load_forms(need):
    forms = {}
    with open(ROOT / 'data/reference/sources_es/unimorph_spa.tsv', encoding='utf-8') as f:
        for line in f:
            p = line.rstrip('\n').split('\t')
            if len(p) == 3 and p[0] in need:
                forms.setdefault(p[0], {}).setdefault(p[2], []).append(p[1])
    return forms


def pick(by, prefix, person, number):
    tag = f'{prefix};{person};{number}'
    if person == '2' and number == 'SG':
        vals = by.get(tag + ';INFM') or by.get(tag) or []
    else:
        vals = by.get(tag) or by.get(tag + ';INFM') or []
    # voseo (hablás, tenés) : accent final, jamais la première forme utile
    if person == '2' and number == 'SG' and len(vals) > 1:
        vals = [v for v in vals if not re.search(r'[áéí]s$', v)] or vals
    return vals[0] if vals else None


ES_PR = {'yo': 'ik', 'tú': 'jij', 'él': 'hij', 'nosotros': 'wij', 'vosotros': 'jullie', 'ellos': 'zij'}
ES_T = {'present': ('indicativo', 'presente'), 'imperfectum': ('indicativo', 'pretérito-perfecto-simple'),
        'imperfecto': ('indicativo', 'pretérito-imperfecto'), 'futur': ('indicativo', 'futuro'),
        'condicional': ('condicional', 'presente'), 'subjuntivo': ('subjuntivo', 'presente')}


def verbecc_forms(inf, ces):
    try:
        d = ces.conjugate(inf).get_data()
    except Exception:
        return None
    if d['verb'].get('predicted'):
        return None
    m = d['moods']
    res = {t: {ES_PR[e['pr'].value if hasattr(e['pr'], 'value') else str(e['pr'])]: e['c'][0].split(' ', 1)[1]
               for e in m[a][b] if (e['pr'].value if hasattr(e['pr'], 'value') else str(e['pr'])) in ES_PR} for t, (a, b) in ES_T.items()}
    return res, m['participo']['participo'][0]['c'][0], m['gerundio']['gerundio'][0]['c'][0]


def sen_aller(cg):
    """« s'en aller » : verbecc ne le connaît pas, on part de « aller »."""
    r = french('aller', cg)
    me = {'ik': "je m'en ", 'jij': "tu t'en ", 'hij': "il s'en ", 'wij': 'nous nous en ', 'jullie': 'vous vous en ', 'zij': "ils s'en "}
    for t in r:
        for k, v in r[t].items():
            before = re.match(r"^(aujourd'hui, |hier, |que |qu')?", v).group(0)
            r[t][k] = before + me[k] + re.sub(r"^(j'|\S+ )", '', v[len(before):])
    return r


def french(fr, cg):
    sense = re.sub(r'\([^)]*\)', ' ', fr.split(' / ')[0])
    sense = re.sub(r'\s+', ' ', sense).strip()
    m = re.match(r"^(se |s')?([a-zàâäçéèêëîïôöûùüÿœ-]+)(.*)$", sense, re.I)
    if not m:
        return None
    verb, rest = (m.group(1) or '') + m.group(2), m.group(3).strip()
    try:
        data = cg.conjugate(verb).get_data()
    except Exception:
        return None
    if data['verb'].get('predicted'):
        return None
    pr = {'je': 'ik', 'tu': 'jij', 'il': 'hij', 'nous': 'wij', 'vous': 'jullie', 'ils': 'zij'}

    def grab(mood, tense, before=''):
        out = {}
        for e in data['moods'][mood][tense]:
            k = pr.get(e.get('pr'))
            if not k or e.get('g') == 'f' or k in out:
                continue
            out[k] = (before + e['c'][0] + (' ' + rest if rest else '')).strip()
        return out if len(out) == 6 else None
    res = {'present': grab('indicatif', 'présent'), 'perfectum': grab('indicatif', 'passé-composé', "aujourd'hui, "),
           'imperfectum': grab('indicatif', 'passé-composé', 'hier, '), 'imperfecto': grab('indicatif', 'imparfait'),
           'futur': grab('indicatif', 'futur-simple'), 'condicional': grab('conditionnel', 'présent'),
           'subjuntivo': grab('subjonctif', 'présent')}
    if not all(res.values()):
        return None
    res['subjuntivo'] = {k: v if v.startswith(('que ', "qu'")) else ("qu'" if v[0] in 'i' else 'que ') + v for k, v in res['subjuntivo'].items()}
    return res


def regular(inf):
    """Formes qu'aurait un verbe régulier : sert à repérer les irréguliers."""
    stem, end = inf[:-2], inf[-2:].replace('í', 'i')
    table = {'ar': (['o', 'as', 'a', 'amos', 'áis', 'an'], ['é', 'aste', 'ó', 'amos', 'asteis', 'aron']),
             'er': (['o', 'es', 'e', 'emos', 'éis', 'en'], ['í', 'iste', 'ió', 'imos', 'isteis', 'ieron']),
             'ir': (['o', 'es', 'e', 'imos', 'ís', 'en'], ['í', 'iste', 'ió', 'imos', 'isteis', 'ieron'])}[end]
    return [stem + x for x in table[0]] + [stem + x for x in table[1]]


def ortho(w):
    """j'ai cherché : busqué, pagué, empecé restent réguliers (simple orthographe)."""
    return re.sub(r'^(.*)qué$', r'\1cé', re.sub(r'^(.*)gué$', r'\1gé', re.sub(r'^(.*)cé$', r'\1zé', w)))


def main():
    verbs = {}
    with open(ROOT / 'data/es/VOCAB_ES.csv', encoding='utf-8') as f:
        for r in csv.DictReader(f, delimiter=';'):
            if r['categorie'] == 'verbe' and ' ' not in r['es'] and r['es'] not in SKIP:
                verbs[r['es']] = r
    ordered = sorted(verbs, key=lambda v: -float(verbs[v]['freq']))[:MAX + 40]
    # Verbes des kits de situations (data/es/situations_es.json) : toujours avec leur fiche.
    sit = ROOT / 'data/es/situations_es.json'
    kit = {v for x in json.load(open(sit, encoding='utf-8'))['situations'] for v in x['kit']['verbes']} if sit.exists() else set()
    # Verbes des modules guidés (tools/es/source/modules_*.txt, lignes « V: ») : pareil.
    for src in sorted((ROOT / 'tools/es/source').glob('modules_*.txt')):
        kit |= {v.strip() for line in src.read_text(encoding='utf-8').splitlines() if line.startswith('V: ') for v in line[3:].split(' ; ')}
    # Kits du travail et situations de bureau (tools/es/source/travail_kits.txt, situations3.txt).
    from travail_commun import kit_verbs
    kit |= kit_verbs()
    missing_kit = sorted(v for v in kit if v not in verbs and v not in SKIP)
    ordered += sorted((v for v in kit if v in verbs and v not in ordered), key=lambda v: -float(verbs[v]['freq']))
    base = lambda v: v[:-2] if v.endswith('se') else v
    forms = load_forms({base(v) for v in ordered})
    cg, ces = CompleteConjugator(Lang.fr), CompleteConjugator(Lang.es)
    out, fr_out, problems, diffs = [], {}, [], []
    for v in ordered:
        b, refl = base(v), v.endswith('se')
        by = forms.get(b) or {}
        alt = verbecc_forms(b, ces)
        entry = {'infinitief': v, 'fr': verbs[v]['fr']}
        ok = True
        raw = {}
        for t, prefix in TENSES.items():
            raw[t] = {}
            for k, (p, n) in PERSONS.items():
                form = FIX.get((b, t, k)) or pick(by, prefix, p, n)
                other = alt and alt[0][t].get(k)
                if form and other and form != other:
                    diffs.append((v, t, k, form, other))
                form = form or other
                if not form:
                    ok = False
                    continue
                raw[t][k] = form
        part = PART.get(b) or (by.get('V;V.PTCP;PST;MASC;SG') or [alt and alt[1]])[0]
        ger = (by.get('V;V.CVB;PRS') or [alt and alt[2]])[0]
        if not ok or not part:
            problems.append((v, 'formes manquantes')); continue
        raw['perfectum'] = {k: HABER[k] + ' ' + part for k in PERSONS}
        for t in ['present', 'perfectum', 'imperfectum', 'imperfecto', 'futur', 'condicional', 'subjuntivo']:
            entry[t] = {k: (REFL[k] + ' ' if refl else '') + raw[t][k] for k in PERSONS}
        reg = regular(b)
        got = list(raw['present'].values()) + [ortho(x) for x in raw['imperfectum'].values()]
        reg = [ortho(x) for x in reg]
        entry.update({'participePasse': part, 'gerundio': ger, 'auxiliaire': 'haber', 'pronominal': refl,
                      'irregulier': got != reg or part not in (b[:-2] + 'ado', b[:-2] + 'ido'),
                      'freq': float(verbs[v]['freq']), 'niveauCECR': verbs[v]['niveauCECR'], 'niveauCECRSource': verbs[v]['niveauCECRSource']})
        fr = sen_aller(cg) if v == 'irse' else french(EXTRA_FR.get(v) or verbs[v]['fr'], cg)
        if not fr:
            problems.append((v, 'français : ' + verbs[v]['fr'])); continue
        if len(out) >= MAX and v not in kit:
            continue
        fr_out[v] = fr
        out.append(entry)
    json.dump(out, open(ROOT / 'data/es/conjugation_es.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    json.dump(fr_out, open(ROOT / 'data/es/conjugation_fr_es.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(len(out), 'verbes,', sum(e['irregulier'] for e in out), 'irréguliers,', sum(e['pronominal'] for e in out), 'pronominaux')
    print('laissés de côté :', problems, '; verbes de kit hors vocabulaire :', missing_kit)
    print('écarts UniMorph / verbecc :', diffs)


if __name__ == '__main__':
    main()
