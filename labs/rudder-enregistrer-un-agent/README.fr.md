# Enregistrer un agent Rudder et lire son premier run

Ce cours fait entrer `web-02.lab` dans le parc, pas à pas. Vous installez
l'agent, vous lui désignez son serveur, vous envoyez son inventaire, puis
vous décidez de l'accepter après avoir vérifié qu'il s'agit bien de cette
machine. Vous lisez ensuite son premier run, et vous apprenez à retirer
proprement une machine du parc.

Le cours travaille sur `web-02.lab`. Le challenge vous demandera
d'enregistrer `web-01.lab`, seul.

Page associée : [Les agents Rudder](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/agents/).

## 🔧 Avant de commencer

Si vous suivez ce cours dans l'espace de formation (TUI), le lab est déjà
lancé. Sinon, lancez-le :

```bash
dsoxlab run rudder-enregistrer-un-agent
```

Vous êtes connecté à `rudder.lab`, le serveur Rudder, prêt à l'emploi. Les
machines `web-01.lab` et `web-02.lab` n'ont pas d'agent. Votre compte a les
droits `sudo` sur les trois machines. Dans les exemples, ce compte s'appelle
`ansible`.

Depuis `rudder.lab`, passez sur la machine du cours :

```bash
ssh web-02.lab
```

À la première connexion, SSH note la clé de la machine et l'annonce par une
ligne `Warning: Permanently added 'web-02.lab'`. C'est normal. Pour revenir
sur `rudder.lab`, tapez `exit` : vous quittez `web-02.lab`, pas le lab.

L'interface web s'ouvre depuis votre navigateur, à l'adresse
`https://10.10.150.11/rudder`, avec le compte `admin` et le mot de passe
`Admin-Rudder-Lab`.

## 📦 Exercice 1 : installer l'agent

L'agent s'installe depuis le même dépôt que le serveur, avec la même clé.
Vous avez fait ces gestes au lab précédent, sur `rudder.lab`. Refaites-les
sur `web-02.lab`.

Quelles sont les trois étapes, dans l'ordre, avant de pouvoir installer un
paquet Rudder ?

**Réponse :** télécharger la clé dans `/etc/apt/keyrings/` et comparer son
empreinte, écrire la ligne du dépôt dans `/etc/apt/sources.list.d/`, puis
relire les index avec `apt update`.

Tapez ces commandes vous-même sur `web-02.lab`. Rien ne change par rapport
au lab précédent : même clé, même adresse de dépôt, même Debian. `web-02.lab`
est une Debian minimale, comme l'était `rudder.lab` : installez d'abord
`gnupg` pour avoir la commande `gpg`.

Vérifiez votre travail à chaque étape :

- l'empreinte lue par `gpg` est la même qu'au lab précédent :
  `7C16 9817 7904 212D D58C B4D1 9322 C330 474A 19E8` ;
- `apt update` lit le nouveau dépôt. Sa sortie contient ces deux lignes
  (les numéros en tête peuvent varier) :

```text
Get:5 http://repository.rudder.io/apt/9.2.2 trixie InRelease [10.7 kB]
Get:6 http://repository.rudder.io/apt/9.2.2 trixie/main amd64 Packages [2081 B]
```

Si elles manquent, `apt update` se termine par une ligne `Error:` qui
mentionne `repository.rudder.io`, et rend le code `100`. La ligne `Warning:`
juste au-dessus donne la cause. Deux erreurs de frappe fréquentes :

- `Failed to parse keyring "…" … No such file or directory` : le chemin
  après `signed-by=` ne correspond pas au fichier téléchargé ;
- `Missing key 7C1698177904212DD58CB4D19322C330474A19E8` : la ligne n'a
  pas de `signed-by=`, `apt` ne sait pas quelle clé utiliser.

Le paquet de l'agent s'appelle `rudder-agent`. Avant de l'installer,
demandez à `apt` quelle version il propose, et d'où elle vient. Quelle
commande ?

**Réponse :**

```bash
apt policy rudder-agent
```

