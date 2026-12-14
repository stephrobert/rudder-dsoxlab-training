# Challenge : Dépanner un agent Rudder qui ne rend plus compte

## La situation

Le parc compte trois nodes acceptés : `rudder.lab` (le serveur lui-même),
`web-01.lab` et `web-02.lab`. Depuis le début du lab, le serveur ne reçoit
plus rien de `web-01.lab` : la date de son dernier rapport ne bouge plus.

L'interface s'ouvre à `https://10.10.150.11/rudder`, avec le compte `admin`
et le mot de passe `Admin-Rudder-Lab`.

Si vous suivez ce lab dans l'espace de formation (TUI), la session est déjà
ouverte sur `rudder.lab`. Sinon, lancez le lab : `dsoxlab run rudder-diagnostiquer-un-agent-muet`.
Depuis cette session, `ssh web-01.lab` vous connecte à `web-01.lab`. Votre
compte a les droits `sudo` sur les trois machines.

## Ce que vous devez obtenir

1. La cause de la panne trouvée et corrigée, sur le serveur ou sur l'agent.
2. Un run de `web-01.lab` qui se termine sans ligne en erreur et envoie son
   rapport.
3. Ce rapport reçu par le serveur.
4. Le reste du parc intact : `web-02.lab` et l'agent du serveur rendent
   toujours compte.

Ne supprimez pas `web-01.lab` du serveur pour le réenregistrer : trouvez ce
qui bloque.

## Les repères

Suivez la chaîne du cours, maillon par maillon : l'agent tourne-t-il,
connaît-il son serveur, le joint-il, est-il dans un réseau autorisé, le
serveur le reconnaît-il encore ? Le run de l'agent nomme souvent la piste.

Si vous avez laissé une panne du cours sur `web-02.lab`, terminez le
nettoyage du cours avant de lancer les tests.

## Comment vous saurez que ça marche

Les tests comparent la clé de `web-01.lab` à celle que le serveur attend.
Ils forcent ensuite un run sur `web-01.lab` et sur `web-02.lab`, et
demandent à l'API du serveur la date du dernier rapport reçu.

```bash
dsoxlab check rudder-diagnostiquer-un-agent-muet
```
