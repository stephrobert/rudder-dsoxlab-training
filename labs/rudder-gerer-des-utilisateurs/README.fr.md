# Gérer des comptes utilisateurs avec Rudder

Pour ouvrir un compte à une personne sur un serveur, vous tapez `groupadd`,
`useradd`, puis vous copiez sa clé SSH. Sur vingt serveurs, vous recommencez
vingt fois. Avec Rudder, vous décrivez le compte une seule fois, et chaque
agent le met en place sur sa machine.

Un compte demande ici trois directives, une par sujet :

| Sujet | Technique |
|---|---|
| Le groupe Unix | **Groups** |
| Le compte | **Users** |
| La clé SSH | **SSH authorised keys** |

Attention au mot « groupe » : le groupe **Unix** rassemble des comptes sur une
machine, le groupe **Rudder** rassemble des machines.

Page associée : [Gérer des comptes utilisateurs sur un groupe](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/premier-cas-usage/).
Gardez-la ouverte : si vous ne retrouvez plus un champ, elle montre le
chemin.

## 🔧 Avant de commencer

Si vous suivez ce cours dans l'espace de formation (TUI), le lab est déjà
lancé. Sinon, lancez-le :

```bash
dsoxlab run rudder-gerer-des-utilisateurs
```

Vous êtes connecté à `rudder.lab`. L'interface web s'ouvre à l'adresse
`https://10.10.150.11/rudder`, avec le compte `admin` et le mot de passe
`Admin-Rudder-Lab`.

Le cours se passe sur `web-01.lab`. Cette machine est déjà dans le groupe
Rudder `Serveurs web`. L'autre groupe, `Serveurs de sauvegarde`, sert au
challenge : laissez-le tel quel.

Vous allez ouvrir un compte à Paul, qui s'occupe des serveurs web. Son compte
s'appelle `paul`, son groupe Unix `webteam`.

## 👥 Exercice 1 : décrire le groupe Unix

Dans **Configurations**, puis **Directives**, la technique **Groups** se
trouve sous **System settings**, **User management**. Cliquez dessus, puis sur
**Create with latest version**.

Donnez à la directive le nom `groupe webteam`. Dans l'onglet **Parameters**,
remplissez un seul champ, **Name**, avec le nom du groupe Unix. Enregistrez.

**Question :** le groupe `webteam` n'existe sur aucune machine. Quel réglage du
formulaire dit à Rudder de le créer ?

**Réponse :** la case **Create the group if it doesn't exist**. Elle est déjà
cochée.

## 👤 Exercice 2 : décrire le compte et sa clé

Créez une deuxième directive, nommée `compte paul`, avec la technique
**Users**. Complétez les valeurs manquantes :

| Champ | Valeur |
|---|---|
| Login name for this account | ? |
| Primary group for this user | ? |
| Password for this account, onglet **Enter pre-hashed value** | `*` |

Paul se connecte avec une clé SSH, pas avec un mot de passe. La valeur `*`
verrouille le mot de passe du compte.

**Réponse :** `paul`, puis `webteam`, le groupe de l'exercice 1.

Créez la troisième directive, nommée `cle paul`, avec la technique **SSH
authorised keys**, sous **Remote access**. Mettez `cle paul` dans **Key tag**
et `paul` dans **Username**. Pour le champ **Key**, regardez les fichiers
préparés pour vous sur `rudder.lab` :

```bash
ls ~/cles
```

**Question :** lequel donnez-vous à Rudder pour Paul ?

**Réponse :** `paul.pub`, la clé publique. L'autre fichier, `paul`, est la clé
privée : elle reste chez son propriétaire. Affichez la clé publique, puis
copiez toute la ligne dans le champ :

```bash
cat ~/cles/paul.pub
```

## 🔢 Exercice 3 : trouver l'ordre suivi par Rudder

Créez la règle `Comptes web` : elle applique vos trois directives au groupe
Rudder `Serveurs web`. Ne lancez rien encore.

Rudder range les directives d'une règle par leur nom, par ordre alphabétique.
L'ordre dans lequel vous les avez créées ou cochées ne compte pas.

**Prédiction :** classez vos trois directives. Au premier run, laquelle peut
réussir ? Écrivez votre réponse, puis passez sur la machine et vérifiez :

```bash
ssh web-01.lab
sudo rudder agent run
```

