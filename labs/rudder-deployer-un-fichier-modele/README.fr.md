# Déployer un fichier de configuration dont une valeur change selon la machine

Deux serveurs nginx ont besoin du même fichier de configuration, sauf un mot :
le nom de l'équipe qui s'occupe de la machine. Vous pourriez écrire deux
fichiers. Avec vingt serveurs, il en faudrait vingt.

Rudder permet d'écrire le fichier une seule fois. Chaque machine y met sa
propre valeur, lue dans une **propriété** de son node. Vous allez le faire avec
deux techniques :

| Technique | Où se trouve le texte du fichier |
|---|---|
| **File content** | dans la directive |
| **File content (from remote template)** | dans un **modèle**, un fichier à trous posé sur le serveur Rudder |

Page associée : [Déployer des fichiers de configuration et des modèles](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/fichiers-modeles/).
Gardez-la ouverte : elle montre les deux façons d'écrire une propriété.

## 🔧 Avant de commencer

Si vous suivez ce cours dans l'espace de formation (TUI), le lab est déjà
lancé. Sinon, lancez-le :

```bash
dsoxlab run rudder-deployer-un-fichier-modele
```

Vous êtes connecté à `rudder.lab`. L'interface web s'ouvre à l'adresse
`https://10.10.150.11/rudder`, avec le compte `admin` et le mot de passe
`Admin-Rudder-Lab`.

nginx tourne déjà sur `web-01.lab` et `web-02.lab`. Le groupe Rudder
`Serveurs nginx` contient ces deux machines.

Vous allez ajouter à nginx une petite page, sur le port 8080, qui donne le nom
de l'équipe. Dans **Nodes**, ouvrez `web-01.lab`, puis `web-02.lab`, et lisez
l'onglet **Properties**.

**Question :** quelle est la valeur de la propriété `equipe` sur chaque
machine ?

**Réponse :** `stock` sur `web-01.lab`, `paiement` sur `web-02.lab`. L'autre
propriété, `datacenter`, sert au challenge.

## 📄 Exercice 1 : écrire le même fichier partout

Dans **Configurations**, puis **Directives**, la technique **File content** se
trouve sous **Distributing files**. Créez une directive nommée
`fichier equipe`. Dans l'onglet **Parameters**, remplissez ces champs :

| Champ | Valeur |
|---|---|
| Full path of the file to manage | `/etc/nginx/conf.d/equipe.conf` |
| Replace content | à cocher |
| Content of the file | le texte ci-dessous |

```nginx
server {
    listen 8080;
    return 200 "equipe stock\n";
}
```

La case **Replace content** est décochée au départ. Sans elle, Rudder ajoute
votre texte à la fin d'un fichier qui existe déjà, au lieu de le remplacer.

Enregistrez. Créez ensuite la règle `Page equipe` : elle applique
`fichier equipe` au groupe `Serveurs nginx`.

Connectez-vous à `web-01.lab`, lancez un run, puis demandez la page :

```bash
ssh web-01.lab
sudo rudder agent run
curl http://localhost:8080
```

Le run annonce que le fichier est écrit, mais la page ne répond pas :

```text
E| repaired  checkGenericFileContent  File  The file /etc/nginx/conf.d/equipe.conf was successfully updated
```

```text
curl: (7) Failed to connect to localhost port 8080
```

**Question :** le fichier est bien là. Que manque-t-il, et quelle commande le
règle ?

**Réponse :** nginx lit sa configuration au démarrage. Il ne sait pas encore
que le fichier existe. Relancez-le :

```bash
sudo systemctl restart nginx
```

`curl` répond maintenant `equipe stock`. Faites la même chose sur `web-02.lab` :
un run, puis la relance de nginx.

**Question :** que répond `web-02.lab`, et pourquoi est-ce faux ?

**Réponse :** `equipe stock` aussi. Cette machine appartient à l'équipe
`paiement`, mais la directive contient un texte fixe.

## 🧩 Exercice 2 : passer le fichier en modèle

Revenez sur `rudder.lab` avec `exit`. Un début de modèle vous attend :

```bash
cat ~/modeles/equipe.conf
```

Les modèles se rangent dans un dossier du serveur Rudder. Copiez le fichier à
sa place, puis ouvrez-le :

```bash
sudo cp ~/modeles/equipe.conf /var/rudder/configuration-repository/shared-files/
sudo nano /var/rudder/configuration-repository/shared-files/equipe.conf
```

**À vous :** remplacez `A_COMPLETER` par la propriété `equipe` du node. La page
associée donne l'écriture à utiliser dans un modèle.

**Réponse :** trois accolades de chaque côté, et le nom de la propriété à la
fin :

```nginx
    return 200 "equipe {{{vars.node.properties.equipe}}}\n";
```

Dans l'interface, créez une directive nommée `modele equipe`, avec la technique
**File content (from remote template)**, sous **Distributing files** :

| Champ | Valeur |
|---|---|
| Template source | **From a File**, déjà choisi |
| Relative template file path | ? |
| Destination file full path | ? |

Le premier chemin part du dossier des modèles. Le second est celui du fichier
sur les agents.

