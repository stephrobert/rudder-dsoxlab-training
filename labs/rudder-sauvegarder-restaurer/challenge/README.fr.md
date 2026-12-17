# Challenge : Remettre une règle supprimée, puis sauvegarder le serveur

## La situation

Ce matin, le fichier `/etc/consignes-exploitation.txt` de `web-01.lab` ne donne
plus la bonne équipe d'astreinte. Quelqu'un l'a modifié à la main, et Rudder ne
l'a pas corrigé : la règle `Consignes d'exploitation`, qui le tenait, a disparu
cette nuit.

Depuis, l'équipe a continué à travailler. Elle a créé la règle
`Bannière de connexion` et changé la description de la règle
`Message d'équipe`. Ces changements doivent rester.

Le serveur Rudder n'a jamais été sauvegardé. Une fois la règle revenue, faites
une première sauvegarde complète, et copiez-la sur une autre machine.

L'interface s'ouvre à `https://10.10.150.11/rudder`, avec le compte `admin`
et le mot de passe `Admin-Rudder-Lab`.

Si vous suivez ce lab dans l'espace de formation (TUI), la session est déjà
ouverte sur `rudder.lab`. Sinon, lancez le lab :
`dsoxlab run rudder-sauvegarder-restaurer`. Depuis cette session,
`ssh web-01.lab` vous connecte à l'agent. Votre compte a les droits `sudo` sur
les trois machines.

## Ce que vous devez obtenir

1. La règle `Consignes d'exploitation` est revenue avec **le même
   identifiant** qu'avant sa suppression. Elle est active.
2. Elle garde la directive et le groupe qu'elle avait.
3. Sur `web-01.lab`, le fichier `/etc/consignes-exploitation.txt` est de
   nouveau correct après un run.
4. La règle `Bannière de connexion` existe toujours, et la description de
   `Message d'équipe` est toujours `Texte validé par l'équipe d'exploitation`.
5. Le fichier `/root/reponse-suppression.txt`, sur `rudder.lab`, nomme qui a
   supprimé la règle et à quelle heure, sur deux lignes :

   ```text
   auteur=<nom affiché dans le journal>
   heure=<HH:MM, en UTC, comme le journal l'affiche>
   ```

   À la place de `heure=`, vous pouvez donner le commit Git de la suppression :
   `commit=<identifiant>`.
6. Le dossier `/root/sauvegarde-rudder/` contient les six fichiers de la
   leçon : `annuaire.ldif`, `base.dump`, `depot-et-cles.tar.gz`, `etc.tar.gz`,
   `apache-rudder.conf` et `VERSION`. La sauvegarde est faite **après** la
   restauration.
7. Seul `root` peut lire la sauvegarde : le dossier, chacun de ses fichiers, et
   les archives `/root/sauvegarde-rudder.tar` et
   `/root/sauvegarde-rudder.tar.gpg` si vous les créez.
8. Sur `web-01.lab`, le fichier `/home/ansible/sauvegarde-rudder.tar.gpg`
   contient l'archive du dossier `sauvegarde-rudder/`, chiffrée avec
   `gpg --symmetric` et le mot de passe `Sauvegarde-Rudder-Lab`.

## Les repères

- Recréer la règle à la main lui donne un nouvel identifiant : le point 1
  échoue.
- Une restauration large remet aussi ce qui a suivi la suppression dans son
  état d'avant : le point 4 échoue. Si c'est arrivé, repartez du début avec
  `dsoxlab reset rudder-sauvegarder-restaurer`.
- Pendant la sauvegarde, les services du serveur sont arrêtés. Relancez-les et
  attendez que l'interface réponde avant de lancer la correction.
- Dans un vrai parc, le mot de passe du chiffrement ne se range ni sur le
  serveur, ni avec la copie. Il est donné ici pour que la correction puisse
  ouvrir la copie.

## Comment vous saurez que ça marche

Relisez la règle dans l'interface et comparez son identifiant à celui du
journal. Sur `web-01.lab`, lancez un run et lisez le fichier :

```bash
sudo rudder agent run
cat /etc/consignes-exploitation.txt
```

Les tests relisent la règle, le journal, chaque fichier de la sauvegarde et
leurs droits, puis déchiffrent la copie sur `web-01.lab` :

```bash
dsoxlab check rudder-sauvegarder-restaurer
```
