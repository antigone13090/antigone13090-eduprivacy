# Architecture du pilote

Le navigateur communique en même origine avec un processus FastAPI/Uvicorn. Le serveur livre les actifs React précompilés. La configuration monoposte utilise un seul worker. Les jetons aléatoires de session restent dans l’onglet et les données du document dans la mémoire du serveur. L’inactivité entraîne l’expiration de la session au bout de 30 minutes. Le registre de confidentialité persiste séparément.

| Module | Responsabilité |
|---|---|
| backend/app.py | Filtre d’hôte et d’origine, sessions, politique, validation des plages, comparaison, export TXT, orchestration |
| backend/extract.py | Validation de l’entrée, sous-processus de décodage, extraction document et OCR local |
| backend/detect.py | Règles françaises, dictionnaire et liste locale, intégration NER, fusion des passages, masquage et restitution |
| backend/privacy.py | Tirages discrets sécurisés, composition, registre transactionnel et agrégations centrales |
| backend/local_llm.py | Client HTTP sur boucle locale, sans redirection ni outil, citations contrôlées dans le texte source |
| frontend/src | Accueil, importation, vérification, modes, comparaison, export, statistiques, IA et guide |

## Paramètres de déploiement

| Variable | Effet |
|---|---|
| EDU_PRIVACY_STATE | Dossier parent du registre de budget. Utiliser le même dossier que pour l’initialisation. |
| EDUPRIVACY_LOCAL_EXPORT=0 | Désactive le téléchargement TXT sur le serveur. |
| EDUPRIVACY_STATS=0 | Désactive les publications de statistiques. |
| EDUPRIVACY_ALLOW_LLM=1 | Autorise l’utilisation explicite d’un serveur IA de boucle locale. |
| EDUPRIVACY_LLM_PORTS | Liste des ports autorisés séparés par des virgules. Valeurs initiales : 8092, 11434, 8080. |
| EDUPRIVACY_NER_MODEL | Chemin absolu vers les poids du modèle NER local. |
| TESSDATA_PREFIX | Chemin facultatif vers les données OCR. |

Ces paramètres sont des choix de l’administrateur du processus. Le serveur HTTP n’expose aucune commande de remise à zéro du budget. Les identifiants de session isolent les onglets ; une machine partagée avec des processus non fiables exige d’autres protections. Les notes officielles et le système d’information de l’établissement ne sont jamais ouverts en écriture.

Les journaux d’accès Uvicorn sont désactivés dans les lanceurs fournis. Le poste hôte et son navigateur peuvent toutefois conserver des données via les téléchargements, le cache système ou le swap. Les purges en RAM libèrent les références applicatives sans garantie d’effacement physique. Voir le modèle de menace et le rapport de tests pour les frontières effectivement exercées.
