# Mécanismes de confidentialité et périmètre des garanties

Référence scientifique : Y. Tchouka, J.-F. Couchot, D. Laiymani, P. Selles et A. Rahmani, *Intelligent Systems with Applications* 23 (2024), 200416, sections 3.2.1–3.2.3 et figure 6. [Article](https://doi.org/10.1016/j.iswa.2024.200416). La comparaison documentaire complète figure dans [l’analyse des sources](sources.md).

## Ce que l’observateur reçoit

En A, le texte contient des marqueurs de masquage aux emplacements détectés et validés. En B, une même identité peut être suivie dans la session grâce au même pseudonyme, et le rapprochement avec d’autres données peut identifier la personne. En D, le traitement reste local. Ces modes ne confèrent aucune garantie différentielle. En C, les garanties suivantes portent sur les valeurs de champs admissibles dans un schéma donné. Le texte libre, les notes pédagogiques conservées, les types, les positions, le nombre de champs, les échecs de reconnaissance et les omissions éventuelles restent observables. Une personne peut être reconnaissable dans le résultat.

Le modèle local prend le poste enseignant comme détenteur de confiance des valeurs originales. L’observateur de la **sortie** ne voit que la valeur perturbée pour le champ étudié. Si chaque élève doit être protégé aussi vis-à-vis de l’enseignant qui collecte les entrées, cette architecture ne satisfait pas ce modèle. Pour les agrégats, le serveur local est le curateur central de confiance qui lit la table entière. Le texte et la table originaux doivent rester à l’écart de l’observateur.

## Laplace discrète exacte

Sur une grille entière, de diamètre ou sensibilité globale positive Δ, et pour une dépense ε positive, poser q=Δ/(Δ+ε). On tire indépendamment deux géométriques G,H sur {0,1,…} avec P(G=k)=(1−q)q^k. Le bruit Z=G−H suit la Laplace discrète, P(Z=z)=(1−q)q^|z|/(1+q). Les tirages de Bernoulli utilisent q rationnel et des entiers uniformes de secrets.randbelow. La production n’utilise ni graine fixe ni logarithmes ou exponentielles flottants pour échantillonner.

Pour deux valeurs x,x′ sur la grille et une sortie y, le log-rapport est au plus |x−x′| log(1+ε/Δ), par inégalité triangulaire. Comme log(1+t)≤t, il est au plus ε |x−x′|/Δ. C’est une ε-confidentialité métrique pour la distance normalisée |x−x′|/Δ. Elle implique la ε-LDP sur un domaine de diamètre Δ. Pour une requête vectorielle de sensibilité L1 au plus Δ, l’indépendance des bruits donne une somme de log-rapports au plus ε. Saturer ensuite les sorties aux bornes, arrondir, diviser par un effectif public ou représenter les sorties graphiquement sont des post-traitements.

## Mode C, champs scolaires

Pour m champs numériques/catégoriels ou intervalles traités, chacun reçoit e=ε/m. Les huit premiers champs admissibles sont perturbés. Tous les autres champs détectés sont masqués. Chaque répétition dans une liste est un champ distinct. Comparer uniquement des entrées ayant les mêmes champs, types, statut de parsing et, pour les dates, le même ordre de rattachement aux emplacements du texte. Dans ce sous-espace le log-rapport joint est borné par la somme e·dᵢ des distances normalisées, au plus ε. Cet énoncé conditionnel ne porte ni sur la détection ni sur l’intégralité d’un document.

| Champ | Domaine public et normalisation | Sortie |
|---|---|---|
| Âge | Années entières, saturation à [0,110], Δ=110 | Âge perturbé borné |
| Durée | Jours entiers, saturation à [0,365], Δ=365. Semaine de 7 jours, mois conventionnel de 30 jours, heures arrondies au jour le plus proche | Durée perturbée bornée |
| Dates et naissance | Mois civils de janvier 1900 à décembre 2099, 2 399 intervalles mensuels possibles entre les extrêmes, Δ=2 399 | Mois et année reconstruits |
| Niveau de classe | Sept niveaux ordonnés de la 6e à la terminale, distance entre indices divisée par 6 | Niveau sans lettre de division |
| Autres valeurs | Pas de distribution de substitution validée | Marqueur de masquage |

**Chronologie.** L’article trie les événements depuis la date courante, calcule les écarts, perturbe les intervalles et reconstruit les dates. Ici, l’ancre publique fixe est décembre 2099 pour que deux traitements utilisent la même référence publique, y compris pour des dates scolaires futures. Les dates valides sont projetées sur les mois, triées du plus récent au plus ancien et converties en intervalles à partir de cette ancre. Chaque intervalle reçoit sa Laplace discrète de sensibilité 2 399 puis est borné. Les mois sont reconstruits en soustrayant les écarts publiés et en saturant à janvier 1900. L’ordre est conservé au sens large. Les saturations et ex æquo peuvent rendre la chronologie inutilisable pour l’analyse de dates précises. Une permutation de l’ordre des événements attachés aux mots du texte sort de la garantie. Aucune conclusion individuelle ne doit reposer sur ces dates.

**Mécanisme exponentiel.** Avec r un des sept indices scolaires, x le niveau d’entrée, u(x,r)=−|x−r|. La variation de u est au plus |x−x′|, donc au plus 6. On tire r avec des poids q^|x−r|, q=12/(12+e), ce qui équivaut exactement à exp(log(1+e/12)·u). Le tirage énumère **tous** les candidats publics avec poids entiers qui partagent le même dénominateur. Le rapport des poids bruts et celui des constantes de normalisation sont chacun bornés par exp(log(1+e/12)·|x−x′|). Leur produit est au plus exp(e·|x−x′|/6). Ce domaine commun évite qu’un candidat devienne impossible selon le secret. L’article mobilise des caractéristiques géographiques et sanitaires ; elles n’entrent pas dans le modèle des niveaux scolaires.

## Statistiques centrales

L’unité est un élève. Deux tables adjacentes ont les mêmes n élèves et périodes publiques et peuvent différer par toute la ligne d’un seul élève. **La présence et l’absence d’un élève ne sont pas protégées.** Le groupe est constitué hors de l’application, avant consultation des notes, sans sélection sur un attribut privé. Le responsable atteste qu’il a placé une seule contribution par élève et par période. L’application sans identifiants ne peut pas vérifier l’unicité des personnes. Les doublons d’élèves invalident cette calibration. Les notes sont sur 20, les valeurs hors bornes ou manquantes bloquent le calcul. La politique refuse les groupes de moins de 10 ou de plus de 2 000 élèves. Ce seuil est une restriction d’usage, pas un théorème de confidentialité.

| Requête | Fonction avant bruit | Sensibilité L1 sous remplacement | Post-traitement |
|---|---|---:|---|
| Moyenne | Somme des notes arrondies au centième | 2 000 centièmes | Division par 100n et bornage à [0,20] |
| Réussite | Nombre de notes originales ≥10 | 1 | Division par n et conversion en pourcentage |
| Histogramme | Effectifs dans [0,5[, [5,10[, [10,15[, [15,20] | 2, car un élève quitte une case et entre dans une autre | Bornage séparé à [0,n]. La somme peut différer de n |
| Évolution | Vecteur des sommes par période (k=2 à 6) | 2 000k centièmes | k moyennes bornées pour la même cohorte |

La dépense ε d’un histogramme ou d’une série temporelle porte sur **tout le vecteur** avec la sensibilité indiquée. Les notes officielles restent intactes. L’incertitude peut être importante, surtout pour les petits groupes ou les séries longues.

## Publications, conservation et menaces

Le budget d’installation est global et fixé à 4. Il couvre tous les destinataires, sessions, fichiers, versions du même fichier, requêtes textuelles C et statistiques sur le même serveur. Un nouveau tirage consomme le coût choisi (moteur : ¼, ½, 1 ou 2 ; valeur standard 1). Une nouvelle session, un changement de destinataire ou de nom de fichier ne délivre aucun crédit. Lorsque tous les champs sont simplement masqués, aucun tirage n’intervient. Une sortie déjà tirée peut être conservée dans la session puis réaffichée et exportée telle quelle. Un cache basé uniquement sur l’égalité de secrets entre publications pourrait révéler ces égalités. Le registre ne conserve aucune empreinte de note, de texte ni de cohorte.

Chaque tirage intervient **après** validation et débit SQLite en transaction BEGIN IMMEDIATE. Un arrêt après débit peut faire perdre du crédit, jamais accorder un tirage gratuit. Le compteur est authentifié et chiffré par Fernet. Sous Unix le répertoire est privé et les fichiers ont le mode 0600. Seule l’initialisation explicite crée le registre. Clé ou base manquante, verrouillage prolongé, corruption ou budget insuffisant bloquent le tirage. Réexécuter l’initialisation sur un registre valide préserve le solde. Une sortie pour laquelle le registre est indisponible ne doit pas être recalculée.

**Limites opérationnelles.** La clé est à côté de la base et dépend des permissions réelles du système. La suppression intégrale suivie d’une initialisation par un administrateur, la restauration d’un ancien instantané et plusieurs installations indépendantes peuvent contourner cette comptabilité. Avant tout essai institutionnel, désigner un registre unique sous contrôle administratif, retirer aux utilisateurs les accès système, et prévoir un compteur externe monotone si les administrateurs, les clones ou les restaurations font partie du modèle de menace. La configuration monoposte de démonstration n’offre pas cette résistance. Le budget partagé peut être épuisé par un utilisateur local. Les garanties portent sur les valeurs publiées ; elles ne couvrent pas les canaux auxiliaires (journaux du système, activité, temps de réponse).

## Reproduction scientifique

Depuis la racine du dépôt avec les dépendances de test installées :

```sh
python -m pytest -q tests/test_privacy.py
python -m evaluation.calibrage
```

Le test statistique échantillonne la loi de Laplace discrète avec 40 000 tirages et le mécanisme catégoriel avec 20 000 tirages à graines fixes. Les tests vérifient également les bornes des rapports catégoriels sur tout le domaine, la composition concurrente et l’échec fermé sur registre altéré. Les preuves ci-dessus portent sur le modèle explicité ; le succès des tests établit uniquement la concordance des cas testés.

La simulation utilise 30 élèves fictifs, avec des notes de 7 à 18, et 256 tirages indépendants par valeur de ε. Les graines reproductibles appartiennent exclusivement au programme d’évaluation. Les résultats portent sur ce groupe synthétique, sans généralisation à une classe réelle.

| ε | Erreur absolue moyenne de la moyenne (/20) | Erreur absolue moyenne du taux (points de pourcentage) |
|---:|---:|---:|
| 0,25 | 2,509 | 13,828 |
| 0,5 | 1,352 | 8,450 |
| 1 | 0,683 | 5,025 |
| 2 | 0,336 | 2,434 |
