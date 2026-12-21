# Monter Rudder de version, serveur et agents

Avec `apt`, c'est la source qui décide de la version qu'on peut installer. Tant
qu'elle pointe sur une version précise, `apt install` réussit sans rien monter.
Vous allez lire la version installée et la source de chaque machine, voir ce
piège sur un agent, simuler la montée du serveur sans rien changer, puis
retrouver dans le journal de `dpkg` ce qui a vraiment été installé.

Page associée : [Monter Rudder de version](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/monter-version-serveur/).
Gardez-la ouverte : elle donne la procédure complète, sauvegarde comprise.

## 🔧 Avant de commencer

Si vous suivez ce cours dans l'espace de formation (TUI), le lab est déjà
lancé. Sinon, lancez-le :

```bash
dsoxlab run rudder-monter-de-version
```

Vous êtes connecté au serveur `rudder.lab`. Depuis cette session,
`ssh web-01.lab` et `ssh web-02.lab` vous connectent aux agents. Votre compte a
les droits `sudo` sur les trois machines.

Le parc est en 9.2.1. Ne le montez pas pendant le cours : la montée, avec ses
deux sauvegardes, est le challenge. Chaque exercice laisse les machines en
9.2.1.

## 🔍 Exercice 1 : lire la version installée

Affichez la version des trois paquets Rudder du serveur :

```bash
dpkg-query -W rudder-server rudder-agent rudder-relay
```

Les trois sont en `9.2.1-debian13`. Lisez maintenant la source `apt` de Rudder :

```bash
cat /etc/apt/sources.list.d/rudder.list
```

**À vous :** quelle partie de la ligne fixe la version ?

**Réponse :** le chemin `apt/9.2.1/`. La ligne complète est :

```text
deb [arch=amd64 signed-by=/etc/apt/keyrings/rudder_apt_key.gpg] http://repository.rudder.io/apt/9.2.1/ trixie main
```

Ce dépôt ne contient que la 9.2.1, et `apt/9.2.2/` ne contient que la 9.2.2. Le
dépôt `apt/9.2/`, lui, suit la branche et propose la dernière 9.2.x : la version
visée changerait sans vous à la prochaine sortie.

## 📦 Exercice 2 : ce que apt peut installer

`apt policy` compare la version installée et celle qu'`apt` installerait :

```bash
apt policy rudder-server
```

Les premières lignes sont :

```text
rudder-server:
  Installed: 9.2.1-debian13
  Candidate: 9.2.1-debian13
```

`Candidate` est la version qu'`apt` choisirait. Elle est égale à `Installed` :
avec cette source, il n'y a rien à monter.

## 🪤 Exercice 3 : un apt install qui ne monte rien

Connectez-vous à un agent :

```bash
ssh web-01.lab
```

**À vous :** lancez `sudo apt install rudder-agent`, puis `echo $?`. La commande
a-t-elle réussi ? A-t-elle monté l'agent ?

**Réponse :** elle a réussi, avec le code 0, et n'a rien monté :

```text
rudder-agent is already the newest version (9.2.1-debian13).
...
Summary:
  Upgrading: 0, Installing: 0, Removing: 0, Not Upgrading: 0
```

La source de l'agent pointe toujours sur `apt/9.2.1/`. Un script qui ne lit que
le code de retour croit l'agent à jour. Seule la version installée dit la
vérité : `apt policy rudder-agent` répond toujours `Installed: 9.2.1-debian13`.

Revenez sur le serveur avec `exit`.

## 🧪 Exercice 4 : simuler la montée sans rien installer

Changez la source du serveur, comme le fera la montée :

```bash
sudo sed -i 's#/apt/9.2.1/#/apt/9.2.2/#' /etc/apt/sources.list.d/rudder.list
sudo apt update
apt policy rudder-server
```

`Candidate` vaut maintenant `9.2.2-debian13`. Simulez l'installation avec
l'option `-s` : `apt` calcule ce qu'il ferait, sans rien toucher.

```bash
apt-get -s install rudder-server
```

**À vous :** combien de paquets Rudder la simulation monte-t-elle, alors que vous
n'en avez demandé qu'un ?

**Réponse :** trois. La sortie contient :

```text
3 upgraded, 0 newly installed, 0 to remove and 1 not upgraded.
Inst rudder-server [9.2.1-debian13] (9.2.2-debian13 Rudder:trixie [amd64]) []
Inst rudder-relay [9.2.1-debian13] (9.2.2-debian13 Rudder:trixie [amd64]) []
Inst rudder-agent [9.2.1-debian13] (9.2.2-debian13 Rudder:trixie [amd64])
```

`rudder-server` exige `rudder-relay` et `rudder-agent` de la même version. Le
serveur monte ses trois paquets ensemble.

Remettez la source sur la 9.2.1, et vérifiez que plus rien ne serait monté :

```bash
sudo sed -i 's#/apt/9.2.2/#/apt/9.2.1/#' /etc/apt/sources.list.d/rudder.list
sudo apt update
apt policy rudder-server
```

