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
- Les labs installent Rudder depuis `apt/9.2.2/`, et non plus `apt/9.2/`. Ce
  dernier ne garde que la dernière version de la branche : à la sortie de la
  9.2.3, l'installation de la 9.2.2 aurait échoué.
- Les cours d'installation du serveur et de l'agent disent dans quel cas
  `apt update` rend `100` quand la clé du dépôt manque, et dans quel cas il
  rend `0`.
- Le cours de `rudder-monter-de-version` fait pratiquer le retour du serveur en
  9.2.1, après le challenge et sans note.
- `dsoxlab clean rudder-monter-de-version` échouait quand web-01.lab et
  web-02.lab n'avaient pas d'agent, par exemple juste après le nettoyage de
  `rudder-enregistrer-un-agent`. Il laisse maintenant ces machines sans agent.