```text
rudder-agent:
  Installed: (none)
  Candidate: 9.2.2-debian13
  Version table:
     9.2.2-debian13 500
        500 http://repository.rudder.io/apt/9.2.2 trixie/main amd64 Packages
```

Installez maintenant la version épinglée. Complétez :

```bash
sudo apt install rudder-agent=______________
```

**Réponse :** `sudo apt install rudder-agent=9.2.2-debian13`. Avant de
confirmer, `apt` affiche son résumé :

```text
Summary:
  Upgrading: 0, Installing: 1, Removing: 0, Not Upgrading: 0
  Space needed: 60.3 MB / 8749 MB available
```

Au lab précédent, le serveur installait une centaine de paquets. Pourquoi l'agent n'en
installe-t-il qu'un seul ?

**Réponse :** le paquet `rudder-agent` embarque tout ce dont il a besoin :
le moteur qui applique les politiques et ses bibliothèques sont dans
`/opt/rudder`. Le serveur, lui, a besoin d'une base PostgreSQL, d'Apache et
de Java.

## 🔎 Exercice 2 : ce que l'agent sait de lui-même

`rudder agent info` résume l'état de l'agent : son identifiant, son serveur,
ses politiques. Lancez-la :

```bash
sudo rudder agent info
```

```text
Warning: the 'rudder-cf-execd' service is stopped so the agent is
         not scheduled automatically. Enable it with:

           systemctl enable rudder-cf-execd

General
           Hostname: web-02.lab
               UUID: e3865015-9a39-4d94-8bf0-e311dc63f2ea
      Policy server: Not yet configured
         HTTPS port:
            Version: 9.2.2

Policies
             Status: enabled
       Run interval: 5 min
  Forced audit mode: no
     Policy updated: Not updated
     Inventory sent: Not sent

Key/Certificate
           Key hash: MD5=acefe9038b3505063cc0a6adcd702ccb
           Key hash: sha256//w91rIKTmGRkul0Qq5K9A/Tz+0IGR3amWcw+2E60vKOc=
  Cert. fingerprint: DB:2F:55:91:6E:83:F1:82:E6:00:8F:46:79:31:0D:35:BF:BF:5D:69
        Key pinning: none
     Cert. creation: 2026-12-14 11:36:34+0000
   Cert. expiration: 2036-12-11 11:36:34+0000
```

Votre UUID et vos empreintes seront différents : l'agent les a créés à
l'installation.

Quelle ligne dit que l'agent ne sait pas encore à qui parler ? Et quelle
ligne dit que le serveur ne le connaît pas encore ?

**Réponse :** `Policy server: Not yet configured` pour la première,
`Inventory sent: Not sent` pour la seconde. Le serveur ne découvre une
machine qu'en recevant son inventaire.

L'avertissement sur `rudder-cf-execd` n'est pas une panne. Ce service lance
l'agent toutes les 5 minutes. Il est déjà activé, mais pas encore démarré :
la commande `systemctl enable` que propose l'avertissement ne changerait
rien. Ce qui le démarre, c'est une tâche cron installée avec l'agent :

```bash
cat /etc/cron.d/rudder-agent
```

```text
0,5,10,15,20,25,30,35,40,45,50,55 * * * * root /opt/rudder/bin/rudder agent check -q >> /var/log/rudder/agent-check/check.log 2>&1
```

Toutes les 5 minutes, `rudder agent check` contrôle l'agent. Tant que
l'agent ne connaît pas son serveur, il ne fait rien. Ensuite, il démarre
`rudder-cf-execd` s'il ne tourne pas. Vous le vérifierez à l'exercice 6.

## 🧭 Exercice 3 : désigner le serveur et envoyer l'inventaire

La sous-commande `policy-server` de `rudder agent` indique à l'agent son
serveur. Elle accepte un nom ou une adresse. Désignez `rudder.lab` :

```bash
sudo rudder agent policy-server rudder.lab
```

La commande ne dit rien quand elle réussit. L'agent garde ce nom dans un
fichier. Relancez `rudder agent info` : quelle ligne a changé ?

**Réponse :** la ligne `Policy server`, qui affiche maintenant `rudder.lab`.
Le fichier lui-même est `/var/rudder/cfengine-community/policy_server.dat` :

