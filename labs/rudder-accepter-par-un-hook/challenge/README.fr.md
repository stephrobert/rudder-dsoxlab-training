# Challenge : Accepter la machine attendue, et elle seule

## La situation

`web-01.lab` et `web-02.lab` viennent d'être réinstallées. Chacune a envoyé son
inventaire, et les deux attendent d'être acceptées. L'équipe attend
`web-01.lab`. Personne ne sait d'où vient `web-02.lab`.

L'équipe veut que les machines attendues soient acceptées sans clic, et que
toutes les autres restent en attente. Le critère est l'empreinte du certificat
de l'agent : un nom de machine se copie, une propriété se déclare.

Si vous suivez ce lab dans l'espace de formation (TUI), la session est déjà
ouverte sur `rudder.lab`. Sinon, lancez le lab :
`dsoxlab run rudder-accepter-par-un-hook`. Depuis le serveur, `ssh web-01.lab`
et `ssh web-02.lab` ouvrent une session sur les agents. `curl`, `jq` et
`openssl` sont installés.

L'interface s'ouvre à `https://10.10.150.11/rudder`, avec le compte `admin` et
le mot de passe `Admin-Rudder-Lab`. Elle ne sert qu'à créer le compte API.
N'acceptez aucune machine à la main.

## Ce que vous devez obtenir

1. Un hook dans `/opt/rudder/etc/hooks.d/node-inventory-received-pending/`
   accepte `web-01.lab`, d'après l'empreinte du certificat de son agent.
2. `web-02.lab` reste en attente, y compris quand elle renvoie son inventaire.
3. Si `web-01.lab` est retirée du serveur, elle est acceptée de nouveau à son
   inventaire suivant, sans clic.
4. Le hook utilise un compte API à lui, `hook-acceptation`, avec une date de
   fin. Il ne lit jamais le jeton système `/var/rudder/run/api-token-header`.

## Les repères

- Un hook doit appartenir à `root` et être exécutable. Sinon, Rudder l'ignore
  sans laisser de trace.
- Rudder lance le hook avec la variable `RUDDER_NODE_ID`. L'empreinte, elle, se
  calcule depuis le certificat que rend `GET /nodes/pending?include=full`.
- Finissez en `32` quand vous refusez : `webapp.log` en garde une trace. Un hook
  qui accepte sur erreur accepte n'importe qui le jour où l'API tombe.
- Attendez une quinzaine de secondes entre deux gestes sur les nodes : le
  serveur redémarre un service après chaque node retiré ou accepté.
- Si vous recommencez de zéro, `dsoxlab reset rudder-accepter-par-un-hook`
  remet les deux machines en attente.

## Comment vous saurez que ça marche

Sur `web-01.lab`, renvoyez l'inventaire, puis lisez la liste des nodes
acceptés sur le serveur :

```bash
ssh web-01.lab sudo rudder agent inventory
```

Quelques secondes plus tard, la liste des nodes acceptés de l'interface
contient `web-01.lab`, et `web-02.lab` attend toujours d'être acceptée.

Les tests relisent l'état des deux machines par l'API, font renvoyer son
inventaire à `web-02.lab`, retirent `web-01.lab` du serveur et attendent que
votre hook l'accepte de nouveau.

```bash
dsoxlab check rudder-accepter-par-un-hook
```
