# Documents, extraction et relecture

L’import fabrique une représentation textuelle en mémoire. La validation porte sur cette représentation. Le téléchargement est un nouveau fichier texte UTF-8. Il contient exclusivement le résultat affiché après traitement. Aucun fichier bureautique source ne sert de modèle à l’export. La mise en page, les illustrations, les données EXIF, les propriétés du document et les noms d’onglets sont abandonnés.

| Entrée | Contenu proposé pour relecture | Motifs de blocage ou limites |
|---|---|---|
| Texte collé, TXT | Texte Unicode. Un TXT doit être encodé en UTF-8, avec ou sans BOM. | Source vide, texte trop long ou caractères de contrôle non autorisés. |
| CSV | Champs et en-têtes présentés par lignes, colonnes séparées par une tabulation. Lecture des guillemets et des séparateurs virgule, point-virgule et tabulation. | Nombre de colonnes variable, syntaxe invalide signalée par le parseur, encodage illisible. Le TXT obtenu ne constitue pas un classeur à rouvrir dans Excel. |
| DOCX | Paragraphes, cellules textuelles, en-têtes, pieds de page, notes de bas de page et notes de fin. Les fragments d’un mot séparés par des styles sont réunis. | Champs, objets, images, commentaires, suivi des modifications, texte marqué comme masqué, relations externes et parties Word non reconnues entraînent un refus. Les métadonnées et miniatures sont écartées. |
| XLSX | Valeurs des cellules des feuilles visibles dans l’ordre du classeur, avec titres génériques « Feuille 1 », etc. Dates Excel interprétées par openpyxl. | Lignes, colonnes ou feuilles masquées, formules, erreurs de cellule, commentaires, images, filtres, liens et extensions non gérées empêchent l’import. La mise en forme d’affichage des nombres est abandonnée. Vérifier particulièrement les zéros initiaux des identifiants. |
| PDF texte | Toutes les pages sont rendues localement à 200 points par pouce. Pour un flux texte simple, comparaison du texte natif avec l’OCR du rendu après suppression des espaces. | Divergence sur une page texte simple, OCR incertain ou vide, chiffrement, annotations, calques déclarés, formulaires, certaines actions et objets interactifs bloquent l’ensemble. |
| PDF scanné ou mixte | OCR sur le rendu de chaque page graphique. Un ancien calque OCR invisible n’est jamais recopié dans l’export. | Les pages sans texte lisible, y compris les pages blanches, bloquent l’import. Une page en échec interdit toute restitution partielle. |
| PNG, JPEG, TIFF, BMP, WebP | OCR sur les pixels d’une image fixe, après correction de l’orientation EXIF et composition sur fond blanc. | Animation, plusieurs images, image trop grande ou OCR incomplet détecté. Préférer un scan droit et net. Écriture manuscrite et tableaux complexes requièrent une transcription manuelle vérifiée. |

## Vérifier avant de valider

1. Ouvrir le fichier original dans son lecteur local et comparer chaque page, colonne et cellule utile au texte importé. Vérifier en priorité les noms composés, chiffres, accents, signatures et textes de marge.
2. En cas d’omission ou d’ordre de lecture ambigu, annuler. Produire une copie simplifiée dont le contenu a été relu, puis la réimporter. Ne pas effacer une alerte en validant un extrait incomplet.
3. Vérifier ensuite les détections dans l’application. Une bonne transcription peut toujours contenir une identité que le détecteur ne reconnaît pas.
4. Relire le texte avant/après, notamment les indices de ré-identification propres à l’établissement. Seul le texte protégé validé est destiné à être exporté.

La confiance de Tesseract est un critère de refus local. Un mot reconnu sous le seuil de 65 bloque l’import. Ce seuil ne détecte pas un mot entièrement oublié et ne représente pas une probabilité d’absence de fuite. Le contrôle automatisé de l’exhaustivité reste partiel. La représentation ne décrit pas les personnes sur les photographies, les graphiques, les diagrammes ou les signatures non textuelles.

## Limites d’exploitation

- **Fichier** de 8 Mio maximum, texte résultant de 150 000 caractères maximum. La limite appliquée par l’API peut être plus stricte.
- **Office** accepte au plus 500 entrées ZIP, 32 Mio après décompression au total et 12 Mio par entrée. Le contrôle des parties XML refuse notamment DTD, entités déclarées et relations externes.
- **Classeur** limité à 5 000 lignes et 128 colonnes par feuille, et à 60 000 cellules dans les rectangles utilisés cumulés.
- **PDF** de 24 pages maximum, rendu ou image limité à 14 millions de pixels.
- **Exécution** dans un processus enfant local avec délai maximal de 100 secondes. Sous Linux, limite par processus de 1 Gio d’espace virtuel, temps CPU borné et vidage mémoire de plantage désactivé. L’OCR utilise des flux mémoire et s’arrête après 18 secondes par appel. Ces contrôles ne constituent pas une isolation système complète.
- **OCR** nécessite Tesseract et le modèle français. Vérification par `tesseract --list-langs`. Pour une installation personnalisée, `TESSDATA_PREFIX` désigne le répertoire contenant `fra.traineddata`. Un administrateur peut choisir les langues installées avec `EDUPRIVACY_OCR_LANG`, par exemple `fra+eng`. Aucun téléchargement de modèle pendant l’import.

## Essai reproductible

Depuis la racine du dépôt, après installation des dépendances de test et du modèle français, exécuter `python -m pytest -q tests/test_extract.py`. Le jeu d’essai comprend notamment une image synthétique accentuée (`corpus/scan-fictif.png`), un PDF texte, un scan PDF et des cas de blocage. Les essais OCR français sont indiqués comme ignorés lorsque le modèle manque.