```bash
sudo cat /var/rudder/cfengine-community/policy_server.dat
```

```text
rudder.lab
```

L'agent sait maintenant où est son serveur, mais le serveur ignore tout de
lui. La sous-commande `inventory` lui envoie l'inventaire de la machine.
Quelle commande ?

**Réponse :**

```bash
sudo rudder agent inventory
```

Les dernières lignes :

```text
M| State         Technique                 Component                 Key                Message
E| compliant     Inventory                 Inventory                                    The inventory has been successfully sent
info     Rudder agent was run on a subset of policies - not all policies were checked
```

Notez l'identifiant du node, sur la ligne `Node uuid:` au début de la
sortie. Vous le retrouverez dans l'interface.

## ⏳ Exercice 4 : un run avant d'être accepté

L'inventaire est parti. Avant d'aller dans l'interface, prédisez : que fait
l'agent si vous le lancez maintenant ? Applique-t-il des politiques ?
Envoie-t-il un rapport ?

Lancez-le :

```bash
sudo rudder agent run
```

```text
  *  You must accept this node on the server before updating this node            *
  *  This node uses initial policies, some error message are expected until       *
  *  the node is accepted.                                                        *
  *********************************************************************************
ok: Rudder node waiting to be accepted.
```

Puis, à la fin :

```text
info: initial policies, skipping reporting
```

**Réponse :** l'agent tourne avec des politiques de départ, qui ne gèrent
rien sur la machine. Il n'envoie aucun rapport : la dernière ligne le dit.
Tant que le serveur ne l'a pas accepté, la machine n'est pas gérée. Les
lignes `error` de ce run sont annoncées par l'encadré : elles viennent de
l'attente, pas d'une panne.

## ✅ Exercice 5 : accepter la machine en connaissance de cause

Accepter un node, c'est faire confiance à la machine qui a envoyé
l'inventaire : elle recevra les politiques du parc, et ses rapports
compteront dans la conformité. Une machine inconnue qui se déclare dans un
réseau autorisé apparaît au même endroit. On vérifie donc avant d'accepter.

Dans l'interface, ouvrez **Node management**, puis **Pending nodes**. La
page liste les machines qui attendent :

| Hostname | OS | IP addresses | Since |
| --- | --- | --- | --- |
| web-02.lab | Debian GNU/Linux 13 (trixie) | 0:0:0:0:0:0:0:1, 127.0.0.1, fe80:0:0:0:5054:83ff:fefc:12, 10.10.150.13 | 2026-12-14 11:36:40Z |

Quelle information de cette ligne pouvez-vous confronter à la machine
elle-même ? Avec quelle commande, sur `web-02.lab` ?

**Réponse :** l'adresse IP. `hostname -I` affiche les adresses de la
machine :

```bash
hostname -I
```

```text
10.10.150.13
```

Elle correspond à l'adresse listée. L'heure de la colonne **Since** doit
aussi correspondre au moment où vous avez lancé `rudder agent inventory`.

Cliquez sur `web-02.lab` : le détail de l'inventaire s'ouvre. Cherchez les
lignes `Agent` et `Policy server`. Qu'y lisez-vous ?

**Réponse :** `Agent: Rudder (9.2.2 …)` et `Policy server: rudder.lab` :
la version que vous avez installée, et le serveur que vous avez désigné.

Tout concorde. Cochez la case au bout de la ligne, puis cliquez sur
**Accept**. Une fenêtre **Accept nodes in Rudder** demande de confirmer, et
rappelle que la machine recevra les règles du parc. Confirmez avec
**Accept**. La liste affiche alors `No nodes found.`.

## 📨 Exercice 6 : le premier run

Revenez sur `web-02.lab` et lancez un run :

```bash
sudo rudder agent run
```

La fin de la sortie :

