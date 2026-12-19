#!/usr/bin/env python3
"""Modules guidés A1 et A2 : tools/es/source/modules_a1.txt + modules_a2.txt -> data/es/modules_es.json.

Même format de sortie que data/modules_rp/*.json (néerlandais) ; le champ « nl » = l'espagnol.
Source : === id | niveau | icone | titre, A: accroche, O: objectif ; puis par étape
  --- id | titre | notions | intro      R: rôle A     D A/B: es = fr     V: verbes     M: mots
  P: phrases     G: titre de la règle :: explication     E: exemples
  Q: question :: a | *b | c     T: phrase ___ :: réponse/réponse :: fr     X: fr :: es/es
  L: dictée es = fr     W: question = fr :: attendu :: un_de :: exemple
  J: titre :: consigne :: rôle :: première réplique
et === final : F: (comme J), U: réussite, U- label | étape | mots | clé du portrait
« Remets dans l'ordre » et « Dis-le » sont tirés des exemples de la règle.
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = [ROOT / "tools/es/source/modules_a1.txt", ROOT / "tools/es/source/modules_a2.txt"]
OUT = ROOT / "data/es/modules_es.json"
IMPERSONAL = {"gustar": "plaire, aimer (me gusta)", "encantar": "adorer (me encanta)", "doler": "faire mal (me duele)",
              "apetecer": "avoir envie (me apetece)", "llover": "pleuvoir", "nevar": "neiger", "sobrar": "être en trop, rester"}
SPECIAL = {"#epeler", "#tel", "#perfecto", "#indefinido", "#imperfecto", "#gerundio"}

PORTRAIT = {
    "intro": "Réponds en français à quelques questions sur toi : l'app en fait tes propres phrases en espagnol, que tu apprendras et utiliseras dans les jeux de rôle. Tout est facultatif et reste dans ta progression (jamais public).",
    "pays": [
        ("Belgique", "Bélgica", "belga", "de Belgique", "belge"), ("France", "Francia", "francés", "de France", "français"),
        ("Pays-Bas", "Países Bajos", "neerlandés", "des Pays-Bas", "néerlandais"), ("Maroc", "Marruecos", "marroquí", "du Maroc", "marocain"),
        ("Algérie", "Argelia", "argelino", "d'Algérie", "algérien"), ("Tunisie", "Túnez", "tunecino", "de Tunisie", "tunisien"),
        ("Congo (RDC)", "el Congo", "congoleño", "du Congo", "congolais"), ("Cameroun", "Camerún", "camerunés", "du Cameroun", "camerounais"),
        ("Sénégal", "Senegal", "senegalés", "du Sénégal", "sénégalais"), ("Turquie", "Turquía", "turco", "de Turquie", "turc"),
        ("Pologne", "Polonia", "polaco", "de Pologne", "polonais"), ("Roumanie", "Rumanía", "rumano", "de Roumanie", "roumain"),
        ("Espagne", "España", "español", "d'Espagne", "espagnol"), ("Italie", "Italia", "italiano", "d'Italie", "italien"),
        ("Portugal", "Portugal", "portugués", "du Portugal", "portugais"), ("Allemagne", "Alemania", "alemán", "d'Allemagne", "allemand")],
    "metiers": [
        ("magasinier", "mozo de almacén"), ("employé administratif", "administrativo"), ("employé logistique", "empleado de logística"),
        ("planificateur", "planificador"), ("chauffeur", "conductor"), ("vendeur", "vendedor"), ("caissier", "cajero"),
        ("ouvrier de production", "operario de producción"), ("comptable", "contable"), ("informaticien", "informático"),
        ("infirmier", "enfermero"), ("enseignant", "profesor"), ("cuisinier", "cocinero"), ("agent d'entretien", "limpiador"),
        ("consultant", "consultor")],
    "langues": [
        ("français", "francés"), ("anglais", "inglés"), ("néerlandais", "neerlandés"), ("arabe", "árabe"), ("allemand", "alemán"),
        ("italien", "italiano"), ("portugais", "portugués"), ("turc", "turco"), ("polonais", "polaco"), ("lingala", "lingala")],
    "loisirs": [
        ("faire du sport", "Me gusta hacer deporte."), ("lire", "Me gusta leer."), ("cuisiner", "Me gusta cocinar."),
        ("jouer au foot", "Me gusta jugar al fútbol."), ("écouter de la musique", "Me gusta escuchar música."),
        ("voyager", "Me gusta viajar."), ("me promener", "Me gusta pasear."), ("faire du vélo", "Me gusta montar en bici."),
        ("regarder des films", "Me gusta ver películas."), ("jouer aux jeux vidéo", "Me gusta jugar a los videojuegos."),
        ("courir", "Me gusta correr."), ("nager", "Me gusta nadar.")],
}


def norm(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def pair(s: str, where: str) -> dict:
    parts = s.split(" = ")
    assert len(parts) == 2, f"{where} : paire « es = fr » attendue : {s}"
    return {"nl": parts[0].strip(), "fr": parts[1].strip()}


def pairs(s: str, where: str) -> list:
    return [pair(x, where) for x in s.split(" ; ") if x.strip()]


def words(s: str) -> list:
    return [w for w in re.split(r"\s+", s.strip()) if w]


def parse() -> list:
    mods, cur, et, final, problems = [], None, None, False, []
    for path in SRC:
        if not path.exists():
            continue
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            line = line.strip()
            where = f"{path.name}:{n}"
            if not line:
                continue
            if line == "=== final":
                final, et = True, None
                continue
            if line.startswith("=== "):
                mid, niveau, icone, titre = [x.strip() for x in line[4:].split("|")]
                cur = {"_doc": "Module en format jeu de rôle, espagnol d'Espagne, rédigé par Claude à la demande de Joas, sans relecture par un natif (⚠️ pour signaler). Généré par tools/es/build_modules_es.py : ne pas éditer à la main.",
                       "id": mid, "niveau": niveau, "icone": icone, "titre": titre, "accroche": "", "objectif": "", "etapes": [], "final": None,
                       "examen": {"reussite": "", "sujets": []}}
                mods.append(cur)
                final, et = False, None
                continue
            if line.startswith("--- "):
                eid, titre, notions, intro = [x.strip() for x in line[4:].split("|", 3)]
                et = {"id": eid, "notions": [x.strip() for x in notions.split(",")], "titre": titre, "intro": intro,
                      "roles": {"A": "", "B": "Toi"}, "dialogue": [], "vocab": {"verbes": [], "mots": [], "phrases": []},
                      "regle": None, "exercices": [], "jeu": None}
                cur["etapes"].append(et)
                continue
            if line == "PORTRAIT":
                cur["portrait"] = {
                    "intro": PORTRAIT["intro"],
                    "pays": [dict(zip(("fr", "land", "adj", "defr", "natfr"), x)) for x in PORTRAIT["pays"]],
                    **{k: [{"fr": a, "nl": b} for a, b in PORTRAIT[k]] for k in ("metiers", "langues", "loisirs")}}
                continue
            m = re.match(r"^(PQ|D [AB]|U-|[A-Z])(?::|(?<=-))\s*(.*)$", line)
            assert m, f"{where} : ligne inconnue : {line[:70]}"
            key, val = m.group(1), m.group(2).strip()
            f = [x.strip() for x in val.split("::")]
            if key == "A":
                cur["accroche"] = val
            elif key == "O":
                cur["objectif"] = val
            elif key == "PQ":
                et["portrait"] = [x.strip() for x in val.split(",")]
            elif key == "R":
                et["roles"]["A"] = val
            elif key[0] == "D":
                et["dialogue"].append({"qui": key[2], **pair(val, where)})
            elif key == "V":
                et["vocab"]["verbes"] = [x.strip() for x in val.split(" ; ")]
            elif key == "M":
                et["vocab"]["mots"] = pairs(val, where)
            elif key == "P":
                et["vocab"]["phrases"] = pairs(val, where)
            elif key == "G":
                assert len(f) == 2, where
                et["regle"] = {"titre": f[0], "explication": f[1], "exemples": []}
            elif key == "E":
                et["regle"]["exemples"] = pairs(val, where)
            elif key == "Q":
                ch = [x.strip() for x in f[1].split("|")]
                good = [i for i, c in enumerate(ch) if c.startswith("*")]
                assert len(ch) == 3 and len(good) == 1 and "→" not in val, f"{where} : qcm mal formé : {val}"
                et["exercices"].append({"type": "qcm", "q": f[0], "choices": [c.lstrip("*") for c in ch], "answer": good[0]})
            elif key == "T":
                assert len(f) == 3 and "___" in f[0], f"{where} : trou mal formé : {val}"
                et["exercices"].append({"type": "trou", "phrase": f[0], "answer": f[1], "fr": f[2]})
            elif key == "X":
                assert len(f) == 2, where
                et["exercices"].append({"type": "traduire", "fr": f[0], "answer": f[1]})
            elif key == "L":
                et["exercices"].append({"type": "ecoute", **pair(val, where)})
            elif key == "W":
                assert len(f) == 4, f"{where} : {val}"
                q = pair(f[0], where)
                et["exercices"].append({"type": "repondre", "question": q["nl"], "question_fr": q["fr"],
                                        "attendu": [x.strip() for x in f[1].split(";") if x.strip()],
                                        "un_de": [x.strip() for x in f[2].split(";") if x.strip()], "exemple": f[3]})
            elif key in "JF":
                assert len(f) == 4, f"{where} : {val[:80]}"
                jeu = {"titre": f[0], "consigne": f[1], "role": f[2], "welcome": f[3]}
                if final:
                    cur["final"] = jeu
                else:
                    et["jeu"] = jeu
            elif key == "U":
                cur["examen"]["reussite"] = val
            elif key == "U-":
                p = [x.strip() for x in val.split("|")]
                s = {"label": p[0], "etape": p[1], "mots": [x.strip() for x in p[2].split(",") if x.strip()]}
                if len(p) > 3:
                    s["portrait"] = p[3]
                cur["examen"]["sujets"].append(s)
            else:
                raise ValueError(f"{where} : {line[:60]}")
    return mods


def add_derived(e: dict, used: list) -> None:
    """Ajoute « ordre » et « dire » à partir des exemples de la règle."""
    ex = e["regle"]["exemples"]
    ok = ([x for x in ex if 4 <= len(words(x["nl"])) <= 8] or [x for x in e["dialogue"] if 4 <= len(words(x["nl"])) <= 8 and x["nl"].count(".") < 2])
    assert ok, f"{e['id']} : aucun exemple utilisable pour « ordre »"
    # La phrase la plus courte : moins d'ordres possibles
    o = min(ok, key=lambda x: (("," in x["nl"]), len(words(x["nl"]))))
    d = next((x for x in ex if x is not o and 3 <= len(words(x["nl"])) <= 8), ex[0])
    xs = e["exercices"]
    at = next(i for i, x in enumerate(xs) if x["type"] == "traduire")
    xs.insert(at, {"type": "ordre", "mots": words(o["nl"]), "answer": o["nl"], "fr": o["fr"]})
    at = next(i for i, x in enumerate(xs) if x["type"] == "repondre")
    xs.insert(at, {"type": "dire", "nl": d["nl"], "fr": d["fr"]})
    used.append(o["nl"])


def main() -> None:
    mods = parse()
    notions = json.loads((ROOT / "data/es/course_es.json").read_text(encoding="utf-8"))["notions"]
    conj = json.loads((ROOT / "data/es/conjugation_es.json").read_text(encoding="utf-8"))
    conj = conj if isinstance(conj, list) else conj.get("verbs") or conj.get("verbes")
    verbs = {v["infinitief"] for v in conj}
    problems, orders, missing = [], [], {}
    for m in mods:
        assert len(m["etapes"]) == 5 and m["final"], f"{m['id']} : 5 étapes et un examen attendus"
        ids = [e["id"] for e in m["etapes"]]
        assert len(set(ids)) == 5, m["id"]
        for e in m["etapes"]:
            w = f"{m['id']}/{e['id']}"
            if not (e["roles"]["A"] and len(e["dialogue"]) >= 5 and e["regle"] and len(e["regle"]["exemples"]) >= 4 and e["jeu"]):
                problems.append(f"{w} : étape incomplète")
            kinds = [x["type"] for x in e["exercices"]]
            if kinds != ["qcm", "qcm", "trou", "trou", "traduire", "ecoute", "repondre"]:
                problems.append(f"{w} : exercices {kinds}")
            for x in e["notions"]:
                if x not in notions:
                    problems.append(f"{w} : notion inconnue {x}")
            for v in e["vocab"]["verbes"]:
                if v not in verbs and v not in IMPERSONAL:
                    missing.setdefault(v, []).append(w)
            # gustar, doler, llover... n'ont pas de fiche de conjugaison : ils passent dans les mots.
            e["vocab"]["mots"] = [{"nl": v, "fr": IMPERSONAL[v]} for v in e["vocab"]["verbes"] if v in IMPERSONAL] + e["vocab"]["mots"]
            e["vocab"]["verbes"] = [v for v in e["vocab"]["verbes"] if v not in IMPERSONAL]
            for x in e["exercices"]:
                if x["type"] == "repondre":
                    t = " " + re.sub(r"[^a-z0-9' ]", " ", norm(x["exemple"])) + " "
                    if not all(" " + norm(a) in t for a in x["attendu"]) or (x["un_de"] and not any(" " + norm(a) in t for a in x["un_de"])):
                        problems.append(f"{w} : l'exemple n'est pas accepté : {x['exemple']}")
            add_derived(e, orders)
        for s in m["examen"]["sujets"]:
            if s["etape"] not in ids:
                problems.append(f"{m['id']} : sujet « {s['label']} » : étape {s['etape']} inconnue")
            for x in s["mots"]:
                if x[0] == "#" and x not in SPECIAL:
                    problems.append(f"{m['id']} : motif {x} inconnu")
        if len(m["examen"]["sujets"]) < 6:
            problems.append(f"{m['id']} : {len(m['examen']['sujets'])} sujets d'examen")
    OUT.write_text(json.dumps({"modules": mods}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(len(mods), "modules,", sum(len(m["etapes"]) for m in mods), "étapes,", sum(len(e["exercices"]) for m in mods for e in m["etapes"]), "exercices")
    print("verbes absents de conjugation_es :", missing or "aucun")
    print("\n".join(problems) or "aucun problème")
    if "--ordres" in sys.argv:
        print("\n".join(orders))


if __name__ == "__main__":
    main()
