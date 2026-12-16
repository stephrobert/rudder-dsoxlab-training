# Trouver pourquoi une règle est sous 100 %

Une règle Rudder affiche 87 %. Quelle machine est en cause, quel réglage, et
pourquoi ? Vous allez chercher la réponse toujours dans le même ordre :

| Étape | Où regarder | Ce que vous apprenez |
|---|---|---|
| 1 | la règle ou la machine, dans l'interface | **où** est le problème |
| 2 | le run, sur la machine | **pourquoi** il est là |

Un taux de 100 % demande aussi de la prudence. Il peut venir d'une machine qui
ne répond plus, ou d'une règle qui vérifie trop peu de choses.

Page associée : [Conformité Rudder : lire un taux et trouver l'écart](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/compliance/).
Gardez-la ouverte : elle explique les mots et les couleurs de l'interface.

## 🔧 Avant de commencer

Si vous suivez ce cours dans l'espace de formation (TUI), le lab est déjà
lancé. Sinon, lancez-le :

```bash
dsoxlab run rudder-diagnostiquer-une-non-conformite
```

Vous êtes connecté à `rudder.lab`. L'interface web s'ouvre à l'adresse
`https://10.10.150.11/rudder`, avec le compte `admin` et le mot de passe
`Admin-Rudder-Lab`.

Le groupe Rudder `Serveurs web` contient `web-01.lab` et `web-02.lab`. Ouvrez un
terminal sur chacune des deux machines :

```bash
ssh web-01.lab
```

Dans l'interface, la règle `Outils du portail` et ses trois directives servent
au challenge. La règle est désactivée : n'y touchez pas pendant le cours.

Après chaque changement dans l'interface, attendez une dizaine de secondes avant
de lancer un run. Si le run ne montre pas le changement, relancez-le un peu plus
tard.

## 🔍 Exercice 1 : prédire un taux

Dans **Configurations**, puis **Directives**, créez deux directives.

La première s'appelle `accueil web`, avec la technique **File content** :

| Champ | Valeur |
|---|---|
| Full path of the file to manage | `/etc/accueil-web.txt` |
| Replace content | à cocher |
| Content of the file | `Bienvenue` |

La seconde s'appelle `outil web`, avec la technique **Packages** :

| Champ | Valeur |
|---|---|
| Package name (or path) | `ncdu` |
| Package state | Present |
| Package version | This specific version: |
| Specific package version | `9.9` |

Créez ensuite la règle `Socle web`. Elle applique ces deux directives au groupe
`Serveurs web`.

La version 9.9 de `ncdu` n'existe pas : Rudder ne pourra pas l'installer.

**Prédiction :** sur chaque machine, `accueil web` compte six composants et
`outil web` en compte deux. Un seul composant sera en erreur. Quel taux la règle
affichera-t-elle ? Écrivez votre calcul, puis lancez un run sur les deux
machines :

```bash
sudo rudder agent update
sudo rudder agent run
```

La première commande télécharge les politiques à jour, la seconde les applique. Dans
la suite du cours, « lancez un run » veut dire : lancez ces deux commandes.

**Réponse :** 7 composants sur 8 sont bons, soit 87,5 %. La page **Rules**
affiche une part turquoise de 87 % et une part rouge de 12 %, sans les décimales.

## 🧭 Exercice 2 : partir de la machine

Un collègue vous dit seulement : « `web-01.lab` n'est pas à 100 % ».

**À vous :** sans ouvrir la page de la règle, trouvez la directive et le
composant en erreur. Par quelle page passez-vous ?

**Réponse :** **Node management**, **Nodes**, `web-01.lab`, puis l'onglet
**Compliance**. Dépliez `Socle web`, `outil web`, puis **Package**. La ligne
`ncdu` porte l'état **Error** et ce message :

```text
If you tried to install a virtual package, please use in place the concrete package you want to install.
Presence of package ncdu in version 9.9  could not be repaired
```

**Question :** la première phrase parle d'un « paquet virtuel ». Est-ce la cause
de l'erreur ?

**Réponse :** non. C'est un conseil que Rudder affiche quand l'installation
échoue. La seconde phrase dit ce qui a échoué, mais pas encore pourquoi.

## 🚨 Exercice 3 : lire la cause et corriger

Sur `web-01.lab`, relancez un run et lisez aussi les lignes placées **avant** le
tableau.

**Question :** quelle ligne donne la cause ?

**Réponse :**

```text
E: Version '9.9' for 'ncdu' was not found
```

Ce message vient de `apt`. L'interface ne le montre pas : il faut lancer un run
sur la machine pour le voir.

Demandez maintenant à `apt` quelle version il propose :

```bash
apt-cache policy ncdu
```

**À vous :** dans la directive `outil web`, quel champ faut-il changer pour
accepter la version que propose `apt`, aujourd'hui comme après une mise à jour ?

**Réponse :** **Package version**, à mettre sur **Any version**.

Enregistrez, puis lancez un run sur les deux machines. La ligne du paquet passe
à `repaired` :

```text
E| repaired  packageManagement  Package  ncdu  Presence of package ncdu in any version  was repaired
```

La règle `Socle web` est à 100 %.

## 🔇 Exercice 4 : 100 %, mais une machine ne répond plus

Sur `rudder.lab`, lancez ce script sans lire son contenu :

```bash
~/exercice-4.sh
```

Il a changé l'état d'un agent. Regardez la page **Rules** : `Socle web` est
toujours à 100 %.

**À vous :** quelle machine ne travaille plus ? Posez la question à chaque agent
avec cette commande :

```bash
sudo rudder agent health
```

**Réponse :** `web-01.lab` répond `OK`. `web-02.lab` répond
`Rudder agent disabled`.

**Question :** pourquoi la règle est-elle encore à 100 % ?

**Réponse :** Rudder affiche le dernier rapport reçu, et celui de `web-02.lab`
était bon. Il attend une dizaine de minutes avant de considérer la machine comme
muette.

**Prédiction :** si vous ne faites rien, quel taux affichera la règle dans dix
minutes ?

**Réponse :** 50 %. Les 8 composants de `web-02.lab` passeront à **No report**,
et seuls les 8 composants de `web-01.lab` resteront bons.

N'attendez pas. Le message de `web-02.lab` donne la commande qui répare.
Lancez-la avec `sudo`, puis lancez un run et vérifiez avec
`sudo rudder agent health`.

Un agent peut se taire pour d'autres raisons qu'une suspension. La leçon sur les
agents donne l'ordre des vérifications, avec une commande pour chacune :
[Que faire quand un agent ne remonte rien ?](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/agents/#que-faire-quand-un-agent-ne-remonte-rien-).
Lisez cette section avant de passer au challenge.

## 👯 Exercice 5 : une règle sans résultat, des machines à 100 %

Sur `rudder.lab`, lancez ce deuxième script :

```bash
~/exercice-5.sh
```

Il crée une règle nommée `Web accueil`. Attendez quelques secondes, puis lancez
un run sur les deux machines.

Dans la page **Rules**, la barre de `Web accueil` est grise. Elle porte
« 100% », mais c'est la part de **No report** : la règle n'a reçu aucun
résultat, son taux est de 0 %. Pourtant, les deux machines sont à 100 %.

**Qu'est-ce qui ne va pas ?** Comparez les directives et les groupes des règles
`Web accueil` et `Socle web`.

**Réponse :** les deux règles appliquent `accueil web` au même groupe. L'agent ne
traite cette directive qu'une fois, et Rudder range le résultat dans une seule
des deux règles, ici `Socle web`.

**Question :** laquelle des deux règles faut-il supprimer ?

**Réponse :** `Web accueil`, qui n'apporte rien de plus. Supprimez la règle, mais
gardez la directive `accueil web` : `Socle web` s'en sert.

## 📏 Exercice 6 : une règle à 100 % qui ne vérifie pas tout

`Socle web` est de nouveau à 100 %. Votre équipe demande aussi que chaque
serveur web ait un fichier `/etc/limites-web.conf`, avec cette ligne :

```text
connexions = 200
```

**Question :** ce fichier existe-t-il sur `web-01.lab` ? La règle vous l'a-t-elle
signalé ?

**Réponse :** il n'existe pas, et la règle n'en dit rien. Elle ne mesure que ce
que vous lui avez demandé.

**À vous :** ajoutez cette exigence à `Socle web`, avec une directive nommée
`limites web`. Elle doit signaler l'écart sans créer le fichier. Quel réglage
choisissez-vous ?

**Réponse :** **Policy mode** sur **Audit**, dans l'onglet **Information** de la
directive.

**Prédiction :** la nouvelle directive compte six composants, dont un en écart.
Quel sera le taux de la règle après un run sur les deux machines ?

**Réponse :** 13 composants sur 14 sont bons, soit 92,86 %.

**Question :** le taux a baissé. Les machines sont-elles en moins bon état
qu'avant ?

**Réponse :** non, rien n'a changé sur elles. La règle demande plus de choses, et
elle montre un manque qui était déjà là.

Passez `limites web` en **Enforce**, puis lancez un run sur les deux machines :
le fichier est créé et la règle revient à 100 %.

## 🧩 Exercice 7 : garder une machine à part

`web-02.lab` est en travaux. Son fichier `/etc/accueil-web.txt` doit contenir
`Maintenance en cours` pendant quelques semaines.

Voici ce qu'il faut obtenir :

- sur `web-02.lab`, Rudder ne remplace plus ce message ;
- sur `web-01.lab`, Rudder continue de corriger ce fichier ;
- `outil web` et `limites web` restent vérifiées sur les deux machines ;
- une note, sur la page de `web-02.lab`, explique l'exception.

**Question :** pourquoi ne pas exclure simplement `web-02.lab` de `Socle web` ?

**Réponse :** une exclusion porte sur toute la règle. `outil web` et
`limites web` ne seraient plus vérifiées non plus sur cette machine.

**Question :** que se passe-t-il si vous écrivez le message dans le fichier avant
de toucher à Rudder ?

**Réponse :** le prochain run le remplace par `Bienvenue`. Passez d'abord
`accueil web` en **Audit**, le temps de préparer l'exception.

**À vous :** écrivez la suite des gestes, puis faites-les. Trois indications :

- une directive seule dans sa règle peut avoir ses propres exclusions ;
- dans l'onglet **Groups** d'une règle, le **+** rouge exclut un groupe. Il faut
  ensuite cliquer sur **Confirm**, puis sur **Save**, puis sur **Update** ;
- la note s'écrit dans le champ **Documentation** de la page de la machine. Elle
  tient en 255 caractères et s'enregistre avec la coche.

**Réponse :** voici un ordre qui ne perd jamais le message.

1. Passez `accueil web` en **Audit** et lancez un run sur `web-02.lab`.
2. Sur `web-02.lab`, écrivez `Maintenance en cours` dans le fichier.
3. Retirez `accueil web` de `Socle web`, puis mettez-la seule dans une nouvelle
   règle, `Accueil`, sur le groupe `Serveurs web`.
4. Créez un groupe `Exceptions accueil` qui contient seulement `web-02.lab`, et
   excluez-le de la règle `Accueil`.
5. Lancez un run sur les deux machines : les deux règles sont à 100 %.
6. Repassez `accueil web` en **Enforce**.
7. Écrivez la note : la raison, qui a décidé, et la date à laquelle revoir
   l'exception.

Pour vérifier, remplacez le contenu du fichier par `essai` sur `web-01.lab`,
puis lancez un run sur les deux machines et affichez le fichier :

```bash
cat /etc/accueil-web.txt
```

`web-01.lab` affiche `Bienvenue`, et `web-02.lab` garde `Maintenance en cours`.

**Question :** les deux règles sont à 100 %. Qu'est-ce qui rappelle encore que
`web-02.lab` est différente ?

**Réponse :** le groupe exclu et votre note. Le taux, lui, ne montre plus rien.

## 🧹 Nettoyage

Dans l'interface :

1. supprimez les règles `Socle web` et `Accueil`, et `Web accueil` si elle est
   encore là ;
2. supprimez les directives `accueil web`, `outil web` et `limites web` ;
3. supprimez le groupe `Exceptions accueil` ;
4. effacez la note sur la page de `web-02.lab`.

Gardez le groupe `Serveurs web`, la règle `Outils du portail` et ses trois
directives : le challenge en a besoin.

Sur chaque agent, vérifiez que l'agent est actif, puis lancez un run :

```bash
sudo rudder agent health
sudo rudder agent update
sudo rudder agent run
```

La première répond `OK`. Le résumé du run annonce
`9 components verified in 4 directives` : vos directives n'y sont plus. Retirez
ensuite ce que Rudder avait posé :

```bash
sudo rm /etc/accueil-web.txt /etc/limites-web.conf
sudo apt purge ncdu
```

Depuis votre poste, vérifiez que le challenge n'est pas commencé :

```bash
dsoxlab check rudder-diagnostiquer-une-non-conformite
```

Le score est de 0.

## 🎯 Le challenge

Deux pannes font baisser la même règle, et elles n'ont pas la même cause.
L'énoncé détaille ce qui est attendu :

```bash
dsoxlab challenge rudder-diagnostiquer-une-non-conformite
```
