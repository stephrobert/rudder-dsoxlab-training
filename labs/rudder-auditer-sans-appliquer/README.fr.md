# Vérifier une machine sans la modifier : Audit et Enforce

Vous voulez appliquer une nouvelle règle à des serveurs déjà en service. Que
va-t-elle changer sur chacun ? Rudder sait répondre avant de toucher à quoi que
ce soit. Il a deux modes :

| Mode | Ce que fait l'agent devant un écart |
|---|---|
| **Audit** | il le signale et laisse la machine comme elle est |
| **Enforce** | il le corrige |

Le mode se règle à plusieurs endroits, et deux réglages peuvent se contredire.
Vous allez voir lequel l'emporte.

Page associée : [Audit et Enforce](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/audit-enforce/).
Gardez-la ouverte : elle explique où se trouve chaque réglage.

## 🔧 Avant de commencer

Si vous suivez ce cours dans l'espace de formation (TUI), le lab est déjà
lancé. Sinon, lancez-le :

```bash
dsoxlab run rudder-auditer-sans-appliquer
```

Vous êtes connecté à `rudder.lab`. L'interface web s'ouvre à l'adresse
`https://10.10.150.11/rudder`, avec le compte `admin` et le mot de passe
`Admin-Rudder-Lab`.

Le groupe Rudder `Serveurs web` contient `web-01.lab` et `web-02.lab`. Sur ces
deux machines, un fichier limite le nombre de fichiers qu'un programme peut
ouvrir. Connectez-vous à `web-01.lab` et lisez-le :

```bash
ssh web-01.lab
cat /etc/security/limits.d/90-equipe.conf
```

**Réponse :** `* soft nofile 4096`. La limite est la même sur `web-02.lab`.

Dans l'interface, la règle `Journaux du portail` et la directive
`rotation portail` servent au challenge. N'y touchez pas pendant le cours.

## 🔍 Exercice 1 : passer une directive en Audit

Dans **Configurations**, puis **Directives**, créez une directive nommée
`limites equipe` avec la technique **File content**, sous
**Distributing files**. Remplissez l'onglet **Parameters** :

| Champ | Valeur |
|---|---|
| Full path of the file to manage | `/etc/security/limits.d/90-equipe.conf` |
| Replace content | à cocher |
| Content of the file | `* soft nofile 4096` |

**À vous :** avant d'enregistrer, ouvrez l'onglet **Information**. Quel réglage
fait que cette directive ne modifiera jamais le fichier ?

**Réponse :** **Policy mode**, à mettre sur **Audit**. Au départ, il est sur
**Global mode (enforce)** : la directive suit alors le réglage général du
serveur, et elle corrige.

Enregistrez. Créez ensuite la règle `Limites equipe`, qui applique
`limites equipe` au groupe `Serveurs web`.

Sur `web-01.lab`, lancez un run :

```bash
sudo rudder agent run
```

Cherchez la ligne du fichier :

```text
A| compliant     checkGenericFileContent   File                      /etc/security/lim| The file /etc/security/limits.d/90-equipe.conf was already in accordance with the policy
```

**Question :** les lignes du run commencent par `A` ou par `E`. Que veut dire
cette lettre ?

**Réponse :** c'est le mode appliqué, `A` pour Audit et `E` pour Enforce. Les
lignes propres à Rudder restent en `E` : seule votre directive est en Audit.

## ✍️ Exercice 2 : modifier le fichier à la main

Toujours sur `web-01.lab`, remplacez `4096` par `512` :

```bash
sudo nano /etc/security/limits.d/90-equipe.conf
```

**Prédiction :** vous lancez un run. Quel état portera la ligne du fichier ? Que
contiendra le fichier ensuite ? Écrivez vos deux réponses, puis vérifiez.

```bash
sudo rudder agent run
cat /etc/security/limits.d/90-equipe.conf
```

**Réponse :** l'état est `non-compliant`, et le fichier contient toujours `512` :

```text
A| non-compliant checkGenericFileContent   File                      /etc/security/lim| The file /etc/security/limits.d/90-equipe.conf could not be updated
```

**Question :** le message dit `could not be updated`, « n'a pas pu être mis à
jour ». L'agent a-t-il essayé de corriger le fichier ?

**Réponse :** non. En Audit, il compare et s'arrête là. Fiez-vous à la lettre
`A` et à l'état `non-compliant`, pas à cette phrase.

Dans l'interface, ouvrez la règle `Limites equipe`, onglet **Compliance**, puis
dépliez la directive et son composant **File**. `web-01.lab` y apparaît : le
serveur a reçu l'écart.

## 🔁 Exercice 3 : laisser passer un deuxième run

**Prédiction :** vous relancez un run sans rien changer. L'écart sera-t-il
encore là ? Lancez un run pour vérifier.

**Réponse :** oui, avec la même ligne :

```text
A| non-compliant checkGenericFileContent   File                      /etc/security/lim| The file /etc/security/limits.d/90-equipe.conf could not be updated
```

Une directive en Audit signale l'écart à chaque run. Elle ne le fait jamais
disparaître.

## 🎯 Exercice 4 : passer la directive en Enforce

L'essai en Audit vous a montré l'écart sans rien toucher. Vous voulez maintenant
que la directive corrige le fichier sur les deux machines.

**À vous :** quel réglage changez-vous, et sur quelle page ?

**Réponse :** le champ **Policy mode** de la directive `limites equipe`, onglet
**Information**, à passer sur **Enforce**. Les deux nodes restent sur
**Global mode**.

