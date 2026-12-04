export const profiles: Record<string, string> = {
  copies: "Correction de copies",
  bulletins: "Bulletins scolaires",
  familles: "Courriers aux familles",
  administratif: "Documents administratifs",
  statistiques: "Statistiques collectives",
  maximal: "Protection maximale",
};
export const types: Record<string, string> = {
  ELEVE: "Élève",
  PERSONNE: "Personne",
  PARENT: "Responsable légal",
  ENSEIGNANT: "Enseignant",
  INE: "Identifiant INE",
  COMPTE: "Compte scolaire",
  EMAIL: "Adresse électronique",
  TELEPHONE: "Téléphone",
  ADRESSE: "Adresse postale",
  NAISSANCE: "Date de naissance",
  DATE: "Date",
  AGE: "Âge",
  DUREE: "Durée",
  ETABLISSEMENT: "Établissement",
  CLASSE: "Classe",
  GROUPE: "Groupe",
  MEDICAL: "Information médicale",
  FAMILLE: "Situation familiale",
  DISCIPLINE: "Discipline",
  ADMINISTRATIF: "Identifiant administratif",
  INDIRECT: "Identification indirecte",
  LIEU: "Lieu",
};
export const modes: Record<string, [string, string]> = {
  A: ["Masquage strict", "Supprime les passages retenus."],
  B: [
    "Pseudonymisation",
    "Attribue des références cohérentes, restaurables dans la session.",
  ],
  C: [
    "Attributs perturbés",
    "Perturbe certains attributs avec un budget de confidentialité. Le texte libre reste à vérifier.",
  ],
  D: [
    "Traitement exclusivement local",
    "Masque les passages sensibles et réserve le résultat au poste local.",
  ],
};
