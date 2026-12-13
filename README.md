# Suivi des conseils municipaux

Site test de suivi citoyen, indépendant et non affilié aux mairies, pour quatre communes de l'agglomération grenobloise (Gières, Saint-Martin-d'Hères, La Tronche et Grenoble) et pour Grenoble-Alpes Métropole.

Pour chaque conseil municipal : l'essentiel en une phrase par décision, le détail au clic (résumé, vote, lien vers le document de la mairie), puis le reste de l'ordre du jour.

## Avertissements

- Les résumés sont rédigés par une IA à partir des documents publiés par les mairies. Ils peuvent contenir des erreurs : le document d'origine, en lien dans chaque détail, fait foi.
- Quand le résultat d'un vote n'est pas lisible ou pas publié, c'est indiqué au lieu d'être deviné.
- Le choix de « l'essentiel » et le classement par thème sont ceux de ce site, pas ceux des mairies.
- Ce site n'est pas un site officiel.

## Organisation

- `index.html` : la page (aucune dépendance à installer).
- `data/<commune>.json` : les données d'une commune, un enregistrement par ligne (`meta`, `session`, `delib`, `essentiel`, `publication`, `arrete`).

Une veille hebdomadaire met à jour les fichiers de données lorsque les mairies publient un nouveau conseil.

## Flux RSS et e-mails

`feed/<commune>.xml` contient l'essentiel des derniers conseils de chaque commune. Après chaque mise à jour des données, lancer `python3 tools/feeds.py` depuis la racine du dépôt : le script régénère les flux et garde dans `feed/state.json` la date de première parution de chaque séance, pour qu'un service d'envoi par e-mail (campagne RSS) n'envoie chaque séance qu'une fois.
