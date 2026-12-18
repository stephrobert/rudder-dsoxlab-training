# Challenge : Livrer memcached_lab 1.1 par le pipeline

## La situation

Le dépôt `~/techniques` porte deux techniques, `memcached_lab` et `motd_lab`,
toutes deux en version 1.0. Il est poussé sur la forge de la machine jetable
(`apprenant/techniques`), avec deux branches : `main` et `livraison`.

Le workflow `.forgejo/workflows/techniques.yml` tourne à chaque push. Il
enchaîne trois jobs pour chaque technique :

- `verifier` lance `rudderc check` ;
- `tester` lance `rudderc test` sur la machine jetable ;
- `deposer` construit l'archive et l'envoie au serveur, avec le jeton du
  secret `RUDDER_DEPOT`.

Le serveur sert les deux techniques en 1.0. La directive « Memcached web-01 »
emploie `memcached_lab` 1.0 avec `memoire` à 64, dans une règle qui ne vise
que web-01.

Le workflow a été écrit vite, et il a trois défauts :

- il dépose depuis toutes les branches, `main` comprise ;
- il dépose sans regarder ce que le serveur sert déjà ;
- son étape « Relire » passe même quand le dépôt a échoué.

Si vous suivez ce lab dans l'espace de formation (TUI), la session est déjà
ouverte sur `poste-rudder.lab`. Sinon, lancez le lab :
`dsoxlab run rudder-developper-une-technique`.

## Ce que vous devez obtenir

1. `memcached_lab` gagne un paramètre `connexions`, qui règle l'option `-c`
   de `/etc/memcached.conf`. Cette version, la 1.1 ou le numéro suivant, est
   livrée par le pipeline depuis `livraison`. Ce que sert le serveur est le
   contenu du commit.
2. Le test de `memcached_lab` contrôle la mémoire **et** les connexions. Il
   doit échouer si la technique n'emploie plus l'un de ses paramètres.
3. La directive « Memcached web-01 » emploie la nouvelle version avec
   `memoire` à 128 et `connexions` à 2048. Après un run, memcached tourne sur
   web-01 avec `-m 128` et `-c 2048`. web-02 n'a toujours pas memcached.
4. Le workflow corrigé :
   - ne dépose rien depuis une autre branche que `livraison` ;
   - ne réécrit jamais une version déjà servie : si le serveur sert le même
     numéro avec un autre contenu, le job échoue sans rien déposer ;
   - échoue quand le serveur n'a pas pris la version, par exemple avec un
     jeton qui ne peut que lire.
5. `motd_lab` ne bouge pas sur le serveur.
6. Aucun jeton n'apparaît dans un commit.

## Les repères

- Les techniques fournies portent un `id` fixe sur chaque paramètre et chaque
  élément. Sans `id`, `rudderc` en tire de nouveaux à chaque construction, et
  deux constructions du même fichier ne se ressemblent plus. Donnez-en un à
  ce que vous ajoutez : `cat /proc/sys/kernel/random/uuid` en fournit un.
- Lire ce que memcached a chargé : `ssh web-01.lab ps -o args= -C memcached`.
- La forge répond sur `http://localhost:3000/api/v1/`. L'en-tête de votre
  jeton est dans `~/.forge-entete` :
  `curl -sS -H @$HOME/.forge-entete http://localhost:3000/api/v1/repos/apprenant/techniques/actions/runs`.
- Le journal d'un job : `…/repos/apprenant/techniques/actions/jobs/<id>/logs`.
  Les `id` des jobs d'un run sont dans `…/actions/runs/<id>/jobs`.
- L'API de Rudder : `curl --cacert ~/rudder.pem -H @$HOME/.rudder-jeton https://rudder.lab/rudder/api/latest/…`.
- Une version entière se télécharge par
  `GET /archives/export?techniques=memcached_lab/1.1`. Une archive vide veut
  dire que le serveur ne sert pas cette version.

## Comment vous saurez que ça marche

```bash
dsoxlab check rudder-developper-une-technique
```

Le contrôle dure deux à trois minutes. Il lit la version de la directive, puis
compare ce que sert le serveur avec le dernier commit de `livraison` qui
touche la technique. Il joue le test de `memcached_lab`, puis le rejoue sur
des copies où un paramètre n'est plus employé.

Pour éprouver le workflow, il copie votre dépôt dans `apprenant/controle-lab`,
avec son propre secret. Sur cette copie, il pousse une version sur une
branche d'essai puis sur `main`, pousse deux fois un même numéro avec deux
contenus, puis pousse avec un jeton qui ne peut que lire. Il retire la copie
à la fin. Les numéros qu'il emploie (`90.x`) restent sur le serveur.
