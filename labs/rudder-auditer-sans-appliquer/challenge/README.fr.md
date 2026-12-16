# Challenge : Réduire la durée des journaux sur un seul serveur

## La situation

Un portail tourne sur `web-01.lab` et `web-02.lab`. Ses journaux doivent être
gardés 30 jours. Aujourd'hui, `web-01.lab` les garde 7 jours et `web-02.lab`
90 jours.

Une collègue a tout préparé dans Rudder, puis elle a laissé la règle
désactivée. Elle vous prévient : une enquête est en cours sur `web-02.lab`, et
elle a besoin des 90 jours. Si cette machine passe à 30 jours, les journaux les
plus anciens seront effacés.

Vous devez activer la règle, corriger `web-01.lab`, et garder un œil sur
`web-02.lab` sans la modifier.

L'interface s'ouvre à `https://10.10.150.11/rudder`, avec le compte `admin`
et le mot de passe `Admin-Rudder-Lab`.

Si vous suivez ce lab dans l'espace de formation (TUI), la session est déjà
ouverte sur `rudder.lab`. Sinon, lancez le lab :
`dsoxlab run rudder-auditer-sans-appliquer`. Depuis cette session,
`ssh web-01.lab` et `ssh web-02.lab` vous connectent aux agents. Votre compte
a les droits `sudo` sur les trois machines.

## Ce que vous devez obtenir

1. Sur `web-02.lab`, l'agent vérifie le fichier `/etc/logrotate.d/portail`,
   mais ne le modifie pas : il garde ses 90 jours.
2. Sur le serveur Rudder, la règle montre que ce fichier n'est pas conforme sur
   `web-02.lab`.
3. Sur `web-01.lab`, le fichier garde 30 jours de journaux. Si quelqu'un le
   modifie à la main, le run suivant le corrige.
4. La directive reste en mode Enforce : d'autres serveurs vont s'en servir.

## Les repères

- La règle `Journaux du portail` est déjà créée, mais désactivée. Elle applique
  la directive `rotation portail` au groupe `Serveurs web`, qui contient les
  deux machines.
- Ne changez ni le contenu de la directive, ni le groupe.
- L'agent de chaque machine lance un run toutes les 5 minutes, sans vous
  attendre. Réfléchissez à l'ordre de vos gestes avant d'activer la règle.
- Si `web-02.lab` a été modifiée, Rudder ne rendra pas l'ancien fichier.
  Repartez du début avec `dsoxlab reset rudder-auditer-sans-appliquer`.

## Comment vous saurez que ça marche

Lancez un run sur chaque agent et cherchez la ligne de
`/etc/logrotate.d/portail`. Lisez sa première lettre et son état :

```bash
sudo rudder agent run
cat /etc/logrotate.d/portail
```

Les tests forcent des runs sur les deux agents, puis lisent le fichier, la ligne
du run et l'écart reçu par le serveur. Ils modifient aussi le fichier de
`web-01.lab` pour voir si Rudder le corrige :

```bash
dsoxlab check rudder-auditer-sans-appliquer
```
