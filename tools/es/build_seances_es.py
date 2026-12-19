#!/usr/bin/env python3
"""Séances B1 et B2 en conversation : tools/es/source/seances.txt -> data/es/seances_es.json.

Même format de sortie que data/modules_conv/*.json (néerlandais). Source :
  === id | niveau | icone | titre | objectif
  --- id | domaine | titre | notions | intro       S: situation ; situation
  # id | intitulé | consigne au prof | critère | modèle / modèle [| ecoute]
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
mods = []
for n, line in enumerate((ROOT / "tools/es/source/seances.txt").read_text(encoding="utf-8").splitlines(), 1):
    line = line.strip()
    if not line:
        continue
    f = [x.strip() for x in line.lstrip("=-# ").split("|")]
    if line.startswith("==="):
        assert len(f) == 5, n
        mods.append({"id": f[0], "cvo": "", "niveau": f[1], "icone": f[2], "titre": f[3], "objectif": f[4], "seances": []})
    elif line.startswith("---"):
        assert len(f) == 5 and f[1] in ("personnel", "public"), n
        mods[-1]["seances"].append({"id": f[0], "domaine": f[1], "titre": f[2], "intro_fr": f[4], "situations": [], "taches": [],
                                    "notions": [x.strip() for x in f[3].split(",")]})
    elif line.startswith("S:"):
        mods[-1]["seances"][-1]["situations"] = [x.strip() for x in line[2:].split(" ; ")]
    elif line[0] == "#":
        assert len(f) in (5, 6), (n, len(f), line[:60])
        t = {"id": f[0], "label": f[1], "consigne": f[2], "critere": f[3], "modeles": [x.strip() for x in f[4].split(" / ")]}
        if len(f) == 6:
            assert f[5] == "ecoute", n
            t["ecoute"] = True
        mods[-1]["seances"][-1]["taches"].append(t)
    else:
        raise ValueError(f"{n} : {line[:60]}")

notions = json.loads((ROOT / "data/es/course_es.json").read_text(encoding="utf-8"))["notions"]
seen = set()
for m in mods:
    for s in m["seances"]:
        ids = [t["id"] for t in s["taches"]]
        assert len(set(ids)) == len(ids) >= 3, (m["id"], s["id"])
        for x in s["notions"]:
            assert notions[x]["level"] == m["niveau"], (m["id"], x)
            seen.add(x)
print("notions B1/B2 sans séance :", [k for k, v in notions.items() if v["level"] in ("B1", "B2") and k not in seen] or "aucune")
doc = "Séances B1 et B2 d'espagnol en conversation, rédigées par Claude à la demande de Joas, sans relecture par un natif. Généré par tools/es/build_seances_es.py."
(ROOT / "data/es/seances_es.json").write_text(json.dumps({"_doc": doc, "modules": mods}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print(len(mods), "modules,", sum(len(m["seances"]) for m in mods), "séances,", sum(len(s["taches"]) for m in mods for s in m["seances"]), "tâches")