```text
E| error         Common                    Update                                       Cannot update configuration policy
E| compliant     Common                    Security parameters                          The internal environment security is acceptable
E| compliant     Common                    CRON Daemon                                  CRON is correctly running
E| compliant     Common                    Log system for reports                       Reports forwarding to policy server was correct
E| compliant     Common                    Events scheduler                             Scheduling internal events was correct
E| compliant     Inventory                 Inventory                                    Next inventory scheduled between 00:00 and 06:00

## Summary #####################################################################
9 components verified in 4 directives
   => 9 components in Enforce mode
      -> 6 compliant
      -> 2 not-applicable
      -> 1 error
Execution time: 0.82s
################################################################################
Reports sent.
```

Comparez la dernière ligne à celle du run d'avant l'acceptation. Qu'est-ce
qui a changé ?

**Réponse :** l'agent écrivait `skipping reporting`, il écrit maintenant
`Reports sent.`. Le rapport est parti. Cette ligne ne dit pas que le serveur
l'a reçu : l'agent l'écrit aussi quand le serveur ne reconnaît plus sa clé, vous le verrez au lab suivant. La
réception se lit côté serveur, vous la verrez à la fin de l'exercice.

La ligne `error` sur `Update` est attendue juste après une acceptation.
L'agent garde quelques minutes la trace de ses échecs de mise à jour
d'avant l'acceptation. Attendez 5 minutes, puis relancez le même run. Que
devient la ligne `Update` ?

**Réponse :**

```text
E| compliant     Common                    Update                                       Policy and configuration library are already up to date. No action required.
```

Le résumé passe à `7 compliant` et `2 not-applicable`, sans erreur.
Vérifiez aussi le service que `rudder agent info` signalait arrêté :

```bash
systemctl is-active rudder-cf-execd
```

```text
active
```

La tâche cron vue à l'exercice 2 l'a démarré. L'agent est maintenant lancé
toutes les 5 minutes, sans vous.

Dans l'interface, ouvrez **Node management**, puis **Nodes**, et cliquez
sur `web-02.lab`. Sur la page du node, la ligne **Agent run log received**
donne l'heure du dernier rapport reçu. C'est elle qui prouve que les
rapports arrivent : elle doit correspondre à l'heure de votre dernier run.

## 🗑️ Exercice 7 : désinstaller l'agent ne retire pas la machine

Une machine qui quitte le parc doit disparaître du serveur. Commençons par
le geste qui ne suffit pas : désinstaller l'agent. Sur `web-02.lab` :

```bash
sudo apt purge rudder-agent
```

```text
Summary:
  Upgrading: 0, Installing: 0, Removing: 1, Not Upgrading: 0
  Freed space: 60.3 MB
```

Prédisez : dans l'interface, `web-02.lab` est-il encore dans la liste
**Nodes** ?

**Réponse :** oui. Rechargez la page du node : il est toujours là, et la
ligne **Agent run log received** reste figée à l'heure du dernier run. Le
serveur ne sait pas que la machine est partie. Il garde un node qui ne
rendra plus jamais de rapport.

Ce node fantôme fausse ce que le serveur affiche du parc. C'est pour cela
que le retrait se fait aussi côté serveur, dans le nettoyage.

## 🧹 Nettoyage

Retirez le node de `web-02.lab` du serveur. Dans l'interface, ouvrez la
page du node (**Node management**, **Nodes**, puis `web-02.lab`), cliquez
sur le bouton **Delete** en haut de la page. Une fenêtre **Delete node**
prévient que toutes les informations de la machine seront retirées de
Rudder. Validez avec **Confirm** : l'interface revient à la liste
**Nodes**, qui ne doit plus montrer que `rudder.lab`.

Si vous avez sauté l'exercice 7, retirez aussi l'agent de `web-02.lab`
(`sudo apt purge rudder-agent`). Un agent encore installé continue de
tourner. Au prochain envoi de son inventaire, à la main ou par l'envoi
planifié chaque nuit entre 00:00 et 06:00, la machine revient dans
**Pending nodes**.

Revenez enfin sur `rudder.lab` :

```bash
exit
```

## 🎯 Le challenge

Enregistrez maintenant `web-01.lab`, seul. L'énoncé détaille ce qui est
attendu :

```bash
dsoxlab challenge rudder-enregistrer-un-agent
```
