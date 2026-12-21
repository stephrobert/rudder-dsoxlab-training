# Installer le serveur Rudder depuis le dépôt officiel

Ce cours installe le serveur Rudder sur `rudder.lab`, pas à pas. Vous
vérifiez la clé du dépôt avant de lui faire confiance, vous lisez ce que le
serveur ouvre comme ports, vous créez un compte, vous déclarez un réseau
autorisé et vous dépannez une interface qui ne répond plus.

Le cours utilise ses propres valeurs : le compte `formation` et le réseau
`192.168.50.0/24`. Le challenge vous demandera d'autres valeurs, que vous
poserez seul.

Page associée : [Installer Rudder](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/installation/).

## 🔧 Avant de commencer

Si vous suivez ce cours dans l'espace de formation (TUI), le lab est déjà
lancé. Sinon, lancez-le :

```bash
dsoxlab run rudder-installer-le-serveur
```

Vous êtes connecté à `rudder.lab`, une Debian 13 sans Rudder. Votre compte a
les droits `sudo`. Dans les exemples, ce compte s'appelle `ansible` : vous
verrez ce nom dans certains chemins, comme `/home/ansible`.

L'interface web s'ouvre depuis votre navigateur, à l'adresse
`https://10.10.150.11/rudder`. Le certificat est auto-signé : le navigateur
vous demandera d'accepter le risque une fois.

## 🔑 Exercice 1 : vérifier la clé du dépôt

Chaque paquet Rudder est signé. `apt` ne fait confiance à un dépôt que si
vous lui donnez la clé qui le signe. Encore faut-il que cette clé soit la
bonne : on la télécharge, puis on compare son empreinte à celle que publie
le projet.

Téléchargez la clé dans le dossier des trousseaux d'APT :

```bash
sudo wget -O /etc/apt/keyrings/rudder_apt_key.gpg https://repository.rudder.io/apt/rudder_apt_key.gpg
```

`-O` choisit le fichier de destination. La sortie se termine par
`saved [2303/2303]`.

Pour lire cette clé, il faut la commande `gpg`. Une Debian minimale ne
l'a pas :

```text
bash: gpg: command not found
```

Installez avec `apt` le paquet `gnupg`, qui la fournit. Affichez ensuite la
clé sans l'importer nulle part :

```bash
gpg --show-keys /etc/apt/keyrings/rudder_apt_key.gpg
```

```text
gpg: directory '/home/ansible/.gnupg' created
gpg: keybox '/home/ansible/.gnupg/pubring.kbx' created
pub   rsa4096 2011-12-15 [SC]
      7C1698177904212DD58CB4D19322C330474A19E8
uid                      Rudder Project (release key) <security@rudder-project.org>
sub   rsa4096 2011-12-15 [E]

gpg: /home/ansible/.gnupg/trustdb.gpg: trustdb created
```

Les lignes `created` n'apparaissent qu'au premier appel de `gpg` : il crée
son dossier personnel.

