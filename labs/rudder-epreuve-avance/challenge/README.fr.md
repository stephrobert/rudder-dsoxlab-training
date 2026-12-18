# Épreuve : Rudder avancé

## La situation

L'équipe des bases de données veut que Rudder tienne le nombre maximal de
connexions de PostgreSQL sur ses serveurs. Aujourd'hui, seul `web-01.lab` est
dans le groupe Rudder `Bases de données`. Chaque serveur du groupe doit pouvoir
recevoir sa propre valeur, sans qu'on touche à la technique.

Aucune technique intégrée ne fait ce travail : vous l'écrivez, vous la testez,
puis vous la déposez sur le serveur par l'API.

Un autre souci est arrivé cette nuit. Sur les deux serveurs web, la purge des
fichiers temporaires des applications ne se fait plus : le fichier
`/etc/cron.d/purge-applis` a disparu, et Rudder ne le remet pas. Avant que la
règle qui le posait soit supprimée, quelqu'un avait exporté son archive.

Le serveur fait tourner Rudder 9.2.2. Son interface s'ouvre à
`https://10.10.150.11/rudder`, avec le compte `admin` et le mot de passe
`Admin-Rudder-Lab`.

Si vous suivez ce lab dans l'espace de formation (TUI), la session est déjà
ouverte sur `poste-rudder.lab`, la machine jetable. Sinon, lancez le lab :
`dsoxlab run rudder-epreuve-avance`. Vous y trouvez :

- `rudderc` et la bibliothèque de méthodes dans `/opt/rudder-lib/tree` ;
- le certificat du serveur dans `~/rudder.pem` ;
- le jeton d'un compte API en écriture dans `~/.rudder-jeton`, sous la forme
  d'un en-tête `X-API-Token: …` ;
- l'archive de la règle supprimée, exportée par l'API, dans
  `~/sauvegardes/regle-supprimee.zip`.

L'API répond à `https://rudder.lab/rudder/api/latest`. Depuis cette session,
`ssh web-01.lab` et `ssh web-02.lab` vous connectent aux agents. Votre compte a
les droits `sudo` sur le poste et sur les agents.

## Ce que vous devez obtenir

1. Le serveur liste une technique d'identifiant `pg_connexions`, avec un
   paramètre nommé `connexions`. Elle installe le paquet `postgresql`, écrit
   la valeur du paramètre dans le fichier
   `/etc/postgresql/17/main/conf.d/connexions.conf`, sur la ligne
   `max_connections = <valeur>`, et relance le service `postgresql` quand ce
   fichier change. PostgreSQL lit ce fichier avec le compte `postgres` : le
   fichier doit lui être lisible.
2. Une directive fondée sur `pg_connexions` et une règle visent le groupe
   `Bases de données`. Elles sont actives.
3. Après un run, PostgreSQL emploie **120** connexions sur `web-01.lab`. Ni
   `web-02.lab` ni `rudder.lab` ne reçoivent ce réglage. Attention :
   `rudder.lab` fait tourner son propre PostgreSQL.
4. La valeur vient de la propriété `pg_connexions` du node, et jamais d'un
   nombre écrit dans la directive. Si cette propriété change, PostgreSQL
   emploie la nouvelle valeur au run suivant, sans autre intervention.
5. La règle supprimée cette nuit est de retour, **avec son identifiant
   d'origine**, sa directive et son groupe. Le fichier de purge est de nouveau
   sur les deux agents, et Rudder le répare s'il est modifié.
6. Le dossier `~/pg_connexions`, sur le poste, contient votre `technique.yml`
   et au moins un cas de test dans `tests/`. `rudderc test` passe sur votre
   technique, et votre cas de test **échoue** si la technique écrit une autre
   valeur que celle de son paramètre.

Ne réglez rien à la main sur les agents : c'est Rudder qui doit le faire. À la
fin, tous les objets doivent exister ensemble : la technique, sa directive, sa
règle et la règle revenue.

L'épreuve est réussie à partir de 80 % des contrôles de la correction.
Certains points sont éliminatoires : les points 1, 3 et 5. S'il en manque un,
l'épreuve échoue, quel que soit le score.

## Les repères

- PostgreSQL donne la valeur qu'il emploie, pas celle du fichier :

  ```bash
  sudo runuser -u postgres -- psql -tAc 'SHOW max_connections'
  ```

  Un cas de test se joue en root : il emploie la même commande, sans `sudo`.
- Une propriété qu'une directive emploie doit exister sur chaque node que vise
  la règle.
- Une restauration large remet aussi dans leur état d'avant les objets créés
  depuis. Prenez la voie la plus étroite, et relisez l'objet après.
- La correction défait une partie du travail pour voir si Rudder la refait :
  elle change la propriété de `web-01.lab`, puis remet sa valeur, et elle
  modifie le fichier de purge. Elle dure plusieurs minutes.

## Comment vous saurez que ça marche

Sur `web-01.lab`, lancez un run, puis lisez la valeur qu'emploie PostgreSQL :

```bash
sudo rudder agent run
sudo runuser -u postgres -- psql -tAc 'SHOW max_connections'
```

Puis lancez la correction :

```bash
dsoxlab check rudder-epreuve-avance
```
