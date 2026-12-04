# Évaluation sur textes scolaires fictifs

## Protocole reproductible

Le corpus `corpus/annote.json` contient 14 courts documents écrits pour ce projet, dont un témoin sans donnée personnelle. Il couvre bulletins, copies, courriers, tableaux et dossiers administratifs. Les 34 occurrences annotées se répartissent entre 22 types. Les balises `[[TYPE|texte]]` représentent les références humaines. Un tableau est accompagné d'une liste locale d'élèves. Les autres documents sont analysés sans liste. Le modèle complémentaire utilise spaCy 3.8.7 et fr_core_news_sm 3.8.0, déjà installés localement. Le LLM est désactivé.

Le test compare des couples exacts (intervalle Unicode, type). Une limite approximative ou un type erroné coûte un faux positif et un faux négatif même si le contenu sensible disparaît. Pour chaque export, on recherche aussi la chaîne annotée complète, sans distinction de casse, dans le texte reconstruit. Cette seconde mesure peut manquer les fragments, les paraphrases, les rapprochements ou les inférences. Une substitution numérique égale par hasard à l’original compte comme résidu littéral. Les résultats décrivent des sorties **avant correction humaine**, les dossiers sensibles compris. Le protocole expérimental appelle directement les transformations. Dans l'application, les profils sensibles suivent le mode D. Chaque test du mode C utilise un registre éphémère autonome sur données synthétiques avec ε = 1 et une seule publication.

Les 22 fragments définis dans `utilite` permettent de vérifier mécaniquement des notes, mesures, consignes et observations pédagogiques. Ce critère vérifie la conservation du texte ciblé. Il reste à faire évaluer les sorties par des enseignants sur des tâches authentiques. Les exemples de développement ne constituent pas un jeu de validation indépendant. Le corpus comprend des noms inventés, des coquilles OCR et des formulations rares, avec souvent une seule occurrence par catégorie. Les fichiers d'entrée multi-formats sont testés séparément.

## Détection stricte

| Détecteur | Exactes/proposées | Précision | Rappel | F1 | Temps détection cumulé | Pic allocations Python |
|---|---:|---:|---:|---:|---:|---:|
| Règles et liste | 29/30 | 96.67% | 85.29% | 90.62% | 0.005 s | 0.17 Mio |
| Règles, liste et NER | 25/39 | 64.10% | 73.53% | 68.49% | 40.775 s | 218.74 Mio |

Les durées comprennent le premier chargement du modèle dans un processus neuf, avec instrumentation tracemalloc active. La mémoire représente le pic des allocations suivies par Python pour toute l'évaluation. Les allocations natives, le RSS du processus et le temps de l'OCR ne sont pas inclus.

### Rappel exact par catégorie

| Catégorie | Attendu | Règles | Avec NER |
|---|---:|---:|---:|
| ADMINISTRATIF | 2 | 2/2 | 1/2 |
| ADRESSE | 1 | 1/1 | 1/1 |
| AGE | 1 | 1/1 | 1/1 |
| CLASSE | 3 | 3/3 | 2/3 |
| COMPTE | 2 | 1/2 | 1/2 |
| DATE | 1 | 1/1 | 1/1 |
| DISCIPLINE | 1 | 1/1 | 1/1 |
| DUREE | 1 | 1/1 | 1/1 |
| ELEVE | 5 | 5/5 | 4/5 |
| EMAIL | 1 | 1/1 | 1/1 |
| ENSEIGNANT | 1 | 1/1 | 1/1 |
| ETABLISSEMENT | 1 | 1/1 | 1/1 |
| FAMILLE | 1 | 1/1 | 1/1 |
| GROUPE | 1 | 1/1 | 1/1 |
| INDIRECT | 2 | 0/2 | 0/2 |
| INE | 1 | 1/1 | 1/1 |
| LIEU | 1 | 1/1 | 1/1 |
| MEDICAL | 1 | 1/1 | 1/1 |
| NAISSANCE | 1 | 1/1 | 1/1 |
| PARENT | 1 | 1/1 | 1/1 |
| PERSONNE | 4 | 2/4 | 1/4 |
| TELEPHONE | 1 | 1/1 | 1/1 |

### Conservation et résidus

| Détecteur | Sortie | Occurrences encore visibles sur 34 | Documents avec au moins un résidu sur 14 | Fragments pédagogiques conservés sur 22 |
|---|---|---:|---:|---:|
| Règles | Original | 34 | 13/14 (92.9%) | 22 |
| Règles | A | 4 | 3/14 (21.4%) | 21 |
| Règles | B | 4 | 3/14 (21.4%) | 21 |
| Règles | C | 4 | 3/14 (21.4%) | 21 |
| Avec NER | Original | 34 | 13/14 (92.9%) | 22 |
| Avec NER | A | 2 | 2/14 (14.3%) | 18 |
| Avec NER | B | 2 | 2/14 (14.3%) | 18 |
| Avec NER | C | 2 | 2/14 (14.3%) | 18 |

Les règles seules laissent passer, entre autres, un nom après une erreur OCR et un pseudonyme de jeu. Le NER français masque davantage de chaînes, parfois trop largement. L'identifiant de jeu demeure visible. Le constat impose une relecture du texte entier avant export, avec une attention aux renseignements indirects et aux indices géographiques.

### Reproduire les mesures

À la racine du dépôt, dans l’environnement Python installé :

```bash
python -m evaluation.detection --json evaluation/regles.json
# Après installation facultative de spaCy et des poids français
EDUPRIVACY_NER_MODEL=/chemin/absolu/fr_core_news_sm-3.8.0 python -m evaluation.detection --json evaluation/ner.json
python -m evaluation.calibrage
python -m pytest -q tests/test_detect.py
```

Désactiver la variable `EDUPRIVACY_NER_MODEL` pour la première mesure. Les sorties détaillées par document sont conservées dans les deux fichiers JSON. Les tirages de publication C utilisent une source d'aléa système, donc le comptage des collisions et les temps peuvent varier entre exécutions. Le simulateur de calibrage utilise une graine fixe sur des données synthétiques. Les hypothèses, sensibilités et garanties des mécanismes sont décrites dans `docs/mecanismes.md`.

## Détection et restauration locales

Les alias s'attachent à un rôle et à la forme normalisée d'une mention complète dans la session. Une mention générique du même nom complet peut reprendre un rôle unique connu de la session ou du document. La table restitue la première graphie enregistrée. Un prénom seul, une faute d'OCR, des homonymes ou des rôles ambigus nécessitent une correction humaine. Préserver des guillemets, du contexte ou des notes peut suffire à reconnaître un élève. Les indicateurs de confiance sont absents pour les règles et pour les prédictions spaCy dépourvues de probabilité calibrée. L'administrateur contrôle le répertoire du modèle installé.
