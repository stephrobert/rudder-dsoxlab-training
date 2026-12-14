# Challenge : Installer le serveur Rudder depuis le dépôt officiel

## La situation

La machine `rudder.lab` (Debian 13, adresse `10.10.150.11`) va devenir le
serveur Rudder du parc. Les deux machines à gérer, `web-01.lab` et
`web-02.lab`, sont dans le réseau `10.10.150.0/24`. Elles recevront leur
agent dans le lab suivant.

Si vous suivez ce lab dans l'espace de formation (TUI), la session est déjà
ouverte sur `rudder.lab`. Sinon, lancez le lab : `dsoxlab run rudder-installer-le-serveur`.
Votre compte a les droits `sudo`.

Si vous avez suivi le cours de ce lab, le serveur est peut-être déjà
installé : vérifiez ce qui est en place, et complétez.

## Ce que vous devez obtenir

1. Le paquet `rudder-server` en version **9.2.2** (`9.2.2-debian13`),
   installé depuis le **dépôt officiel de Rudder**, dont la clé de signature
   a été vérifiée.
2. Les services du serveur tournent et démarrent au boot. L'interface et
   l'API répondent en HTTPS sur le port 443 de `10.10.150.11`.
3. Un compte d'administration **`admin`**, de mot de passe
   **`Admin-Rudder-Lab`**, qui ouvre une session dans l'interface.
4. Le réseau des agents **`10.10.150.0/24`** déclaré comme réseau autorisé,
   écrit sous forme de réseau.
5. Ce réseau **appliqué** par le serveur, et pas seulement enregistré.

## Les repères

L'installation de Rudder ne crée aucun compte : personne ne peut se
connecter tant que vous n'en avez pas créé un.

L'installation pose d'elle-même une entrée de réseau autorisé. Regardez-la
de près : désigne-t-elle bien un réseau ?

Un réseau autorisé enregistré dans l'interface n'est pas encore appliqué.
Le serveur l'applique à son propre agent run.

## Comment vous saurez que ça marche

Les tests lisent la source APT et la clé, la version et l'origine du paquet,
l'état des services, les réponses HTTPS de l'interface et de l'API, ouvrent
une session avec le compte `admin`, puis lisent les réseaux autorisés par
l'API et dans la configuration d'Apache.

```bash
dsoxlab check rudder-installer-le-serveur
```
