"""Lecture des sources du travail en espagnol (tools/es/source/situations3.txt et travail_*.txt).

Partagé par build_situations_es.py, build_conjugation_es.py, build_vocab_es.py et build_travail_es.py.
Les textes français (contextes, fiches, libellés) viennent des fichiers néerlandais de data/roleplay ;
les sources espagnoles donnent la langue étudiée, et un français de remplacement quand le contexte change.
"""
import json, pathlib
R = pathlib.Path(__file__).resolve().parents[2]
SRC = R / 'tools/es/source'


def load(path):
    return json.load(open(R / path, encoding='utf-8'))


def blocks(name, mark='@ '):
    """[(en-tête, [lignes])] d'un fichier source ; les lignes « # » sont des commentaires."""
    out = []
    for n, line in enumerate(open(SRC / name, encoding='utf-8'), 1):
        line = line.rstrip('\n')
        if line.startswith(mark):
            out.append((line[len(mark):].strip(), []))
        elif line.strip() and not line.startswith('# '):
            if not out:
                raise SystemExit(f'{name}:{n} ligne hors bloc : {line}')
            out[-1][1].append(line)
    return out


def split(v, sep=' | '):
    return [x.strip() for x in v.split(sep) if x.strip()]


def pairs(v, originals, where):
    """« mot | mot=français » + liste néerlandaise [{nl, fr}] → [{nl: espagnol, fr}]."""
    items = split(v)
    if len(items) != len(originals):
        raise SystemExit(f'{where} : {len(items)} éléments au lieu de {len(originals)}')
    out = []
    for x, o in zip(items, originals):
        es, sep, fr = x.partition('=')
        out.append({'nl': es.strip(), 'fr': (fr if sep else o['fr']).strip()})
    return out


def kit_verbs():
    """Tous les verbes des kits du travail : ils doivent avoir leur fiche de conjugaison."""
    out = set()
    for name, sep in (('travail_kits.txt', ','), ('situations3.txt', ',')):
        for _, lines in blocks(name):
            for line in lines:
                if line.startswith('V: '):
                    out |= set(split(line[3:], sep))
    return out
