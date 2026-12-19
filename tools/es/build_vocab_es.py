#!/usr/bin/env python3
"""Construit data/es/VOCAB_ES.csv à partir des listes rédigées dans tools/es/source/*.txt.

Décembre 2026 : remplace la première version (traductions Apertium non vérifiées). Les mots et
leurs traductions sont rédigés à la main (espagnol d'Espagne) ; seuls le niveau et la fréquence
sont calculés (ELELex pour le niveau, wordfreq + ELELex pour la fréquence, échelle Zipf comme
les CSV néerlandais).

Format des sources : « ## catégorie | sous-catégorie » puis une ligne « espagnol=français ».
Une précision entre parenthèses dans l'espagnol sert seulement à distinguer deux sens : elle est
retirée, et les deux traductions sont réunies si c'est le même mot dans la même catégorie.

IDENTIFIANTS : la colonne id est l'identifiant utilisé par la progression (ES:<catégorie>:<mot>).
Il ne dépend pas de la ligne : on peut ajouter ou déplacer des mots sans rien casser, mais
corriger l'ESPAGNOL d'un mot lui fait perdre sa progression.

Usage : python tools/es/build_vocab_es.py"""
import csv, math, re, sys
from pathlib import Path
from wordfreq import zipf_frequency

ROOT = Path(__file__).resolve().parents[2]
LEVELS = ['A1', 'A2', 'B1', 'B2', 'C1']
TAGS = {'nom': 'N', 'verbe': 'V', 'adjectif': 'A', 'adverbe': 'R'}
MULTI_LEVEL = {'Salutations & politesse': 'A1', 'Phrases de survie': 'A1', "Expressions d'opinion": 'A2',
               'Expressions de temps': 'A2', 'Connecteurs discursifs': 'B1', 'Expressions de quantité': 'A2',
               'Expressions idiomatiques': 'B1'}


# Les verbes pronominaux sont absents des listes de fréquence (« me levanto » y compte pour levantar) :
# fréquence estimée à la main pour les plus courants.
PRON_FREQ = {'llamarse': 5.6, 'irse': 5.5, 'quedarse': 5.3, 'sentirse': 5.2, 'ponerse': 5.1, 'levantarse': 5.0, 'acordarse': 5.0,
             'sentarse': 4.9, 'encontrarse': 4.9, 'reírse': 4.8, 'casarse': 4.8, 'convertirse': 4.7, 'hacerse': 4.7, 'preocuparse': 4.7,
             'despertarse': 4.6, 'acostarse': 4.6, 'caerse': 4.6, 'equivocarse': 4.6, 'dedicarse': 4.6, 'dormirse': 4.5, 'ducharse': 4.5,
             'vestirse': 4.5, 'callarse': 4.5, 'enfadarse': 4.5, 'divertirse': 4.5, 'quejarse': 4.5, 'parecerse': 4.5, 'alegrarse': 4.5,
             'enterarse': 4.5, 'volverse': 4.5, 'acercarse': 4.5, 'aburrirse': 4.4, 'despedirse': 4.4, 'lavarse': 4.4, 'quitarse': 4.4,
             'reunirse': 4.4, 'enamorarse': 4.4, 'conocerse': 4.3, 'mudarse': 4.3, 'marcharse': 4.3, 'detenerse': 4.2, 'relajarse': 4.2}


def bare(es):
    return re.sub(r'^(el|la|los|las|un|una)\s+', '', es.lower()).strip('¿?¡!. ')


def lexicon():
    out = {}
    with open(ROOT / 'data/reference/ELELex.tsv', encoding='utf-8-sig') as f:
        for r in csv.DictReader(f, delimiter='\t'):
            w, t = r['word'].replace('_', ' ').lower(), r['tag'][:1]
            docs = [float(r['nb_doc@' + l.lower()] or 0) for l in LEVELS]
            freq = float(r['total_freq@total'] or 0)
            lv = next((l for l, d in zip(LEVELS, docs) if d >= 3), None)
            if lv is None:
                lv = LEVELS[max(range(5), key=lambda i: docs[i])]
            old = out.get((w, t))
            if not old or old[0] < freq:
                out[(w, t)] = (freq, lv)
    return out


