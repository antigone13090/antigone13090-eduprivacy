# Modèle de menace du pilote

## Périmètre

Un enseignant utilise un compte privé sur un poste à jour. Le navigateur, le système, le responsable qui installe les dépendances, le registre du budget et le moteur local éventuel sont de confiance. Les fichiers, leur mise en forme, leur texte et les suggestions d’un modèle sont des entrées non fiables. Les élèves ne doivent pas avoir accès au compte de l’opérateur. Le pilote accepte exclusivement des données inventées.

| Actif ou événement | Contrôle inclus | Risque résiduel à instruire |
|---|---|---|
| Fichier bureautique avec contenu invisible | Extraction sélective et refus des structures non prises en charge. Reconstruction d’un TXT en mémoire | Fidélité de l’extraction, OCR, symboles et tableaux à comparer à l’original |
| Ré-identification d'un élève | Détection française, liste de classe facultative, surlignage et correction humaine | Une anecdote, une graphie inhabituelle ou un cumul d’indices peut désigner une seule personne |
| Autre page web ouverte sur le poste | API locale, restrictions d’origine et d’hôte, jeton de session | Les extensions du navigateur, les programmes locaux et un compte compromis peuvent lire les données |
| Instructions écrites dans une copie | Pas de code exécuté depuis le texte, rendu échappé, propositions du modèle vérifiées côté serveur | Le modèle peut omettre des noms ou suggérer des passages sans pertinence |
| Collecte par un modèle tiers | Aucune intégration distante. Vérification complémentaire facultative sur boucle locale | Le démon local, ses extensions, journaux et mises à jour relèvent de l’administrateur |
| Documents ou associations conservés | Traitement en mémoire, expiration de session, export explicite du texte validé | Swap, sauvegardes du système, extensions, téléchargements et presse-papiers dépendent du poste |
| Accumulation de sorties statistiques | Budget persistant commun à l’installation et réutilisation en mémoire du dernier aperçu identique | Réinstallation, restauration d’anciennes sauvegardes et installations concurrentes exigent une gouvernance commune |
| Analyseur de PDF ou OCR trop gourmand | Limites d’entrée et processus d’extraction séparé avec délai | Un processus séparé ne constitue pas un bac à sable de sécurité. Réserver un compte sans privilèges et maintenir les bibliothèques à jour |
| Perte de la clé ou du registre | Opérations différentielles refusées si état inutilisable | Stocker la clé et le registre sur un volume chiffré, restreindre les sauvegardes et prévenir leur retour en arrière |

## Hypothèses d’exploitation

Une machine par périmètre de budget, un seul processus applicatif, réseau de confiance limité au poste, pas de partage HTTP sur le LAN. Pour un serveur, réserver une session système isolée à l’évaluateur et accéder par un tunnel authentifié. Un serveur accessible à toute une salle requiert une authentification institutionnelle, une isolation multi-utilisateur et une revue de disponibilité supplémentaires. Une personne ayant le contrôle du système peut lire la RAM, modifier le code ou effacer un budget. Le pilote ne protège pas contre cet administrateur.
