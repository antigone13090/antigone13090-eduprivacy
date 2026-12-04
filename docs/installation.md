# Installer et démarrer

## Linux natif

Le lancement natif permet à EduPrivacy de joindre directement un serveur llama.cpp sur la boucle locale de la machine. Installer Python 3.12 et son module venv, puis le moteur OCR et la langue française. Sur Debian/Kali, les paquets OCR s’installent ainsi :

```bash
sudo apt install tesseract-ocr tesseract-ocr-fra
tesseract --list-langs
```

La sortie doit contenir `fra`. Si Python 3.12 est fourni par un environnement séparé, pointer explicitement le script vers celui-ci :

```bash
PYTHON=python3.12 bash scripts/install.sh
.venv/bin/python -m backend.privacy --init "$HOME/.local/state/eduprivacy"
bash scripts/demarrer.sh
```

L’initialisation crée le registre de budget pour ce poste. Réexécuter la commande sur un registre intact conserve son solde. Garder la même installation et le même registre pour tous les destinataires. Conserver la clé associée et protéger le volume par chiffrement disque. Si le budget est épuisé, limiter les travaux aux modes sans publication différentielle. Ne pas supprimer le registre pour continuer.

## Windows

Installer Python 3.12 avec le lanceur `py`, puis Tesseract et les données de langue française. Ajouter le répertoire de Tesseract au PATH, rouvrir le terminal et vérifier `tesseract --list-langs`. Décompresser l’archive dans le dossier utilisateur. Double-cliquer sur **Installer-Windows.cmd**. Depuis PowerShell, dans ce même dossier, initialiser le budget une fois :

```powershell
.\.venv\Scripts\python.exe -m backend.privacy --init "$env:USERPROFILE\.local\state\eduprivacy"
```

Double-cliquer ensuite sur **Demarrer-Windows.cmd**. Les scripts sont fournis pour validation sur le poste cible. Les droits du compte Windows et les ACL du volume doivent isoler le registre et sa clé.

## Docker Compose et serveur d’établissement

Depuis la racine du dépôt, sur un poste disposant de Docker Compose :

```bash
docker compose build
docker compose run --rm eduprivacy python -m backend.privacy --init /data/registre
docker compose up -d
```

Ouvrir http://127.0.0.1:8765 sur l’hôte. Arrêt : `docker compose stop`. Conserver le volume `budget` entre mises à jour. Le conteneur utilise un utilisateur sans privilège, un système de fichiers en lecture seule et un réseau interne. La boucle locale à l’intérieur du conteneur désigne ce conteneur. Pour tester le Qwen de votre poste sur le port 8092, choisir l’installation native.

Sur un serveur réservé à un évaluateur, garder la publication HTTP sur boucle locale et utiliser le tunnel SSH de l’établissement, par exemple `ssh -L 8765:127.0.0.1:8765 utilisateur@serveur`. Ouvrir ensuite l’adresse locale habituelle. Les comptes, l’authentification SSH, la protection des sauvegardes et la revue d’exploitation relèvent de l’établissement.

## Après installation, travailler hors ligne

Les actifs web et toutes les règles sont locaux. Pour préparer une installation sans Internet, depuis un poste du même système, de la même architecture et de la même version Python :

```bash
python3.12 -m pip download --only-binary=:all: -r requirements.txt -d roues
PIP_NO_INDEX=1 PIP_FIND_LINKS="$PWD/roues" PYTHON=python3.12 bash scripts/install.sh
```

Préparer Tesseract et son modèle français via le gestionnaire de paquets avant déconnexion. Les options NER et LLM nécessitent également leurs modèles installés préalablement.

## NER français et Qwen facultatifs

Pour enrichir la détection, installer le modèle de reconnaissance d’entités sur le poste :

```bash
.venv/bin/python -m pip install -r requirements-ner.txt
export EDUPRIVACY_NER_MODEL="$(.venv/bin/python -c 'from pathlib import Path; import fr_core_news_sm; print(Path(fr_core_news_sm.__file__).parent / "fr_core_news_sm-3.8.0")')"
bash scripts/demarrer.sh
```

Pour connecter Qwen au moyen de l’API compatible OpenAI de llama.cpp, démarrer le modèle sur le poste, puis lancer EduPrivacy avec l’autorisation administrative :

```bash
EDUPRIVACY_ALLOW_LLM=1 bash scripts/demarrer.sh
```

Dans **IA locale**, saisir `http://127.0.0.1:8092` et l’alias chargé, par exemple `qwen38-35b-abliterated`. Avec Ollama, utiliser `http://127.0.0.1:11434` et le nom du modèle disponible. La revue complémentaire se lance à la demande pendant le contrôle d’un document. Elle peut proposer des erreurs. Le modèle reçoit le texte du document à analyser. Vérifier la configuration et les journaux du démon avant de l’activer.

## Diagnostic

| Symptôme | Action |
|---|---|
| Port 8765 occupé | Fermer l’instance précédente et relancer l’application. |
| OCR indisponible | Vérifier le binaire et la présence de `fra`. Si les données sont installées séparément, définir `TESSDATA_PREFIX` vers leur répertoire. |
| Mode C ou statistiques bloqués dès le premier essai | Vérifier le dossier choisi, la clé, les permissions et l’initialisation. Si le registre est endommagé, suspendre les publications et contacter son responsable. |
| Mise en page perdue dans l’export | La sortie du pilote est un TXT. Les tableaux deviennent du texte tabulé. Garder l’original dans son emplacement initial. |
| Modèle local indisponible | Vérifier son nom exact, son port et l’activation administrative. La détection standard et la correction manuelle restent disponibles. |
