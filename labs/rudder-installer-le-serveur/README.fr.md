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

**Question :** complétez. Les quatre derniers caractères de l'empreinte lue
sont `____`. Ceux de l'empreinte publiée sont `____`. La clé est-elle la
bonne ?

**Réponse :** `19E8` des deux côtés, et les autres groupes correspondent
aussi. La clé est celle du projet. Si un seul caractère différait, il
faudrait supprimer le fichier et ne pas aller plus loin.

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

Déclarez le dépôt de la branche 9.2. La ligne dit trois choses : quelle clé
signe le dépôt (`signed-by=`), son adresse, et la version de Debian
(`trixie` pour Debian 13). `tee` écrit dans un fichier qui appartient à
root :

```bash
echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/rudder_apt_key.gpg] http://repository.rudder.io/apt/9.2/ trixie main" | sudo tee /etc/apt/sources.list.d/rudder.list
```

Relisez les index, puis reposez la même question à `apt` :

```bash
sudo apt update
```

Dans la sortie, deux lignes viennent du nouveau dépôt :

```text
Get:7 http://repository.rudder.io/apt/9.2 trixie InRelease [10.7 kB]
Get:8 http://repository.rudder.io/apt/9.2 trixie/main amd64 Packages [2081 B]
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
        500 http://repository.rudder.io/apt/9.2 trixie/main amd64 Packages
```

La version `9.2.2-debian13`, depuis `repository.rudder.io`. `Installed:
(none)` : rien n'est encore installé.

### Et si la clé manque ?

Déplacez la clé hors de son dossier, le temps d'un essai :

```bash
sudo mv /etc/apt/keyrings/rudder_apt_key.gpg /tmp/
```

**Prédiction :** `sudo apt update` va-t-il s'arrêter en erreur ?

Lancez-le, puis affichez son code de retour avec `echo $?`.

**Réponse :** non. La commande va jusqu'au bout et rend `0`. Mais la sortie
contient une erreur et un avertissement :

```text
Err:7 http://repository.rudder.io/apt/9.2 trixie InRelease
  Sub-process /usr/bin/sqv returned an error code (1), error message is: Error: Failed to parse keyring "/etc/apt/keyrings/rudder_apt_key.gpg" (...)
Warning: An error occurred during the signature verification. The repository is not updated and the previous index files will be used. (...)
```

`apt` n'a pas pu vérifier la signature : il garde les anciens index du dépôt
au lieu de les mettre à jour. Un script qui ne regarde que le code de retour
ne voit rien. Il faut lire la sortie.

Remettez la clé à sa place. Vous connaissez la commande : c'est le même
`mv`, dans l'autre sens. Relancez ensuite `sudo apt update` : la ligne
`Err:7` a disparu.

## ⬇️ Exercice 3 : installer une version précise

`apt install rudder-server` installerait la dernière version du dépôt. Le
jour où une 9.2.3 sortira, deux serveurs installés à une semaine d'écart ne
seront plus identiques. On écrit donc la version voulue après le nom du
paquet, avec un `=`.

**À compléter :** la commande qui installe exactement la version candidate
lue à l'exercice 2.

```bash
sudo apt install rudder-server=______________
```

**Réponse :** `sudo apt install rudder-server=9.2.2-debian13`. `apt` annonce
ce qu'il va faire avant de demander confirmation :

```text
0 upgraded, 78 newly installed, 0 to remove and 0 not upgraded.
After this operation, 936 MB of additional disk space will be used.
```

78 paquets : Java pour l'interface, PostgreSQL pour les rapports, OpenLDAP
pour l'inventaire, Apache en frontal. L'installation prend une ou deux
minutes. Elle se termine par :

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
        500 http://repository.rudder.io/apt/9.2 trixie/main amd64 Packages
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
personne ne les joint depuis le réseau. Apache, sur 443, reçoit les requêtes
et les passe à l'application sur 8080.

La documentation de Rudder donne les flux à ouvrir dans un pare-feu :

| De | Vers | Port | Pour |
| --- | --- | --- | --- |
| Navigateur, client de l'API | serveur | 443/tcp | interface web et API |
| Agent | serveur | 443/tcp | envoyer inventaires et rapports, récupérer des fichiers |
| Agent | serveur | 5309/tcp | récupérer ses règles (agents Linux) |
| Serveur | agent | 5309/tcp | facultatif : déclencher un run à distance |

**Question :** Rudder connaît aussi un mode « HTTPS seul », où les agents
n'utilisent plus le 5309. Par où l'agent récupère-t-il alors ses règles ?

**Réponse :** par le 443, comme le reste. Ce mode n'est pas actif par
défaut, et ce lab ne l'active pas : ici, les agents Linux récupèrent leurs
règles sur le 5309, qui doit donc leur rester ouvert. Le port 80 d'Apache,
lui, n'apparaît dans aucun flux du tableau.

Dernière vérification, l'interface répond-elle ? `curl` interroge la page
d'accueil. `-k` accepte le certificat auto-signé, `-s` cache la barre de
progression, `-o /dev/null` jette la page, et `-w` n'affiche que le code
HTTP :

```bash
curl -k -s -o /dev/null -w "%{http_code}\n" https://localhost/rudder/
```

```text
200
```

Un `503` veut dire que l'interface démarre encore, ou que son démarrage a
échoué. `apt` ne signale pas cet échec. Si le `503` dure plus d'une minute,
lancez `sudo systemctl restart rudder-jetty`, puis refaites le test.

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