**Réponse :** `equipe.conf`, puis `/etc/nginx/conf.d/equipe.conf`.

Enregistrez. Dans la règle `Page equipe`, retirez `fichier equipe` et mettez
`modele equipe` à sa place. Gardez la directive `fichier equipe` : elle
resservira à l'exercice 7.

**Question :** pourquoi ne pas laisser les deux directives dans la règle ?

**Réponse :** elles écrivent le même fichier. À chaque run, l'une effacerait le
travail de l'autre.

## 🔮 Exercice 3 : comparer les deux agents

**Prédiction :** après un run sur chaque agent, que contiendra
`/etc/nginx/conf.d/equipe.conf` sur `web-01.lab` ? Et sur `web-02.lab` ? Écrivez
les deux lignes `return` avant de vérifier.

Sur chaque agent, lancez un run, puis affichez le fichier et la page :

```bash
sudo rudder agent run
sudo cat /etc/nginx/conf.d/equipe.conf
curl http://localhost:8080
```

**Réponse :** le fichier contient `equipe stock` sur `web-01.lab` et
`equipe paiement` sur `web-02.lab`. Un seul modèle a donné deux fichiers
différents.

**Question :** sur `web-02.lab`, le fichier dit `paiement`, mais la page répond
encore `equipe stock`. Pourquoi ?

**Réponse :** c'est la même raison qu'à l'exercice 1. nginx n'a pas relu son
fichier. Ne le relancez pas : Rudder va s'en charger.

## 🔁 Exercice 4 : relancer nginx quand le fichier change

Ouvrez la directive `modele equipe` et cherchez, en bas de l'onglet
**Parameters**, le champ qui lance une commande sur l'agent. Mettez-y la
commande qui relance nginx, puis enregistrez.

**Réponse :** le champ **Command(s) to run after any modification made on the
destination file**, avec `systemctl restart nginx`.

Sur `web-02.lab`, lancez un run, puis `curl http://localhost:8080`.

**Question :** la page répond toujours `equipe stock`. Relisez le nom du champ.
Pourquoi la commande n'est-elle pas partie ?

**Réponse :** elle part seulement quand le run modifie le fichier. Ici, le
fichier était déjà bon avant le run.

Il faut donc un vrai changement. Sur `rudder.lab`, ouvrez le modèle avec
`sudo nano` et remplacez `equipe` par `serveur de l equipe` au début du texte de
la page. Ne touchez pas à la propriété. Lancez un run sur chaque agent, sans
passer par l'interface :

```text
E| repaired  fileTemplate  Load Template from a file  The copy of the file … was repaired
E| repaired  fileTemplate  Expand template            The expansion of the template … was repaired
E| repaired  fileTemplate  Posthook                   The command systemctl restart nginx from postHook execution  was repaired
```

La page répond `serveur de l equipe stock` sur `web-01.lab`, et
`serveur de l equipe paiement` sur `web-02.lab`.

**Prédiction :** vous lancez un deuxième run tout de suite. nginx est-il relancé
une nouvelle fois ? Notez son heure de démarrage avant et après le run :

```bash
systemctl status nginx
```

**Réponse :** non. Le fichier n'a pas changé, la ligne `Posthook` a disparu du
run, et l'heure de démarrage reste la même.

## ✍️ Exercice 5 : modifier le fichier à la main

Sur `web-01.lab`, gardez une copie du fichier, puis remplacez `stock` par
`compta` :

```bash
sudo cp /etc/nginx/conf.d/equipe.conf /tmp/avant.conf
sudo nano /etc/nginx/conf.d/equipe.conf
sudo diff /tmp/avant.conf /etc/nginx/conf.d/equipe.conf
```

`diff` montre la ligne qui a changé.

**Prédiction :** vous lancez un run. Que montrera la même commande `diff`
ensuite ? nginx sera-t-il relancé ?

```bash
sudo rudder agent run
sudo diff /tmp/avant.conf /etc/nginx/conf.d/equipe.conf
```

**Réponse :** `diff` n'affiche plus rien : Rudder a remis le fichier. La ligne
`Posthook` est de retour, car le run a modifié le fichier.

**Question :** votre version a-t-elle disparu pour de bon ? Regardez dans ce
dossier :

```bash
sudo ls /var/rudder/modified-files
```

**Réponse :** non. L'agent garde une copie du fichier qu'il vient de remplacer.
Son nom commence par `_etc_nginx_conf_d_equipe_conf`.

Effacez votre copie avec `sudo rm /tmp/avant.conf`.

## 🚨 Exercice 6 : trouver pourquoi le modèle est refusé

Une collègue a préparé une nouvelle version du modèle. Sur `rudder.lab`, mettez
son fichier à la place du vôtre :

```bash
sudo cp ~/modeles/equipe-v2.conf /var/rudder/configuration-repository/shared-files/equipe.conf
```

Lancez un run sur les deux agents. Deux lignes sont en erreur :

```text
E| error  fileTemplate  Expand template  The expansion of the template /var/rudder/tmp/templates/equipe.conf in /etc/nginx/conf.d/equipe.conf could not be repaired
E| error  fileTemplate  Put permissions  The application of the rights 700 on the file /etc/nginx/conf.d/equipe.conf, owner=root  group=root could not be repaired
```