La [documentation d'installation de Rudder](https://docs.rudder.io/reference/9.2/installation/server/debian.html)
publie l'empreinte attendue, par groupes de quatre caractères :
`7C16 9817 7904 212D D58C B4D1 9322 C330 474A 19E8`.

**Question :** un collègue a recopié l'empreinte à la main dans la
documentation interne de l'équipe :
`7C16 9817 7904 212D D85C B4D1 9322 C330 474A 19E8`. Peut-on s'en servir pour
vérifier la clé ?

**Réponse :** non. Le cinquième groupe est `D85C` au lieu de `D58C`. Le début et
la fin sont justes : qui ne compare que les derniers caractères ne voit pas
l'écart. On compare les dix groupes, et avec l'empreinte que publie le projet.
La clé que vous avez téléchargée, elle, correspond sur toute la longueur. Si un
seul caractère différait, il faudrait supprimer le fichier et s'arrêter là.

## 📦 Exercice 2 : déclarer le dépôt

Avant de déclarer le dépôt, demandez à `apt` ce qu'il sait du paquet
`rudder-server` :

```bash
apt policy rudder-server
```

**Prédiction :** qu'affiche cette commande sur une Debian qui n'a pas encore
le dépôt Rudder ?

**Réponse :** rien d'autre qu'un avertissement. Debian ne fournit pas ce
paquet.

```text
WARNING: apt does not have a stable CLI interface. Use with caution in scripts.
```

La ligne qui déclare un dépôt dit trois choses : quelle clé le signe
(`signed-by=`, suivi du chemin de la clé), son adresse, et la version de Debian.
Une ancienne procédure de l'équipe donne celle-ci :

```text
deb [arch=amd64] http://repository.rudder.io/apt/9.2/ bookworm main
```

Écrivez-la telle quelle dans `/etc/apt/sources.list.d/rudder.list`, avec
`sudo nano`. Lancez `sudo apt update`, puis `echo $?`.

**Question :** que répond `apt`, et avec quel code ?

**Réponse :** il refuse le dépôt et rend `100` :

```text
Err:7 http://repository.rudder.io/apt/9.2 bookworm InRelease
  Sub-process /usr/bin/sqv returned an error code (1), error message is: Missing key 7C1698177904212DD58CB4D19322C330474A19E8, which is needed to verify signature.
(...)
Error: The repository 'http://repository.rudder.io/apt/9.2 bookworm InRelease' is not signed.
```

La ligne ne dit pas où est la clé. Elle a deux autres défauts, qu'`apt` ne
signale pas :

- `bookworm` est le nom de Debian 12. Votre machine est une Debian 13, `trixie` ;
- le dossier `apt/9.2/` ne garde que la dernière version de la branche. Le jour
  où une 9.2.3 sortira, la 9.2.2 n'y sera plus. Le dossier `apt/9.2.2/` ne
  contient que la 9.2.2.

**À vous :** corrigez les trois défauts dans le fichier.

**Réponse :** la ligne complète est :

```text
deb [arch=amd64 signed-by=/etc/apt/keyrings/rudder_apt_key.gpg] http://repository.rudder.io/apt/9.2.2/ trixie main
```

Relancez `sudo apt update`. Cette fois, deux lignes de la sortie viennent du
dépôt Rudder (les numéros en tête peuvent varier) :

```text
Get:7 http://repository.rudder.io/apt/9.2.2 trixie InRelease [10.7 kB]
Get:8 http://repository.rudder.io/apt/9.2.2 trixie/main amd64 Packages [2081 B]
```

Relancez `apt policy rudder-server`.

**Question :** quelle version est proposée (`Candidate`), et depuis quelle
adresse ?

**Réponse :**

```text
rudder-server:
  Installed: (none)
  Candidate: 9.2.2-debian13
  Version table:
     9.2.2-debian13 500
        500 http://repository.rudder.io/apt/9.2.2 trixie/main amd64 Packages
```

La version `9.2.2-debian13`, depuis `repository.rudder.io`. `Installed:
(none)` : rien n'est encore installé.

### Et si la clé manque ?

Déplacez la clé hors de son dossier, le temps d'un essai :

```bash
sudo mv /etc/apt/keyrings/rudder_apt_key.gpg /tmp/
```

**Prédiction :** `sudo apt update` va-t-il encore rendre `100` ?

Lancez-le, puis affichez son code de retour avec `echo $?`.

**Réponse :** non, il rend `0`. Mais la sortie contient une erreur et un
avertissement :

```text
Err:7 http://repository.rudder.io/apt/9.2.2 trixie InRelease
  Sub-process /usr/bin/sqv returned an error code (1), error message is: Error: Failed to parse keyring "/etc/apt/keyrings/rudder_apt_key.gpg" (...)
Warning: An error occurred during the signature verification. The repository is not updated and the previous index files will be used. (...)
```

`apt` n'a pas pu vérifier la signature. Mais il a déjà lu ce dépôt une fois : il
garde les anciens index au lieu de les mettre à jour, et ne compte pas cela
comme un échec. Avec la ligne fautive, il n'avait aucun index à garder : il a
rendu `100`. Un script qui ne regarde que le code de retour ne voit donc pas
une clé disparue. Il faut lire la sortie.

Remettez la clé à sa place. Vous connaissez la commande : c'est le même
`mv`, dans l'autre sens. Relancez ensuite `sudo apt update` : la ligne
`Err:7` a disparu.

## ⬇️ Exercice 3 : installer une version précise

`apt install rudder-server` installe la version que propose le dépôt déclaré.
Si quelqu'un change cette ligne, la même commande installe une autre version.
On écrit donc aussi la version voulue après le nom du paquet, avec un `=` : si
le dépôt ne l'a pas, `apt` refuse au lieu d'en installer une autre.

**À compléter :** la commande qui installe exactement la version candidate
lue à l'exercice 2.

```bash
sudo apt install rudder-server=______________
```

**Réponse :** `sudo apt install rudder-server=9.2.2-debian13`. `apt` annonce
ce qu'il va faire avant de demander confirmation :

```text
Summary:
  Upgrading: 0, Installing: 107, Removing: 0, Not Upgrading: 0
  Download size: 407 MB
  Space needed: 1027 MB / 19.0 GB available
```

Le nombre peut être plus petit si vous recommencez le lab : des paquets restent
de la première installation. `apt` installe Java pour l'interface, PostgreSQL
pour les rapports, OpenLDAP pour l'inventaire, Apache en frontal. Comptez deux à
trois minutes. L'installation se termine par :

```text
 INFO All postinstall scripts ran successfully
```

Relancez `apt policy rudder-server`.

**Question :** qu'est-ce qui a changé ?

**Réponse :** `Installed: 9.2.2-debian13`, et une ligne `***` marque la
version installée. Sous elle, `100 /var/lib/dpkg/status` dit que le paquet
est présent sur la machine.

```text
 *** 9.2.2-debian13 500
        500 http://repository.rudder.io/apt/9.2.2 trixie/main amd64 Packages
        100 /var/lib/dpkg/status
```

## 🔌 Exercice 4 : ce que le serveur ouvre

Le serveur est fait de plusieurs services. Listez ceux de Rudder :

```bash
systemctl list-units --type=service "rudder*"
```

```text
  UNIT                      LOAD   ACTIVE SUB     DESCRIPTION
  rudder-agent.service      loaded active exited  Rudder agent umbrella service
  rudder-cf-execd.service   loaded active running CFEngine Execution Scheduler
  rudder-cf-serverd.service loaded active running CFEngine file server
  rudder-jetty.service      loaded active running Jetty Web Application Server
  rudder-relayd.service     loaded active running Rudder Relay Daemon
  rudder-server.service     loaded active exited  Rudder server umbrella service
  rudder-slapd.service      loaded active running Rudder OpenLDAP Server Daemon
```

`rudder-server` et `rudder-agent` sont `exited` : ils ne font que regrouper
les autres. Le serveur a aussi son propre agent, qui l'entretient comme
n'importe quelle machine du parc.

**Prédiction :** avant de lister les ports, notez ceux que vous attendez
d'un serveur Rudder, et dites lesquels doivent être joignables depuis le
réseau.

Vérifiez avec `ss`. `-t` garde le TCP, `-l` les ports en écoute, `-n` affiche
les numéros, `-p` le programme. `sudo` est nécessaire pour voir le
programme :

```bash
sudo ss -tlnp
```

```text
State  Recv-Q Send-Q      Local Address:Port Peer Address:PortProcess
LISTEN 0      200             127.0.0.1:5432      0.0.0.0:*    users:(("postgres",pid=61340,fd=7))
LISTEN 0      20              127.0.0.1:25        0.0.0.0:*    users:(("exim4",pid=9194,fd=5))
LISTEN 0      2048            127.0.0.1:389       0.0.0.0:*    users:(("slapd",pid=67958,fd=7))
LISTEN 0      128               0.0.0.0:22        0.0.0.0:*    users:(("sshd",pid=829,fd=6))
LISTEN 0      128             127.0.0.1:3030      0.0.0.0:*    users:(("rudder-relayd",pid=63936,fd=9))
LISTEN 0      128                     *:5309            *:*    users:(("cf-serverd",pid=68272,fd=5))
LISTEN 0      50     [::ffff:127.0.0.1]:8080            *:*    users:(("java",pid=68153,fd=18))
LISTEN 0      511                     *:80              *:*    users:(("apache2",pid=68515,fd=4),(...))
LISTEN 0      511                     *:443             *:*    users:(("apache2",pid=68515,fd=6),(...))
```

Les lignes de `systemd-resolve` (ports 53 et 5355) et les doublons IPv6 sont
retirés ici.

**Question :** quels ports n'écoutent que sur `127.0.0.1` ? Qu'en
déduisez-vous ?

**Réponse :** 5432 (PostgreSQL), 389 (OpenLDAP), 3030 (rudder-relayd), 8080
(Java, l'application Rudder) et 25 (exim4). Ce sont des services internes :
personne ne devrait pouvoir les joindre depuis le réseau. Vérifiez-le sur le
8080. Interrogez l'application par l'adresse interne, puis par l'adresse que
voient les autres machines :

```bash
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8080/rudder/
curl -s -o /dev/null -w "%{http_code}\n" http://10.10.150.11:8080/rudder/
```

`-s` cache la barre de progression, `-o /dev/null` jette la page, et `-w`
n'affiche que le code HTTP.

**Question :** que répond chaque commande ?

**Réponse :** `200` pour la première, `000` pour la seconde. `000` veut dire
qu'aucune réponse n'est venue : rien n'écoute sur `10.10.150.11:8080`. Sans
`-s -o /dev/null -w`, `curl` le dit en toutes lettres :

```text
curl: (7) Failed to connect to 10.10.150.11 port 8080 after 0 ms: Could not connect to server
```

Depuis le réseau, on passe par Apache, sur le 443, qui transmet à
l'application. **À vous :** écrivez la commande `curl` qui interroge
`/rudder/` en HTTPS sur `10.10.150.11`. Le certificat est auto-signé : il faut
ajouter `-k` pour que `curl` l'accepte.

**Réponse :**

```bash
curl -k -s -o /dev/null -w "%{http_code}\n" https://10.10.150.11/rudder/
```

```text
200
```

Gardez cette commande, elle resservira. Un `503` veut dire que l'interface
démarre encore, ou que son démarrage a échoué. `apt` ne signale pas cet échec.
Si le `503` dure plus d'une minute, lancez
`sudo systemctl restart rudder-jetty`, puis refaites le test.

**Question :** un pare-feu protège ce serveur. Quels ports faut-il ouvrir pour
les agents, et lequel pour les administrateurs ?

**Réponse :** les agents Linux ont besoin du 443 (inventaires et rapports) et du
5309 (récupérer leurs politiques). Les administrateurs n'ont besoin que du 443.
Le tableau complet des flux est dans la leçon.

**Question :** Rudder connaît aussi un mode « HTTPS seul », où les agents
n'utilisent plus le 5309. Par où l'agent récupère-t-il alors ses règles ?

**Réponse :** par le 443, comme le reste. Ce mode n'est pas actif par
défaut, et ce lab ne l'active pas : ici, le 5309 doit rester ouvert aux agents.

## 👤 Exercice 5 : créer un compte

Les comptes de l'interface sont décrits dans `/opt/rudder/etc/rudder-users.xml`.

**Prédiction :** combien de comptes l'installation a-t-elle créés ?

Lisez ses cinq dernières lignes avec `sudo tail -n 5` (le fichier n'est
lisible que par root).

**Réponse :** aucun. La seule ligne `<user>` est un exemple, entre `<!--` et
`-->`, donc en commentaire :

```text
--><authentication hash="argon2id" case-sensitivity="true">
  <!--
    <user name="NAME" password="REPLACE_BY_HASH" permissions="ROLE" tenants="*" />
  -->
</authentication>
```

**Question :** pourquoi l'installation ne crée-t-elle pas de compte ?

**Réponse :** un compte créé par le paquet aurait un mot de passe connu de
tous, ou affiché dans un journal d'installation. Personne ne peut se
connecter tant que l'administrateur n'a pas choisi son mot de passe.

La commande `rudder server` regroupe les opérations du serveur. Lancez-la
sans argument pour voir ses sous-commandes, puis lisez l'aide de celle qui
crée un compte :

```bash
sudo rudder server create-user --help
```

```text
    -u: specify the user name ("admin" by default)

    -p: specify the user password (use with care as it is stored in history). Set the value to "" to use $ADMIN_PASSWORD from the environment instead
```

Créez le compte `formation`. Écrivez la commande vous-même, avec l'option du
nom. N'utilisez pas `-p` : le mot de passe resterait dans l'historique du
shell. Choisissez un mot de passe que vous retiendrez.

**Prédiction :** la documentation de Rudder dit que la commande demande le
mot de passe deux fois. Combien de fois le demande-t-elle ?

**Réponse :** `sudo rudder server create-user -u formation`. Elle ne le
demande qu'**une** fois, sans confirmation. Vérifiez donc ce que vous tapez :

```text
Password: User 'formation' added, restarting the Rudder server
```

`restarting` est à prendre au pied de la lettre : la commande redémarre
`rudder-jetty` pour qu'il relise le fichier des comptes. Pendant ce
redémarrage, l'interface ne répond plus. Comptez jusqu'à une trentaine de
secondes.

Si la commande affiche `Job for rudder-jetty.service failed`, votre compte est
bien créé : seul le redémarrage a échoué, ce qui arrive parfois avec cette
version. Ne relancez pas `create-user`, redémarrez le service :

```bash
sudo systemctl restart rudder-jetty
```

Ouvrez `https://10.10.150.11/rudder` et connectez-vous avec `formation`. À la
première connexion, Rudder affiche un assistant de licence : choisissez
**I will configure my license later**. Vous arrivez sur le tableau de bord.

## 🌐 Exercice 6 : autoriser un réseau

Un agent ne peut parler au serveur que s'il est dans un **réseau autorisé**.
Hors de ces réseaux, le serveur refuse son inventaire et ses rapports :
l'agent n'apparaît même pas parmi les machines à accepter.

Dans l'interface, ouvrez **Settings** (la roue dentée), onglet
**General settings**, section **Allowed networks**. Le texte de la section
donne le format attendu : `NetworkIP/mask`, par exemple `42.42.0.0/16`.

Tapez `192.168.50` dans le champ **Add a network**.

**Question :** que fait le bouton **+** à côté du champ ?

**Réponse :** rien. Il reste grisé : `192.168.50` n'est pas une adresse de
réseau complète avec son masque. Aucun message ne le dit.

Complétez la saisie pour autoriser le réseau `192.168.50.0` de masque
`255.255.255.0`, cliquez sur **+**, puis sur **Save changes**. Un message
`Success` confirme l'enregistrement.

**Prédiction :** Apache applique les réseaux autorisés grâce au fichier
`/opt/rudder/etc/rudder-networks-24.conf`. Le nouveau réseau y est-il déjà ?

Lisez le fichier avec `sudo cat`.

**Réponse :** non. Il contient d'autres lignes `Require ip`, mais pas encore
`192.168.50.0/24`. L'interface a enregistré le réglage. C'est l'agent du
serveur qui l'appliquera à son prochain run, au plus tard dans cinq minutes.

N'attendez pas, lancez ce run vous-même :

```bash
sudo rudder agent run
```

La sortie liste tout ce que l'agent du serveur vérifie. Cherchez la ligne qui
parle de ce fichier :

```text
E| repaired      rudder-service-apache     Apache configuration      Allowed networks | Insert content into /opt/rudder/etc/rudder-networks-24.conf  was repaired
```

`repaired` : l'agent a trouvé le fichier différent de ce qu'il devait être,
et l'a corrigé. Relisez le fichier : la dernière ligne est maintenant
`Require ip 192.168.50.0/24`.

Si la ligne `Insert content` dit `was correct` et que le réseau manque
encore, le serveur n'avait pas fini de préparer ses nouvelles règles quand
le run est parti. Attendez quelques secondes et relancez le run.

## 🩺 Exercice 7 : l'interface ne répond plus

L'interface web et l'API tournent dans `rudder-jetty`. Arrêtez-le pour voir
ce qu'une panne donne de l'extérieur :

```bash
sudo systemctl stop rudder-jetty
```

**Prédiction :** le port 443 répond-il encore ? Et si oui, avec quel code ?

Relancez la commande `curl` de l'exercice 4.

**Réponse :** `503`, « service indisponible ». Apache tourne toujours et
tient le port 443. C'est lui qui répond : il ne trouve plus l'application
derrière lui.

**Question :** avec quelle commande confirmez-vous que `rudder-jetty` est
arrêté ? Lancez-la.

**Réponse :** `systemctl status rudder-jetty`. La ligne `Active` dit
`inactive (dead)` :

```text
○ rudder-jetty.service - Jetty Web Application Server
     Loaded: loaded (/usr/lib/systemd/system/rudder-jetty.service; enabled; preset: enabled)
     Active: inactive (dead) since (...)
```

Redémarrez le service, puis vérifiez que `curl` rend `200`. Le démarrage
peut prendre une trentaine de secondes : un `503` juste après n'est pas une
erreur.

Sans vous, la panne n'aurait pas duré : l'agent du serveur vérifie à chaque
run que `rudder-jetty` tourne, et le relance s'il est arrêté.

## 🧹 Nettoyage

Retirez ce que le cours a ajouté. Le serveur, lui, reste installé : le
challenge part de là.

1. Le réseau : dans **Settings**, **Allowed networks**, cliquez sur **−** à
   côté de `192.168.50.0/24`, puis sur **Save changes**. Lancez
   `sudo rudder agent run` pour l'appliquer.
2. Le compte : Rudder n'a pas de commande pour supprimer un compte. Ouvrez
   le fichier avec `sudo nano /opt/rudder/etc/rudder-users.xml`, supprimez
   la ligne `<user name="formation" ... />`, enregistrez. Le commentaire en
   tête du fichier le rappelle : après une modification, il faut redémarrer
   `rudder-jetty` pour qu'il relise la liste. Faites-le.

Vérifiez : `formation` ne peut plus se connecter.

## 🎯 Le challenge

L'énoncé est dans `challenge/README.fr.md`. Vous y créez le compte
d'administration du serveur et vous autorisez le réseau des agents, avec les
valeurs qu'il donne.

```bash
dsoxlab check rudder-installer-le-serveur
```