`Candidate` est revenu à `9.2.1-debian13`.

## 📜 Exercice 5 : retrouver ce qui a été installé

`dpkg` note chaque changement de version dans `/var/log/dpkg.log`. Affichez les
changements des paquets Rudder :

```bash
grep ' upgrade rudder' /var/log/dpkg.log
```

Les dernières lignes ressemblent à :

```text
<date> <heure> upgrade rudder-server:amd64 9.2.2-debian13 9.2.1-debian13
<date> <heure> upgrade rudder-relay:amd64 9.2.2-debian13 9.2.1-debian13
<date> <heure> upgrade rudder-agent:amd64 9.2.2-debian13 9.2.1-debian13
```

**À vous :** ces lignes disent `upgrade`. Le serveur est-il monté ou descendu ?

**Réponse :** descendu. `dpkg` écrit `upgrade` pour tout changement de version.
La ligne donne l'ancienne version, puis la nouvelle : ici de `9.2.2` vers
`9.2.1`. C'est la préparation du lab qui a remis le parc en 9.2.1. Après votre
montée, une nouvelle ligne donnera `9.2.1-debian13 9.2.2-debian13`.

## 🩺 Exercice 6 : ce que dit la santé du serveur

Vérifiez l'état du serveur :

```bash
sudo rudder server health
echo $?
```

La commande affiche `OK` et sort en 0.

**À vous :** après une montée, ce `OK` prouve-t-il que les agents envoient leurs
rapports et que Rudder les accepte ?

**Réponse :** non. `health` contrôle les services du serveur. Juste après une
montée, il répond `OK` alors que des rapports peuvent être refusés. La preuve
est ailleurs : dans l'interface, la page de chaque node donne la date de son
dernier run, qui doit être postérieure à la montée.

## 🧹 Nettoyage

Vérifiez que le serveur est resté en 9.2.1, avec sa source d'origine :

```bash
dpkg-query -W rudder-server
grep -c 'apt/9.2.1/' /etc/apt/sources.list.d/rudder.list
```

La première commande affiche `9.2.1-debian13`, la seconde `1`. Si ce n'est pas
le cas, remettez la source avec le `sed` de l'exercice 4. Depuis votre poste,
vérifiez que le challenge n'est pas commencé :

```bash
dsoxlab check rudder-monter-de-version
```

Le score est de 0.

## 🎯 Le challenge

Le parc doit passer en 9.2.2 aujourd'hui, sans perdre de rapports et avec une
sauvegarde avant et après la montée. L'énoncé détaille ce qui est attendu :

```bash
dsoxlab challenge rudder-monter-de-version
```

## ↩️ Après le challenge : revenir en 9.2.1

Une montée peut mal se passer. Une fois le challenge réussi, entraînez-vous à
redescendre le serveur. Cette partie n'est pas notée. Elle remet le serveur en
9.2.1 : un `dsoxlab check` lancé ensuite échouera, c'est normal.

Sur `rudder.lab`, remettez la source sur `apt/9.2.1/` avec le `sed` de
l'exercice 4, puis lancez `sudo apt update`.

**Prédiction :** la source ne propose plus que la 9.2.1. Que fera
`sudo apt install rudder-server` ? Essayez.

**Réponse :** rien. `apt` garde la version installée quand elle est plus récente
que celle du dépôt :

```text
rudder-server is already the newest version (9.2.2-debian13).
```

Il faut donc nommer la version voulue. Simulez-le d'abord, sur un seul paquet :

```bash
sudo apt-get -s install rudder-server=9.2.1-debian13
```

**Question :** pourquoi `apt` refuse-t-il ?

**Réponse :** `rudder-server` 9.2.1 exige les deux autres paquets dans la même
version :

```text
 rudder-server : Depends: rudder-agent (= 9.2.1-debian13) but 9.2.2-debian13 is to be installed
                 Depends: rudder-relay (= 9.2.1-debian13) but 9.2.2-debian13 is to be installed
```

**À vous :** écrivez la commande `sudo apt install` qui redescend les trois
paquets ensemble.

**Réponse :**

```bash
sudo apt install rudder-server=9.2.1-debian13 rudder-agent=9.2.1-debian13 rudder-relay=9.2.1-debian13
```

Avant de confirmer, lisez le résumé : il doit annoncer trois paquets qui
descendent, et aucun retiré.

```text
Summary:
  Upgrading: 0, Installing: 0, Downgrading: 3, Removing: 0, Not Upgrading: 0
```

Confirmez. Si une question porte sur `main.conf`, gardez votre fichier avec `N`.
Lancez ensuite deux fois `sudo rudder agent run`, puis contrôlez le serveur :

```bash
dpkg-query -W rudder-server rudder-agent rudder-relay
sudo rudder server health
```

Les trois paquets sont en `9.2.1-debian13`, et la seconde commande affiche `OK`.
Les agents, eux, sont restés en 9.2.2.

Pour remettre tout le parc dans l'état de départ du lab, lancez depuis votre
poste :

```bash
dsoxlab reset rudder-monter-de-version
```