**Question :** que répond la page sur chaque agent ? Qu'est devenu le fichier ?

**Réponse :** la page répond comme avant. Rudder n'a pas réussi à remplir le
modèle : il a laissé l'ancien fichier en place.

**Qu'est-ce qui ne va pas ?** Le message ne donne pas la cause. Affichez le
modèle sur `rudder.lab`, et comparez-le à l'onglet **Properties** d'un agent :

```bash
sudo cat /var/rudder/configuration-repository/shared-files/equipe.conf
```

**Réponse :** le modèle demande la propriété `equipes`, avec un `s`. Sur les
agents, elle s'appelle `equipe`.

Corrigez le modèle avec `sudo nano`, puis lancez un run sur chaque agent. La page
répond `page de l equipe stock` sur `web-01.lab`, et `page de l equipe paiement`
sur `web-02.lab`.

## 🕳️ Exercice 7 : retirer la propriété d'une seule machine

Une propriété s'écrit aussi dans **File content**, sans modèle. Ouvrez la
directive `fichier equipe` et remplacez `stock` par la propriété. L'écriture
n'est pas la même que dans un modèle : trouvez-la dans la page associée.

**Réponse :**

```nginx
    return 200 "equipe ${node.properties[equipe]}\n";
```

Enregistrez. Dans la règle `Page equipe`, remettez `fichier equipe` à la place
de `modele equipe`. Lancez un run sur chaque agent et affichez le fichier : il
contient la bonne équipe sur les deux machines. Cette directive ne relance pas
nginx, regardez donc le fichier et non la page.

Faites maintenant ces deux changements dans l'interface :

1. Dans **Nodes**, ouvrez `web-02.lab`, onglet **Properties**, et supprimez la
   propriété `equipe`.
2. Dans la directive `fichier equipe`, remplacez `"equipe` par
   `"contact equipe`, puis enregistrez.

**Prédiction :** `web-01.lab` a toujours sa propriété. Après un run sur chaque
agent, quelles machines auront le nouveau texte ?

Vérifiez, puis regardez la conformité de la règle `Page equipe`.

**Réponse :** aucune des deux. Les runs sont `compliant`, la règle affiche
100 %, et pourtant `web-01.lab` garde lui aussi l'ancien texte.

**Où est le problème ?** Ni les runs ni la règle ne le montrent. Dans
l'interface, ouvrez le menu **Status**, en haut de la page, puis **Details**.

**Réponse :** le menu affiche `Error during policy update`. Le détail nomme la
directive, la propriété et la machine :

```text
When processing directive 'fichier equipe';
Unexpected: Missing property '${node.properties[equipe]}' on node 'web-02.lab'
```

Le serveur prépare les consignes de toutes les machines en même temps. Il lui
manque une valeur pour `web-02.lab` : il s'arrête, et personne ne reçoit rien de
nouveau. Les agents continuent avec leurs anciennes consignes, et ils les
respectent. C'est pour cela que la règle affiche 100 %.

Rendez à `web-02.lab` sa propriété `equipe`, avec la valeur `paiement`.

**Question :** faut-il cliquer sur **Regenerate all policies** ? Regardez le menu
**Status** avant de répondre.

**Réponse :** non. Le menu affiche déjà `Policies updated` : le serveur a
recommencé tout seul. Lancez un run sur chaque agent, les deux fichiers ont
maintenant le nouveau texte.

**Question :** comparez avec l'exercice 6. Quand une valeur manque, que se
passe-t-il dans chaque cas ?

| Technique | Qui est touché | Où le voir |
|---|---|---|
| **File content (from remote template)** | ? | ? |
| **File content** | ? | ? |

**Réponse :** avec un modèle, seule la machine à qui la valeur manque est en
erreur, et son run le montre. Avec **File content**, toutes les machines
attendent, et seul le menu **Status** le montre.

## 🧹 Nettoyage

Dans l'interface, supprimez la règle `Page equipe`, puis les directives
`fichier equipe` et `modele equipe`. Ne supprimez pas le groupe
`Serveurs nginx`, ni les propriétés des agents.

**Question :** le fichier `equipe.conf` va-t-il disparaître des agents au
prochain run ?

**Réponse :** non. Rudder arrête de s'occuper du fichier, mais il ne l'efface
pas.

Sur chaque agent, lancez un run, puis retirez le fichier et relancez nginx :

```bash
sudo rudder agent run
sudo rm /etc/nginx/conf.d/equipe.conf
sudo systemctl restart nginx
```

Le résumé du run ne compte plus que les directives de Rudder :

```text
9 components verified in 4 directives
```

Sur `rudder.lab`, retirez le modèle :

```bash
sudo rm /var/rudder/configuration-repository/shared-files/equipe.conf
```

## 🎯 Le challenge

Chaque serveur nginx doit annoncer le datacenter où il se trouve. L'énoncé
détaille ce qui est attendu :

```bash
dsoxlab challenge rudder-deployer-un-fichier-modele
```
