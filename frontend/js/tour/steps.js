/**
 * Étapes du guide d'utilisation, dans l'ordre d'affichage.
 *  - target : sélecteurs CSS testés dans l'ordre, le premier élément visible est mis en évidence ;
 *             null = bulle centrée, sans zone mise en évidence.
 *  - text   : **gras** accepté, rien d'autre.
 */
export const STEPS = [
  {
    title: "Bienvenue",
    target: null,
    text: "Ce guide présente les étapes pour **convertir un résultat** et le copier dans le LIS. "
      + "Utilisez les flèches du clavier ou les boutons. Le bouton **Aide** le relance à tout moment.",
  },
  {
    title: "1. Choisir le gabarit",
    target: ["#profile"],
    text: "Sélectionnez le gabarit prévu par le laboratoire. Il règle le **repère de colonne 1**, "
      + "la largeur des lignes et les caractères autorisés.",
  },
  {
    title: "2. Charger un PDF",
    target: ["#drop"],
    text: "Glissez le PDF reçu dans cette zone, ou cliquez dessus pour le choisir. "
      + "Cochez **Lire les tableaux** si le résultat est présenté sous forme de tableau.",
  },
  {
    title: "3. Ou coller un email",
    target: ["#input"],
    text: "Collez ici le texte de l'email, puis relisez-le. Un caractère **�** à la place d'un accent "
      + "signifie que la lettre est perdue dans le document d'origine : corrigez le mot à la main.",
  },
  {
    title: "4. Convertir",
    target: ["#convert"],
    text: "Cliquez sur **Convertir** (ou **Ctrl + Entrée**). Le résultat s'affiche dans la colonne de droite.",
  },
  {
    title: "5. Vérifier la référence",
    target: [".refbar"],
    text: "La référence trouvée dans le texte (« Votre référence : … ») s'affiche ici. "
      + "**Comparez-la avec le dossier ouvert dans le LIS.** Le bouton Copier la place dans le presse-papiers.",
  },
  {
    title: "6. Contrôler le résultat",
    target: [".editor"],
    text: "Chaque ligne commence par le repère de colonne 1, avec 13 lignes maximum par bloc. "
      + "Le texte reste modifiable. Une **alerte rouge ou orange** sous le texte signale un problème : "
      + "un nombre absent ne doit jamais être ignoré.",
  },
  {
    title: "7. Copier tout le texte",
    target: ["#copy"],
    text: "**Copier pour AS/400** copie tout le texte d'un coup. "
      + "S'il y a plusieurs blocs, vous pouvez aussi les copier un par un : voir l'étape suivante.",
  },
  {
    title: "8. Copier bloc par bloc",
    target: ["#blocks", "#copy"],
    text: "Quand le résultat compte **plusieurs blocs**, la barre **Copier par bloc** apparaît au-dessus de ce bouton. "
      + "Cliquez sur **1**, **2**, **3**… pour copier un bloc et le coller dans le LIS, puis passez au suivant. "
      + "**Copier le bloc suivant** enchaîne dans l'ordre, et un **✓** marque les blocs déjà copiés. "
      + "Cette barre n'apparaît qu'après une conversion de plus de 13 lignes.",
  },
  {
    title: "9. Coller et relire",
    target: null,
    text: "Collez le texte dans le LIS à l'endroit prévu, enregistrez, puis **relisez** : nombres, unités, conclusion. "
      + "Ne validez jamais sans cette relecture.",
  },
  {
    title: "10. Vider",
    target: ["#clear"],
    text: "Après chaque dossier, cliquez sur **Vider** pour effacer le texte de l'écran. "
      + "Traitez **un seul patient à la fois**.",
  },
];