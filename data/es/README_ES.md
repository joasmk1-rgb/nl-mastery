# Données espagnoles (espagnol d'Espagne : tú, vosotros, coche, móvil, ordenador)

Refaites entièrement en décembre 2026, rédigées ou vérifiées à la main par Claude (aucun
locuteur natif n'a relu : signaler une erreur avec ⚠️ dans l'app).

| Fichier | Contenu | Construit par |
| --- | --- | --- |
| VOCAB_ES.csv | 4 301 mots, expressions et locutions. Identifiant stable `ES:<catégorie>:<mot>` (l'ordre des lignes n'a pas d'importance) | tools/es/build_vocab_es.py, à partir de tools/es/source/*.txt |
| conjugation_es.json | verbes courants + verbes des situations, 7 temps, 6 personnes | tools/es/build_conjugation_es.py (UniMorph + verbecc) |
| conjugation_fr_es.json | chaque forme en français | même script |
| chunks_es.json | 672 blocs de mots dans une phrase parlée | tools/es/build_chunks_es.py (blocs1.txt, blocs2.txt) |
| situations_es.json | 40 situations de la vie courante en Espagne avec leur kit | tools/es/build_situations_es.py (situations1.txt, situations2.txt) |
| course_es.json | les 31 notions du parcours A1 → B2 | tools/es/ |

Clés des temps : present, perfectum = pretérito perfecto, imperfectum = pretérito indefinido,
imperfecto, futur, condicional, subjuntivo. Dans tous les JSON, le champ « nl » contient la langue
étudiée. Ordre de construction : vocabulaire → situations → conjugaison → blocs.

Niveaux CECR : ELELex quand il existe (CC BY-NC-SA, usage non commercial), sinon estimation maison.