**Prédiction :** sur `web-01.lab`, le fichier contient toujours `512`. Quelle
lettre et quel état portera la ligne du fichier au prochain run ? Que contiendra
le fichier ?

Passez la directive en **Enforce** et enregistrez-la. Attendez quelques
secondes, puis lancez un run sur `web-01.lab` et affichez le fichier.

**Réponse :** la lettre est `E`, l'état `repaired`, et le fichier contient de
nouveau `4096` :

```text
E| repaired      checkGenericFileContent   File                      /etc/security/lim| The file /etc/security/limits.d/90-equipe.conf was successfully updated
```

Si la ligne dit `compliant` au lieu de `repaired`, un run automatique est passé
avant le vôtre.

## 🔮 Exercice 5 : deux réglages qui se contredisent

La directive dit Enforce. Un node a aussi son propre réglage : dans **Nodes**,
ouvrez `web-01.lab`, puis l'onglet **Settings**, rubrique **Policy mode**.

Toujours sur `web-01.lab`, remplacez `4096` par `256` dans le fichier :

```bash
sudo nano /etc/security/limits.d/90-equipe.conf
```

**Prédiction :** vous allez mettre le node `web-01.lab` en Audit, alors que la
directive reste en Enforce. Quelle lettre portera la ligne du fichier au
prochain run ? Que contiendra le fichier ? Écrivez vos réponses avant de toucher
à l'interface.

Dans la rubrique **Policy mode** du node, choisissez **Audit**, puis cliquez sur
le bouton **Save changes** de cette rubrique : la page en a un par rubrique.
Confirmez, lancez un run, puis affichez le fichier.

**Réponse :** la lettre est `A`, l'état `non-compliant`, et le fichier garde
`256` :

```text
A| non-compliant checkGenericFileContent   File                      /etc/security/lim| The file /etc/security/limits.d/90-equipe.conf could not be updated
```

La fenêtre de confirmation le disait déjà : « Directives will never be enforced
on this node, regardless of their policy mode. »

Ce résultat suppose que la surcharge est permise : un node ou une directive
peut alors choisir un autre mode que le réglage global. Vérifiez-le dans
**Administration**, **Settings**, onglet **General settings**, rubrique
**Policy mode**. Sous la question **Allow overrides on this default setting?**,
le bouton **Yes** est sélectionné, et le texte à sa droite le confirme : « Make
this setting a default only and allow overrides on a per-node or per-directive
basis. » Quand la surcharge est permise, Audit l'emporte entre un node et une
directive.

**Question :** vous auriez aussi pu laisser la directive en Audit et mettre
`web-01.lab` en Enforce. Le fichier aurait-il été corrigé ?

**Réponse :** non, pour la même raison. Tant que la surcharge est permise, un
seul des deux réglages en Audit suffit à bloquer la correction. Si elle est
interdite, le réglage global s'applique partout : la page associée l'explique,
section « Où se règle le mode ».

L'essai est terminé. Remettez `web-01.lab` sur **Global mode**, enregistrez,
puis lancez un run. Le fichier revient à `4096`.

## 🚨 Exercice 6 : « ma directive en Enforce ne répare rien »

Revenez sur `rudder.lab` :

```bash
exit
```

Ce script change un réglage dans Rudder. Lancez-le sans lire son contenu :

```bash
~/exercice-6.sh
```

Reconnectez-vous à `web-01.lab`, remplacez `4096` par `128` dans le fichier,
puis lancez un run. Le fichier garde `128`. Pourtant, la directive
`limites equipe` est toujours en Enforce.

**Qu'est-ce qui ne va pas ?** Commencez par la ligne du fichier dans le run :
quelle lettre porte-t-elle ? Cherchez ensuite quel réglage peut l'expliquer.

**Réponse :** la lettre est `A` : un réglage en Audit l'a emporté. Vérifiez
d'abord la surcharge, au même endroit qu'à l'exercice 5. Si elle était
interdite, le réglage global suffirait à expliquer le `A`. Elle est permise :
le `A` vient donc de la directive ou du node. La directive est en Enforce, c'est
donc le node qui est en Audit. La page de `web-01.lab`, onglet **Settings**, le
confirme.

Corrigez ce réglage, puis lancez un run : la ligne porte `E| repaired` et le
fichier contient `4096`.

**Question :** pourquoi ne pas s'être fié au mode affiché sur la page de la
directive ?

**Réponse :** cette page montre ce que vous avez réglé. Seul le run montre ce que
la machine a appliqué.

## 🧹 Nettoyage

Dans l'interface :

1. supprimez la règle `Limites equipe`, puis la directive `limites equipe` ;
2. vérifiez que `web-01.lab` et `web-02.lab` sont sur **Global mode**, dans leur
   onglet **Settings**.

Gardez le groupe `Serveurs web`, la règle `Journaux du portail` et la directive
`rotation portail` : le challenge en a besoin.

Sur `web-01.lab`, où vous êtes, lancez un run, puis affichez le fichier une
dernière fois. Faites de même sur `web-02.lab` : revenez sur `rudder.lab` avec
`exit`, puis connectez-vous à `web-02.lab`.

Il contient `* soft nofile 4096`, comme au départ, et le run ne parle plus de
lui. Depuis votre poste, vérifiez que le challenge n'est pas commencé :

```bash
dsoxlab check rudder-auditer-sans-appliquer
```

Le score est de 0.

## 🎯 Le challenge

Une règle prête doit corriger un serveur sans toucher à l'autre. L'énoncé
détaille ce qui est attendu :

```bash
dsoxlab challenge rudder-auditer-sans-appliquer
```
