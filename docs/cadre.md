# Décision d’usage en établissement

Le périmètre de cette livraison est un **pilote sur documents entièrement fictifs**. L’autorisation d’utiliser de vraies copies, des bulletins ou des dossiers administratifs relève de l’établissement. Le référent numérique peut tester le fonctionnement et documenter les flux. La direction identifie le responsable de traitement compétent et recueille l’avis du délégué à la protection des données (DPD/DPO).

## Trois situations concrètes

| Situation | Conduite à tenir |
|---|---|
| Démonstration avec un bulletin inventé de toutes pièces | Utiliser le corpus livré et comparer le texte avant/après. Une opposition, un nom réel fourni par un enseignant ou un identifiant récupéré dans l’ENT changerait la nature de l’essai. |
| Projet d’aide à la correction sur copies réelles | Définir la finalité et la nécessité, limiter les champs, prévoir la relecture et maintenir l’enseignant responsable de l’évaluation. Vérifier les conditions de mise en service ci-dessous. |
| Partage d’un texte protégé ou de statistiques | Examiner finalité, destinataires et risques de réidentification. Pour une IA grand public, le cadre ministériel limite les entrées aux données pouvant être rendues publiques ; un pseudonyme, un prénom supprimé ou un budget ε affiché ne constitue pas cette vérification. |

Le cadre ministériel publié en juin 2025 couvre les usages pédagogiques et administratifs. Il demande de limiter les données utilisées, de respecter l’accord du responsable du traitement et de conserver un regard critique sur les sorties. La CNIL rappelle le rôle de l’enseignant dans l’évaluation individuelle. Les notes synthétiques ou agrégées du prototype servent à illustrer des tendances. [Cadre d’usage, en particulier pp. 9–13 du PDF](https://www.education.gouv.fr/sites/default/files/2025-06/l-ia-en-ducation-cadre-d-usage-440685.pdf) · [FAQ de la CNIL destinée aux enseignants](https://www.cnil.fr/fr/enseignant-usage-systeme-ia).

## Checklist de validation

À renseigner pour le **déploiement prévu**. Conserver les preuves dans l’espace administratif habilité. Une fiche par usage permet par exemple de traiter séparément bulletins et dossiers de santé.

| Responsable | Vérification à documenter | Preuve attendue |
|---|---|---|
| Direction et DPO | Identifier le responsable de traitement selon le type d’établissement, la finalité, les catégories de personnes, la base juridique et les destinataires. Si des données de santé sont envisagées, examiner également la condition applicable de l’article 9 RGPD et les habilitations. | Fiche de traitement au registre, décision datée et périmètre autorisé. |
| DPO et équipe métier | Évaluer la nécessité de manipuler des documents réels et de recourir à un modèle local. Une activité peut souvent se faire avec une consigne et un exemple inventé. | Justification par champ et exclusion des usages superflus. |
| Direction et DPO | Évaluer les risques pour les personnes. L’article 35 impose une AIPD si un risque élevé est probable. La CNIL estime qu’en principe les usages scolaires de l’IA concernant des mineurs appellent cette analyse. | AIPD contextualisée, mesures, risques résiduels et décision. Examiner la consultation préalable prévue par l’article 36 si nécessaire. |
| Administrateur | Cartographier les flux jusqu’au navigateur, à l’OCR, au serveur de modèle éventuel, aux exportations et sauvegardes. Vérifier sur le poste cible les accès, l’écoute réseau, le chiffrement des supports, les extensions du navigateur et les journaux du modèle. | Schéma réel, tests documentés sans données d’élèves, liste des agents habilités. |
| Administrateur et direction | Fixer les règles d’accès et de maintien du registre des dépenses de confidentialité, de sauvegarde cohérente, d’effacement des exports et de fermeture des sessions. | Procédure avec responsables, délais et exercice de restauration. |
| Métier et DPO | Tester sur un corpus représentatif et autorisé. Mesurer les omissions par catégorie, les homonymes, les noms atypiques, les récits familiaux et les pages OCR dégradées. Prévoir une relecture qui compare aussi l’original à la transcription. | Rapport indépendant, erreurs documentées et critères d’arrêt. |
| Direction | Informer personnes et représentants selon le traitement, indiquer contact et exercice des droits, organiser le traitement des incidents et le retrait immédiat d’un outil défaillant. | Notice et consignes accessibles aux agents. |
| Direction et équipe numérique | Qualifier le rôle du système et sa destination au titre du règlement IA. Un composant de protection de données et un système utilisé pour évaluer les acquis peuvent relever de situations différentes. Toute évolution vers l’évaluation individuelle appelle une nouvelle analyse, notamment article 6 et annexe III du règlement. | Revue de la destination, usage autorisé, formation et supervision humaine. |

Références : [CNIL, déployer un système d’IA dans l’éducation](https://www.cnil.fr/fr/education-mise-en-place-systeme-ia) · [RGPD, notamment articles 5, 6, 9, 12–14, 25, 30, 32, 35–36](https://eur-lex.europa.eu/eli/reg/2016/679/oj/fra) · [Règlement européen sur l’IA](https://eur-lex.europa.eu/eli/reg/2024/1689/oj/fra).

## Apprécier les informations qui subsistent

Un texte peut désigner une seule personne par la combinaison d’un événement rare et d’une classe même si tous ses noms sont remplacés. Vérifier si une personne peut être isolée, rapprochée d’un autre jeu de données ou si l’on peut inférer un renseignement la concernant. La réversibilité d’une table d’identités et les informations que connaît déjà le destinataire comptent dans cette analyse. Le traitement sur un ordinateur local réduit certaines expositions ; l’accès physique au poste et la circulation d’un export sont des flux distincts à maîtriser. [CNIL, anonymisation et pseudonymisation](https://www.cnil.fr/fr/recherche-scientifique-hors-sante-enjeux-et-avantages-de-lanonymisation-et-de-la-pseudonymisation).

**Décision à archiver.** Indiquer la version logicielle évaluée, la configuration, les usages autorisés, les destinataires, le nom des personnes habilitées à décider et la date de réexamen. Une mise à jour des modèles, l’extension vers un serveur mutualisé ou le changement de destinataire justifie une nouvelle revue.
