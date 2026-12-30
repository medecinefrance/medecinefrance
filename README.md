# Médecine France, fiches urgences adultes

Le site se met à jour tout seul, 1 à 2 minutes après chaque enregistrement ici.

## Où est quoi

- `fiches/` : les fiches. Un dossier = une spécialité.
- `scores/` et `formules/` : les calculateurs.
- `historique.json` : mémoire des dates. Ne pas supprimer ni modifier.
- Le reste fait tourner le site.

## Ajouter une fiche

1. Ouvre le dossier de la spécialité, puis « Add file », « Create new file ».
2. Nomme-la, par exemple `Colique nephretique.md`. Pour une nouvelle spécialité, pars de `fiches/` et écris `Urologie/Colique nephretique.md`.
3. Colle le modèle ci-dessous, remplis, puis « Commit changes ».

Pour modifier une fiche : ouvre-la, clique sur le crayon, puis « Commit changes ». Ne change plus le nom du fichier ensuite : c'est l'adresse de la fiche.

Ce dépôt est public : les brouillons n'apparaissent pas sur le site, mais on peut les lire ici. Jamais de donnée de patient.

## Modèle de fiche

Tu peux aussi copier `fiches/Exemple/fiche-test.md`.

    ---
    titre: Colique néphrétique
    motifs: Douleur abdominale
    tags: AINS, lithiase
    statut: brouillon
    note: Dose de kétoprofène corrigée
    ---

    > [!danger] À faire tout de suite
    > Texte de l'encadré rouge.

    ## Une section

    Texte, listes, tableaux. Lien vers une autre fiche : [[Hyperkaliémie]]

`statut` : `brouillon` (n'apparaît pas sur le site) ou `validée` (en ligne, avec la date du jour).
`note` est facultative : elle s'affiche en premier dans la mise à jour. Sans note, le site indique seul les sections ajoutées, modifiées ou supprimées.

Blocs disponibles : `[!danger]`, `[!dose]`, `[!piege]`, `[!appel]`, `[!sortie]`, `[!note]`.
Un encadré `[!danger]` placé en premier s'affiche tout en haut de la fiche.

## Ajouter un score ou une formule

1. Copie `scores/CURB-65.md` ou `formules/Calcémie corrigée.md`, renomme la copie et change le texte.
2. Enregistre (« Commit changes »). S'il y a une erreur, elle est expliquée dans l'onglet « Actions » et le site ne change pas.

- Critère d'un score : `- Libellé : points`. Pour un choix unique, mets un titre `### Âge` au-dessus de ses réponses.
- Interprétation : `- 0-1 : vert : texte` (vert, orange, rouge, neutre). Tous les totaux possibles doivent être prévus.
- Calcul : `Nom (unité) = ...` avec `+ - * / ( )` et `racine()`. L'exemple est recalculé à chaque fois.
- Dans une fiche, `[[CURB-65]]` fait un lien vers le score.


Pour un score ou une formule, la ligne `specialite: Pneumologie` le range dans la bonne spécialité.

Dans une fiche, chaque titre `##` devient une section repliable. La première est ouverte à l'arrivée : mets-y l'essentiel.

