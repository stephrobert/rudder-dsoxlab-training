# Journal des modifications

Les changements notables de ce catalogue sont consignés ici. Le format suit
[Keep a Changelog](https://keepachangelog.com/fr/1.1.0/), et ce catalogue suit
le [versionnage sémantique](https://semver.org/lang/fr/).

**Ce qu'une version veut dire ici.** Un catalogue n'est pas une bibliothèque :
un incrément MINEUR ajoute des labs, un CORRECTIF corrige un énoncé ou un test
sans changer ce qu'un lab prouve, et un incrément MAJEUR renomme ou retire des
labs, ce qui casse la progression déjà enregistrée des apprenants.

## [Non publié]

### Ajouté

- Neuf labs guidés sur Rudder 9.2.2 : installer le serveur, enregistrer un
  agent, dépanner un agent muet, appliquer une première règle, cibler par
  groupe, régler un conflit de propriétés, gérer des utilisateurs, déployer un
  fichier modèle, vérifier une machine sans la modifier.
- `scripts/valider-labs.py`, qui joue chaque lab dans les deux sens et
  enregistre son verdict.
- `dsoxlab reset` remet en marche un agent désactivé ou arrêté, dans tous les
  labs.
- La CI vérifie que la leçon de chaque lab répond en ligne.
- La table des labs des README, générée par `scripts/gen_catalog.py`.
- Les contrôles du dépôt : solutions chiffrées, secrets, indices, liens,
  écriture, verdicts commités à part.

### Corrigé

- L'installation de Rudder par les labs échouait sur une Debian minimale quand
  l'apprenant n'avait pas commencé par le premier lab : la recette lisait
  l'empreinte de la clé avec `gpg` sans installer `gnupg`.
