#!/usr/bin/env python3
"""Carte de grammaire espagnole : tools/es/source/notions.txt -> data/es/course_es.json.

Format de la source (rédigée par Claude, espagnol d'Espagne) :
  @ NIVEAU | groupe            ouvre un groupe (module a1-m1, a1-m2, b1-m1...)
  # id | titre | objectif      ouvre une notion
  C: comprendre   R: règle   E: phrase (traduction) ; ...   F: erreur ; erreur
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "tools/es/source/notions.txt"
OUTPUT = ROOT / "data/es/course_es.json"


def parse() -> dict:
    modules, notions = [], {}
    count: dict[str, int] = {}
    last: dict[str, str] = {}
    cur = None
    for n, line in enumerate(SOURCE.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        if line[0] == "@":
            level, label = [x.strip() for x in line[1:].split("|")]
            count[level] = count.get(level, 0) + 1
            modules.append({"id": f"{level.lower()}-m{count[level]}", "level": level,
                            "order": len(modules) + 1, "label": label, "notions": []})
        elif line[0] == "#":
            nid, titre, objectif = [x.strip() for x in line[1:].split("|")]
            assert nid not in notions, f"ligne {n} : notion en double {nid}"
            level = modules[-1]["level"]
            cur = {"titre": titre, "objectif": objectif, "comprendre": "", "regle": "",
                   "exemples": [], "erreursFrequentes": []}
            notions[nid] = {"level": level, "module": modules[-1]["id"], "skills": ["grammaire"],
                            "prerequisites": [last[level]] if level in last else [], "status": "pret",
                            "content": cur, "exerciseIds": []}
            modules[-1]["notions"].append(nid)
            last[level] = nid
        else:
            key, text = line.split(":", 1)
            text = text.strip()
            if key == "C":
                cur["comprendre"] = text
            elif key == "R":
                cur["regle"] = text
            elif key == "E":
                cur["exemples"] = [x.strip() for x in re.split(r"(?<=\)) ; ", text)]
            elif key == "F":
                cur["erreursFrequentes"] = [x.strip() for x in text.split(" ; ")]
            else:
                raise ValueError(f"ligne {n} : {line[:60]}")
    for nid, x in notions.items():
        c = x["content"]
        assert c["comprendre"] and c["regle"] and c["exemples"], f"notion incomplète : {nid}"
        for e in c["exemples"]:
            assert e.endswith(")") and "(" in e, f"{nid} : exemple sans traduction : {e}"
    return {"modules": modules, "notions": notions, "exercises": {}}


def main() -> None:
    data = parse()
    OUTPUT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    by = {}
    for x in data["notions"].values():
        by[x["level"]] = by.get(x["level"], 0) + 1
    print(len(data["modules"]), "groupes,", len(data["notions"]), "notions", by)


if __name__ == "__main__":
    main()
