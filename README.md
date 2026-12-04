# EduPrivacy

Atelier local de protection de documents scolaires, destiné aux essais sur données fictives. Un enseignant importe un fichier, corrige les passages détectés, compare l’original à la sortie et télécharge un nouveau fichier texte. Les notes officielles restent dans le document source. Le pilote comprend aussi des statistiques collectives bruitées.

## Démarrer sur Linux

Prérequis : Python **3.12** avec venv. Pour les images et les PDF, installer Tesseract avec le français. Le premier téléchargement des dépendances nécessite Internet. Depuis le répertoire contenant ce README :

```bash
bash scripts/install.sh
.venv/bin/python -m backend.privacy --init "$HOME/.local/state/eduprivacy"
bash scripts/demarrer.sh
```

Ouvrir **http://127.0.0.1:8765** si le navigateur ne s’ouvre pas. L’interface compilée est incluse. Ni Node ni Qwen ne sont nécessaires pour ce parcours.

## Essayer en trois minutes

1. Ouvrir **Documents**, choisir **Bulletins scolaires**, puis importer `corpus/exemples/bulletin.docx`.
2. Charger `corpus/exemples/liste-eleves.txt` dans la liste locale. Comparer les passages repérés au fichier original et ajouter les oublis, y compris les occurrences isolées du prénom.
3. Choisir la pseudonymisation, comparer les deux versions et vérifier que la note **15/20** est intacte. Valider et télécharger le TXT. La restitution des références se fait dans la même session.
4. Essayer `bulletin-scan.pdf` pour l’OCR. Pour une moyenne fictive, ouvrir **Statistiques**, entrer une note par élève pour un groupe fixe d’au moins dix élèves et confirmer la publication. Le budget de démonstration est partagé entre les publications.
5. Fermer la session à la fin de l’essai. Supprimer vous-même les téléchargements devenus inutiles.

## Documentation

| Besoin | Document |
|---|---|
| Installer sur Linux, Windows ou en conteneur ; brancher Qwen | [Installation rapide](docs/installation.md) |
| Utiliser les profils, les quatre modes et la correction manuelle | [Guide enseignant](docs/utilisation.md) |
| Comprendre les formats, l’OCR et les refus | [Formats acceptés](docs/formats.md) |
| Examiner le serveur local et les paramètres administrateur | [Architecture](docs/technique.md) |
| Comparer l’article original et les propositions de Qwen | [Analyse des sources](docs/sources.md) |
| Examiner les calculs, les adjacences et le budget | [Mécanismes](docs/mecanismes.md) |
| Consulter les résultats mesurés | [Évaluation du détecteur](docs/evaluation.md) · [Rapport de tests](docs/tests.md) |
| Préparer la revue de sécurité et de protection des données | [Menaces](docs/menaces.md) · [Cadre d’usage](docs/cadre.md) · [Checklist DPO](docs/validation-etablissement.md) |
| Examiner la distribution et les évolutions | [Licences](docs/dependances.md) · [Roadmap](docs/roadmap.md) |

Le document entier conserve un risque d’identification par le contexte. Un TXT pseudonymisé doit rester dans le cadre d’utilisation validé par l’établissement. Le mode C protège certains attributs sous les hypothèses documentées. Le module statistique travaille sur des sorties collectives. La taille minimale du groupe et la relecture restent indispensables.

## Développement

```bash
python -m pip install -r requirements-test.txt
python -m pytest -q
cd frontend
npm ci
npm run build
```

Pour les tests navigateur, voir le rapport. Le code original est sous [licence MIT](LICENSE). L’archive de livraison contient les sources et un fichier Git bundle avec leur historique. Le bundle s’ouvre avec `git clone eduprivacy.bundle eduprivacy-git`. Le projet est prêt à être examiné avant une éventuelle publication GitHub.