def main():
    lex = lexicon()
    rows, index = [], {}
    for path in ['noms', 'verbes', 'adjectifs_adverbes', 'mots_outils_expressions', 'complements']:
        p = ROOT / 'tools/es/source' / (path + '.txt')
        if not p.exists():
            continue
        cat = sub = ''
        for n, line in enumerate(p.read_text(encoding='utf-8').splitlines(), 1):
            line = line.strip()
            if not line:
                continue
            if line.startswith('##'):
                cat, sub = [x.strip() for x in line[2:].split('|')]
                continue
            if line.count('=') != 1 or ';' in line:
                sys.exit(f'{p.name}:{n} ligne illisible : {line}')
            es, fr = [x.strip() for x in line.split('=')]
            es = re.sub(r'\s*\([^)]*\)', '', es).strip()
            key = (cat, es.lower())
            if key in index:                                   # même mot, autre sens : on réunit
                row = index[key]
                for s in fr.split(' / '):
                    if s not in row['fr'].split(' / '):
                        row['fr'] += ' / ' + s
                continue
            word = bare(es)
            if cat == 'verbe' and word.endswith('se') and ' ' not in word:
                alt = word[:-2]
            else:
                alt = word
            hit = lex.get((word, TAGS.get(cat, ''))) or lex.get((alt, TAGS.get(cat, '')))
            if not hit and cat in ('mot-outil', 'adverbe'):
                hits = [v for (w, _), v in lex.items() if w == word]
                hit = max(hits) if hits else None
            z = zipf_frequency(word, 'es')
            if hit and hit[0] > 0:
                ze = math.log10(hit[0]) + 3
                z = max(z, ze) if cat == 'verbe' and word == alt else z if z <= ze else 0.75 * z + 0.25 * ze
                if word != alt:
                    z = PRON_FREQ.get(word) or min(ze - 0.8, 4.1)
            if cat == 'expression':                            # wordfreq surestime les suites de mots
                z = 5.5 if MULTI_LEVEL.get(sub) == 'A1' else max(3.5, min(z, 5.5) - 0.5)
            elif ' ' in word:
                z -= 0.4
            src, lv = 'elelex', hit[1] if hit else None
            if cat in ('expression', 'locution') or not lv:
                src = 'estimation'
                lv = MULTI_LEVEL.get(sub) or ('A1' if z >= 5.3 else 'A2' if z >= 4.3 else 'B1' if z >= 3.3 else 'B2')
                if cat == 'locution':
                    lv = 'B1' if z >= 4.2 else 'B2'
            elif z < 3.3 and lv == 'A1':
                lv = 'A2'
            tier = 'Essentiel' if z >= 4.9 else 'Courant' if z >= 3.4 else 'Spécialisé'
            row = {'id': f'ES:{cat}:{es.lower()}', 'fr': fr, 'es': es, 'freq': f'{z:.2f}', 'categorie': cat,
                   'priorite_frequence': tier, 'niveauCECR': lv, 'niveauCECRSource': src,
                   'sousCategorie': sub, 'sousCategorieSource': 'manuel' if sub else ''}
            rows.append(row)
            index[key] = row
    with open(ROOT / 'data/es/VOCAB_ES.csv', 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter=';', lineterminator='\n', quoting=csv.QUOTE_NONE, escapechar='\\')
        w.writeheader()
        w.writerows(rows)
    from collections import Counter
    print(len(rows), Counter(r['categorie'] for r in rows), Counter(r['niveauCECR'] for r in rows), Counter(r['priorite_frequence'] for r in rows))


if __name__ == '__main__':
    main()
