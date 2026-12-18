# Challenge : Une durée de bannissement SSH par site

## La situation

Les serveurs SSH du parc reçoivent des essais de mots de passe en continu.
fail2ban lit les journaux, repère les adresses qui échouent trop souvent et
les bannit pour une durée donnée. L'équipe veut l'imposer par Rudder, avec une
durée propre à chaque site : une heure ici, un jour là. Vous écrivez la
technique sur la machine jetable et vous l'essayez avec `rudderc`. Son dépôt
sur le serveur viendra plus tard.

Pour en savoir plus sur fail2ban : [Fail2ban](https://www.stephane-robert.info/docs/securiser/reseaux/fail2ban/).

Si vous suivez ce lab dans l'espace de formation (TUI), la session est déjà
ouverte sur `poste-rudder.lab`. Sinon, lancez le lab :
`dsoxlab run rudder-ecrire-une-technique`. Votre compte a les droits `sudo`.

Le dépôt Git `~/bannissement` est prêt. Il contient un `.gitignore` qui écarte
`target/`, et deux cas de test : `tests/une-heure.yml` (3600 secondes) et
`tests/un-jour.yml` (86400 secondes). Il n'a pas encore de technique.

## Ce que vous devez obtenir

Une technique `technique.yml`, **commitée** dans `~/bannissement`, qui :

1. a l'identifiant `bannissement_ssh` et un paramètre `duree_bannissement`,
   la durée en secondes, et se construit avec `rudderc build` ;
2. installe le paquet `fail2ban` ;
3. tient le fichier `/etc/fail2ban/jail.d/bannissement.local`, qui ne contient
   que ces deux lignes :

   ```ini
   [sshd]
   bantime = <la valeur de duree_bannissement>
   ```

4. fait relire sa configuration à fail2ban quand ce fichier change, et
   seulement dans ce cas ;
5. remet le fichier et la durée si quelqu'un les change à la main.

## Les repères

- fail2ban dit lui-même la durée qu'il emploie :
  `sudo fail2ban-client get sshd bantime`.
- fail2ban refuse un fichier où `bantime` apparaît deux fois dans `[sshd]`.
- La commande d'essai est
  `sudo rudderc test -l /opt/rudder-lib/tree <cas>`, lancée dans
  `~/bannissement`. Elle applique vraiment la technique à la machine.
- Les cas fournis ne vérifient que la durée finale. Lisez aussi le résultat
  de chaque méthode dans `target/<cas>.json`.
- Un travail non commité ne compte pas.

## Comment vous saurez que ça marche

Lancez les deux cas fournis l'un après l'autre, puis l'un d'eux une seconde
fois. Après chaque passage, lisez la durée employée par fail2ban. Au dernier
passage, aucune méthode ne doit être en `result_repaired`.

```bash
dsoxlab check rudder-ecrire-une-technique
```

Les tests clonent votre dépôt dans un dossier neuf. Ils y jouent la technique
avec des durées qu'ils choisissent, puis la rejouent après avoir changé le
fichier à la main.
