# Challenge : Enregistrer un agent Rudder et lire son premier run

## La situation

Le serveur Rudder tourne sur `rudder.lab` (`10.10.150.11`). Son interface
s'ouvre à `https://10.10.150.11/rudder`, avec le compte `admin` et le mot de
passe `Admin-Rudder-Lab`. Le réseau `10.10.150.0/24` est autorisé.

La machine `web-01.lab` (`10.10.150.12`) doit entrer dans le parc. Elle n'a
pas encore d'agent. La machine `web-02.lab` est celle du cours : elle ne
fait pas partie de ce challenge.

Si vous suivez ce lab dans l'espace de formation (TUI), la session est déjà
ouverte sur `rudder.lab`. Sinon, lancez le lab : `dsoxlab run rudder-enregistrer-un-agent`.
Depuis cette session, `ssh web-01.lab` vous connecte à `web-01.lab`. Votre
compte a les droits `sudo` sur les trois machines.

## Ce que vous devez obtenir

1. Sur `web-01.lab`, le paquet `rudder-agent` en version **9.2.2**
   (`9.2.2-debian13`), installé depuis le **dépôt officiel de Rudder**, dont
   la clé a été vérifiée.
2. L'agent de `web-01.lab` désigne `rudder.lab` comme serveur.
3. Le serveur a **accepté** `web-01.lab`, après que vous avez vérifié qu'il
   s'agit bien de cette machine.
4. Le serveur a reçu un rapport de `web-01.lab` envoyé **après le début du
   lab**.
5. Le reste du parc n'a pas bougé : `web-02.lab` n'est ni accepté ni en
   attente, et l'agent du serveur rend toujours compte.

## Les repères

Le serveur n'accepte aucune machine de lui-même. Une machine qui a envoyé
son inventaire attend votre décision.

Avant d'accepter, comparez ce que l'interface affiche avec ce que la
machine dit d'elle-même.

Si vous avez enregistré `web-02.lab` pendant le cours, terminez le
nettoyage du cours avant de lancer les tests.

## Comment vous saurez que ça marche

Les tests lisent le paquet, son origine et le serveur désigné sur
`web-01.lab`. Ils demandent ensuite à l'API du serveur l'état de chaque
node et la date de leur dernier run.

```bash
dsoxlab check rudder-enregistrer-un-agent
```