**Réponse :** l'ordre est `cle paul`, `compte paul`, `groupe webteam`. La clé
passe avant le compte, et le compte avant son groupe. Seul le groupe est
créé. Voici les trois lignes à repérer :

```text
E| error     sshKeyDistribution   SSH key  cle paul  The user paul does NOT exist on this machine, not adding SSH key
E| error     userGroupManagement  Users    paul      The user paul ( Without any defined full name ) can not be created as the group is invalid
E| repaired  groupManagement      Groups   webteam   The group webteam has been updated
```

Si le groupe existe déjà dans votre sortie, l'agent a lancé un run tout seul
avant vous : il le fait toutes les cinq minutes.

Relancez deux fois la même commande, et lisez les lignes `repaired` :

| Run | Ce qui est réparé |
|---|---|
| 1 | le groupe |
| 2 | le compte |
| 3 | la clé |

Rudder finit par y arriver, mais il lui faut trois runs. Sans vous, Paul aurait
attendu plus de dix minutes.

**À vous :** quels noms donner aux directives pour que le groupe passe en
premier, puis le compte, puis la clé ? Renommez-les dans l'interface, onglet
**Information**.

**Réponse :** le plus simple est un numéro devant chaque nom :
`10 groupe webteam`, `20 compte paul`, `30 cle paul`. Relancez un run. Les
lignes de vos directives sont toutes `compliant`, et leur ordre a changé :
`groupManagement` vient maintenant en premier.

**Question :** avec ces noms, combien de runs faut-il sur une machine neuve ?

**Réponse :** deux. Le groupe et le compte sont créés au premier. La clé d'un
compte neuf est toujours posée au run d'après.

Revenez sur `rudder.lab` avec `exit`, et connectez-vous avec la clé de Paul :

```bash
ssh -i ~/cles/paul paul@web-01.lab
```

Tapez `id` pour voir le compte et son groupe, puis `exit`.

## 🔑 Exercice 4 : donner un mot de passe au compte

Paul a maintenant besoin d'un mot de passe. Il ne s'écrit jamais en clair dans
une directive : on donne à Rudder son **empreinte**, un texte calculé à partir
du mot de passe, qui ne permet pas de le relire.

La commande `openssl passwd` calcule cette empreinte. Il lui manque l'option
qui choisit la méthode, ici **SHA512**. Trouvez-la dans l'aide :

```bash
openssl passwd -help
```

**Réponse :** `-6`. Lancez la commande et tapez deux fois un mot de passe
inventé pour l'exercice :

```bash
openssl passwd -6
```

L'empreinte commence par `$6$`. Copiez toute la ligne. Dans la directive
`20 compte paul`, à côté du mot de passe actuel, cliquez sur **Change**,
choisissez **Enter pre-hashed value**, collez l'empreinte et enregistrez.

Sur `web-01.lab`, lancez un run, puis demandez l'état du mot de passe :

```bash
sudo passwd -S paul
```

Le deuxième mot de la réponse donne l'état : `L` pour un mot de passe
verrouillé, `P` pour un mot de passe utilisable.

**Prédiction :** que lisez-vous maintenant ? Et si vous remettez `*` dans la
directive ?

**Réponse :** `P`, puis `L` après un nouveau run. Remettez `*` avant de
continuer : Paul se connecte avec sa clé.

## 💥 Exercice 5 : supprimer le compte à la main

Sur `web-01.lab`, un collègue se trompe de machine et supprime le compte.
Faites comme lui :

```bash
sudo userdel paul
```

Si la commande répond que `paul` est utilisé par un processus, une connexion de
Paul est encore ouverte. Fermez-la, attendez quelques secondes et recommencez.

**Prédiction :** avant de lancer le run, répondez à ces trois questions :

1. La directive du groupe sera-t-elle `compliant` ou `repaired` ?
2. Et celle du compte ?
3. Paul pourra-t-il se connecter juste après ce run ?

Lancez le run :

```bash
sudo rudder agent run
```

```text
E| compliant  groupManagement      Groups    webteam   The group webteam is already present and compliant with the policy
E| repaired   userManagement       Password  paul      User paul password definition  was repaired
E| repaired   userGroupManagement  Users     paul      The user paul ( Without any defined full name ) has been created on the system
E| error      sshKeyDistribution   SSH key   cle paul  The user paul does NOT exist on this machine, not adding SSH key
```

