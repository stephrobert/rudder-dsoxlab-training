# Challenge : La technique d'un collègue ne tient pas sa promesse

## La situation

Un collègue a commencé une technique pour les serveurs web du parc. Elle doit
fixer le nom que lighttpd annonce dans l'en-tête `Server` de ses réponses, au
lieu de sa version. Le nom vient d'un paramètre, pour qu'il change d'un site à
l'autre. Il est parti en disant « c'est fait, le test est vert ». Ce n'est pas
fait.

Si vous suivez ce lab dans l'espace de formation (TUI), la session est déjà
ouverte sur `poste-rudder.lab`. Sinon, lancez le lab :
`dsoxlab run rudder-verifier-et-tester-une-technique`. Votre compte a les droits
`sudo`.

lighttpd tourne sur la machine jetable, avec sa configuration d'origine. Le
dépôt Git `~/annonce` contient la technique du collègue, `technique.yml`, et
son test, `tests/annonce.yml`.

## Ce que vous devez obtenir

La promesse de la technique : **appliquée avec une valeur de `nom_serveur`,
elle fait annoncer cette valeur par lighttpd dans l'en-tête `Server`**.

Dans `~/annonce`, **commités** :

1. une technique `technique.yml` qui garde l'identifiant `nom_annonce` et le
   paramètre `nom_serveur`, se construit avec `rudderc build`, et tient sa
   promesse ;
2. un cas de test `tests/annonce.yml` qui passe sur votre technique, et qui
   échoue sur une technique qui ne tient pas la promesse ;
3. ce même cas laisse la machine comme il l'a trouvée : après lui, aucun
   fichier ajouté dans `/etc/lighttpd/conf-enabled/`, et lighttpd annonce de
   nouveau son nom d'origine.

## Les repères

- Pour lire le nom que lighttpd annonce :
  `curl -s -o /dev/null -w '%header{server}' http://localhost/`.
- La commande d'essai est `sudo rudderc test -l /opt/rudder-lib/tree annonce`,
  lancée dans `~/annonce`. Elle applique vraiment la technique à la machine.
- Un travail non commité ne compte pas.

## Comment vous saurez que ça marche

```bash
dsoxlab check rudder-verifier-et-tester-une-technique
```

Les tests clonent votre dépôt dans un dossier neuf. Ils remettent lighttpd à
neuf avant chaque essai. Ils jouent votre technique avec un nom qu'ils
choisissent et demandent à lighttpd ce qu'il annonce. Ils lancent votre cas
sur votre technique, puis sur deux techniques abîmées qu'ils gardent pour eux.
Enfin, ils regardent ce que votre cas a laissé sur la machine.
