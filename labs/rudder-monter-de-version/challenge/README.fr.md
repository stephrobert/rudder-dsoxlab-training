# Challenge : Monter le parc en 9.2.2 sans perdre de rapports

## La situation

Le serveur `rudder.lab` et les deux agents `web-01.lab` et `web-02.lab` sont
en Rudder 9.2.1. La 9.2.2 est sortie, et l'équipe veut monter tout le parc
aujourd'hui. Le serveur n'a jamais été sauvegardé en 9.2.1 : si la montée
tourne mal, il n'y a pas de retour possible.

L'interface s'ouvre à `https://10.10.150.11/rudder`, avec le compte `admin`
et le mot de passe `Admin-Rudder-Lab`.

Si vous suivez ce lab dans l'espace de formation (TUI), la session est déjà
ouverte sur `rudder.lab`. Sinon, lancez le lab :
`dsoxlab run rudder-monter-de-version`. Depuis cette session,
`ssh web-01.lab` et `ssh web-02.lab` vous connectent aux agents. Votre compte a
les droits `sudo` sur les trois machines. La source `apt` de chaque machine
pointe sur `apt/9.2.1/`.

## Ce que vous devez obtenir

1. Le dossier `/root/sauvegarde-9.2.1/` contient une sauvegarde complète du
   serveur en 9.2.1, faite **avant** sa montée : les six fichiers de la leçon
   d'exploitation (`annuaire.ldif`, `base.dump`, `depot-et-cles.tar.gz`,
   `etc.tar.gz`, `apache-rudder.conf` et `VERSION`).
2. Sur `rudder.lab`, `rudder-server`, `rudder-agent` et `rudder-relay` sont en
   `9.2.2-debian13`, et `rudder server health` réussit.
3. Le serveur a joué un run depuis sa montée.
4. Sur `web-01.lab` et `web-02.lab`, `rudder-agent` est en `9.2.2-debian13`, et
   Rudder accepte les rapports qu'ils envoient.
5. Le dossier `/root/sauvegarde-9.2.2/` contient une nouvelle sauvegarde
   complète, faite **après** la montée du serveur.

## Les repères

- Une sauvegarde faite après la montée ne vous ramène pas en 9.2.1 : Rudder ne
  restaure une sauvegarde que sur la version qui l'a produite.
- À la question sur `main.conf`, gardez votre fichier.
- `rudder server health` peut répondre OK pendant que les rapports des agents
  sont refusés.
- Un `apt install` sur un agent dont la source n'a pas changé réussit sans
  rien monter. Seule la version installée le dit.
- Une sauvegarde arrête des services et désactive l'agent : relancez-les après.
- Si vous recommencez de zéro, `dsoxlab reset rudder-monter-de-version` remet
  le parc en 9.2.1. La descente prend quelques minutes.

## Comment vous saurez que ça marche

Sur chaque machine, lisez la version installée :

```bash
dpkg-query -W rudder-agent
```

Dans l'interface, la page de chaque node donne la date de son dernier run :
elle doit être postérieure à sa montée. Les tests lisent les versions et le
journal `/var/log/dpkg.log`, relisent les deux sauvegardes, puis lancent un
run sur chaque agent.

```bash
dsoxlab check rudder-monter-de-version
```
