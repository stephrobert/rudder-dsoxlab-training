# Challenge : Appliquer une première règle

## La situation

L'équipe web veut un cache Redis sur ses deux serveurs, `web-01.lab` et
`web-02.lab`. Elle prépare aussi un serveur FTP avec `vsftpd`, mais ne veut
pas encore le déployer : la directive doit exister, prête à servir, sans
toucher aucune machine.

L'interface s'ouvre à `https://10.10.150.11/rudder`, avec le compte `admin`
et le mot de passe `Admin-Rudder-Lab`.

Si vous suivez ce lab dans l'espace de formation (TUI), la session est déjà
ouverte sur `rudder.lab`. Sinon, lancez le lab : `dsoxlab run rudder-premiere-regle`.
Depuis cette session, `ssh web-01.lab` et `ssh web-02.lab` vous connectent
aux agents. Votre compte a les droits `sudo` sur les trois machines.

## Ce que vous devez obtenir

1. Une directive fondée sur la technique **Packages**, qui veut le paquet
   `redis-server` présent.
2. Une règle **activée** qui applique cette directive à `web-01.lab` et à
   `web-02.lab`, par un groupe.
3. `redis-server` installé, et son service `redis-server` actif, sur les deux
   agents.
4. Cette règle conforme à 100 % dans Rudder.
5. Une seconde directive **Packages**, qui veut le paquet `vsftpd` présent,
   rattachée à **aucune** règle. `vsftpd` ne doit être installé sur aucun des
   deux agents.

N'installez rien à la main : c'est Rudder qui doit le faire.

## Les repères

Le cours montre la chaîne entière avec `tinyproxy`. Si vous avez laissé la
règle ou la directive du cours en place, terminez d'abord le nettoyage du
cours.

## Comment vous saurez que ça marche

Les tests lisent les directives, les règles et la conformité dans l'API du
serveur. Ils forcent un run sur les deux agents et sur le serveur, puis
regardent `dpkg-query` et `systemctl` sur les agents.

```bash
dsoxlab check rudder-premiere-regle
```
