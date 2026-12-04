# Rapport d’acceptation du pilote — 1er décembre 2026

**69 tests Python réussis**, aucun échec, aucun test ignoré dans l’exécution avec le modèle OCR français. Une alerte de dépréciation de Starlette concerne le client de test HTTPX. **Trois scénarios Playwright réussis** sur un serveur FastAPI réel, dans un groupe également compté par le runner Node (4 entrées réussies au total).

| Série exécutée | Résultat et périmètre |
|---|---|
| Extraction, 23 tests | Texte, CSV, XLSX, DOCX, PDF texte, OCR français sur images et PDF numérisé ; structures cachées ou non gérées et erreurs signalées |
| Détection et transformations, 9 tests | Plages, typage, masquage, correction, pseudonymes et contrôle des cas ambigus |
| Mécanismes de confidentialité, 15 tests | Bruit discret, domaine catégoriel, dates, validation, composition, accès concurrents et refus après altération du registre |
| API, 15 tests | Sessions distinctes, restriction D, conservation des notes, export lié à l’aperçu relu, politiques administratives, budget intersessions, contrôle HTTP, client de modèle testé avec un serveur local de test |
| Fichiers d’exemple, 7 tests | Chacun des sept documents livrés passe de ses octets d’origine à un TXT effectivement téléchargé ; l’identité complète est remplacée et la valeur 15 conservée |
| Parcours navigateur | Import TXT, ajout manuel d’un passage après un emoji, pseudonymisation, note 17/20 conservée, téléchargement réellement relu et restauration exacte |
| Statistiques dans le navigateur | Publication d’un indicateur à partir de dix lignes fictives avec confirmation explicite |
| Navigation mobile | Guide et réglages experts à 390 pixels. Aucune erreur JavaScript ou requête HTTP hors origine observée sur l’ensemble de la session testée |
| Installation Linux | Installation dans un venv Python 3.12 depuis les paquets épinglés, vérification des dépendances par pip check et exécution d’Uvicorn avec le frontend compilé |
| Évaluation scientifique | Corpus scolaire et deux configurations de détection dans evaluation/*.json. Calibration simulée du bruit et portée des garanties dans mecanismes.md |

## Reproduire les essais

Depuis le répertoire du projet sur Linux, après installation des prérequis, de Tesseract et de la langue française :

```bash
.venv/bin/python -m pip install -r requirements-test.txt
.venv/bin/python -m pytest -q
.venv/bin/python -m evaluation.calibrage
cd frontend
npm ci
npx playwright install chromium --only-shell
npm run build
npm run test:e2e
```

Environnement de validation : Debian GNU/Linux 13 x86-64, Python 3.12.14, pytest 8.4.2, Playwright Node 1.56.1, Chromium headless 141.0.7390.37. Le modèle OCR français de tessdata_fast a été fourni par TESSDATA_PREFIX. SHA-256 du fichier fra.traineddata : `ced037562e8c80c13122dece28dd477d399af80911a28791a66a63ac1e3445ca`.

## Échecs rencontrés et périmètre restant

Un lancement en imposant le wrapper Chromium système a échoué avant l’ouverture du navigateur car son exécutable cible manquait. L’exécution avec le navigateur Playwright installé a réussi. Le premier scan fictif de développement a révélé une erreur OCR sur une adresse électronique et un refus sur sa version PDF. Les exemples livrés comprennent un scan lisible et les contrôles d’échec utilisent des cas distincts. La relecture contre l’original reste nécessaire.

Windows natif, construction et exécution Docker, serveur d’établissement multiutilisateur, instance réelle de Qwen, poste Kali de l’utilisateur, exhaustivité de la détection sur documents réels et audit de sécurité indépendant n’ont pas été validés. L’observation réseau du navigateur concerne les parcours exercés. Les tests de distributions ne constituent pas une preuve formelle du code exécuté.