**Réponse :**

1. `compliant` : le groupe Unix est resté.
2. `repaired` : le compte est recréé.
3. Oui, même si la ligne de la clé est en erreur. `userdel` a supprimé le compte,
   mais pas le dossier `/home/paul` : la clé est restée dedans, et le compte
   recréé la retrouve.

Vérifiez depuis `rudder.lab`, avec la commande de connexion de l'exercice 3. Au
run suivant, la ligne de la clé redevient `compliant`.

## 🚨 Exercice 6 : trouver pourquoi un groupe secondaire est refusé

Paul doit aussi faire partie du groupe Unix `sudo`. Un collègue, qui ne sait
plus si ce groupe s'appelle `sudo` ou `wheel`, écrit les deux. Refaites son
geste : dans la directive `20 compte paul`, champ **Secondary groups name for
this user**, mettez `sudo,wheel`, puis enregistrez.

Lancez un run sur `web-01.lab`. Une ligne est en erreur :

```text
E| error  userManagement  User secondary groups  paul  Some groups do not exist. Can't set up secondary groups  could not be repaired
```

Demandez ensuite les groupes de Paul :

```bash
id paul
```

**Qu'est-ce qui ne va pas ?** Le groupe `sudo` existe pourtant. Servez-vous de
`getent group`, suivi d'un nom de groupe, pour trouver la faute.

**Réponse :** `getent group sudo` répond une ligne, `getent group wheel` ne
répond rien. Sous Debian, le groupe `wheel` n'existe pas : c'est le nom utilisé
par Red Hat. Un seul nom faux dans la liste suffit, et Rudder n'ajoute Paul à
aucun des deux groupes.

Corrigez le champ, relancez un run, et vérifiez avec `id paul`.

**Question :** la commande `rudder agent run` s'est terminée sans erreur, même
quand la ligne était rouge. Où voir le problème sans lire chaque run ?

**Réponse :** dans l'interface, sur la règle `Comptes web`. Sa conformité était
passée sous 100 %.

## 🚪 Exercice 7 : retirer le compte

Paul quitte l'équipe. Dans la directive `20 compte paul`, le champ **Policy to
apply on this account** vaut **Create / update**. Vous allez le passer à
**Remove**.

**Prédiction :** sur combien de machines le compte va-t-il disparaître ? Où le
vérifier avant d'enregistrer ?

**Réponse :** sur toutes les machines du groupe Rudder visé par la règle. Ouvrez
`Serveurs web` et lisez la liste : ici, une seule, `web-01.lab`. Avec vingt
machines dans le groupe, le compte partirait des vingt.

Enregistrez, puis lancez un run sur `web-01.lab`.

**Prédiction :** une directive de la règle passe en erreur. Laquelle ?

**Réponse :** `30 cle paul`. Elle veut poser une clé pour un compte qui n'existe
plus. Retirez cette directive de la règle `Comptes web`.

**Question :** que reste-t-il de Paul sur la machine ? Cherchez avec ces trois
commandes :

```bash
getent passwd paul
getent group webteam
ls /home
```

**Réponse :** le compte est parti, mais le groupe Unix `webteam` et le dossier
`/home/paul` sont toujours là. Rudder ne supprime pas les fichiers d'une
personne à votre place.

## 🧹 Nettoyage

Dans l'interface, supprimez la règle `Comptes web`, puis vos trois directives.
Ne supprimez pas les groupes `Serveurs web` et `Serveurs de sauvegarde`.

**Question :** pourquoi commencer par la règle et les directives, avant de
nettoyer la machine ?

**Réponse :** tant que la règle existe, l'agent remet le groupe `webteam` à
chaque run.

Sur `web-01.lab`, retirez ce que Rudder a laissé :

```bash
sudo groupdel webteam
sudo rm -r /home/paul
```

Lancez un dernier run. Le résumé ne compte plus que les directives de Rudder :

```text
9 components verified in 4 directives
```

## 🎯 Le challenge

Une nouvelle collègue a besoin d'un compte sur le serveur de sauvegarde, et
nulle part ailleurs. L'énoncé détaille ce qui est attendu :

```bash
dsoxlab challenge rudder-gerer-des-utilisateurs
```
