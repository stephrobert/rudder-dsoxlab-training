# Appliquer une première règle Rudder

Dans Rudder, on décrit un état voulu. À chaque run, l'agent compare cet état
à ce qu'il connaît de la machine, et corrige l'écart qu'il trouve. Cette
description passe par quatre objets :

- une **technique** : un savoir-faire fourni par Rudder, par exemple
  « gérer un paquet » ;
- une **directive** : une technique remplie avec vos valeurs ;
- un **groupe** : les machines visées ;
- une **règle** : elle relie des directives à des groupes.

La leçon vous a montré où se trouvent ces objets dans l'interface. Ici, vous
les créez à partir des valeurs attendues, pour déployer le paquet
`tinyproxy`. Vous dépannez ensuite un déploiement qui échoue, puis vous
faites retirer le paquet par Rudder.

Page associée : [Les concepts de Rudder](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/concepts/).
Gardez-la ouverte : si vous ne retrouvez plus un bouton, elle montre le
chemin.

## 🔧 Avant de commencer

Si vous suivez ce cours dans l'espace de formation (TUI), le lab est déjà
lancé. Sinon, lancez-le :

```bash
dsoxlab run rudder-premiere-regle
```

Vous êtes connecté à `rudder.lab`, le serveur Rudder. Les deux machines
`web-01.lab` et `web-02.lab` ont un agent, accepté par le serveur. Votre
compte a les droits `sudo` sur les trois machines.

L'interface web s'ouvre depuis votre navigateur, à l'adresse
`https://10.10.150.11/rudder`, avec le compte `admin` et le mot de passe
`Admin-Rudder-Lab`.

Depuis `rudder.lab`, passez sur la machine du cours :

```bash
ssh web-02.lab
```

Restez-y tant que le cours ne vous demande pas d'en changer.

## 📝 Exercice 1 : créer la directive

Relevez d'abord l'état de départ. Sur `web-02.lab`, lancez un run :

```bash
sudo rudder agent run
```

Notez deux valeurs :

- l'identifiant de configuration, entre crochets sur la ligne
  `Start execution with config [...]` ;
- le nombre de directives, dans le résumé :

```text
9 components verified in 4 directives
```

Créez maintenant une directive à partir de la technique **Packages**.
Recopiez ces valeurs telles quelles :

| Champ | Valeur |
|---|---|
| Name | `tinyproxy` |
| Package name (or path) | `tinyproxi` |
| Package state | Present |
| Package version | Any version |

Le champ **Name** contient déjà `Packages` : remplacez-le.

**Prédiction :** la directive est enregistrée. Qu'est-ce qui va changer dans
le prochain run de `web-02.lab` ? Lancez-le et comparez avec vos deux
valeurs.

**Réponse :** rien. L'identifiant est le même, et le résumé compte toujours
4 directives. Ce sont celles que Rudder applique d'office à la machine.
Aucune règle ne lui envoie la vôtre.

## 🔗 Exercice 2 : créer la règle

La règle va viser le groupe **All Linux Nodes**. Avant de l'utiliser, ouvrez
**Node management**, puis **Groups**, et comptez ses machines.

**Question :** sur combien de machines le paquet va-t-il s'installer ?

**Réponse :** trois. Le groupe contient `web-01.lab`, `web-02.lab`, et aussi
`rudder.lab` : le serveur a son propre agent. Lisez toujours la liste des
machines d'un groupe avant de lui appliquer une règle.

Créez la règle :

| Élément | Valeur |
|---|---|
| Nom | `Proxy tinyproxy` |
| Directive | `tinyproxy` |
| Groupe inclus | All Linux Nodes |

Elle est active dès sa création.

## 🚨 Exercice 3 : trouver pourquoi le paquet ne s'installe pas

Lancez un run sur `web-02.lab`, puis cherchez le paquet :

```bash
dpkg -l tinyproxy
```

Si le run n'affiche aucune ligne `packageManagement`, le serveur n'a pas
fini de préparer les nouvelles politiques. Relancez le run quelques secondes
plus tard.

Le paquet n'est pas là. Relisez la sortie du run, depuis la première ligne.
**Qu'est-ce qui ne va pas ?**

**Réponse :** le gestionnaire de paquets ne connaît pas ce nom. Le message
est au-dessus du tableau :

```text
E: Unable to locate package tinyproxi
```

Dans le tableau, la ligne du paquet est en `error`. La colonne `Key` porte
le nom demandé :

```text
E| error         packageManagement         Package                   tinyproxi          If you tried to install a virtual package, please use in place the concrete package you want to install.
```

La directive demande `tinyproxi`, avec un `i`. Le nom de la directive, lui,
est juste : Rudder n'en tient pas compte pour choisir le paquet.

Voyez maintenant la même panne côté serveur. Dans **Configurations**, puis
**Rules**, ouvrez `Proxy tinyproxy` et son onglet **Compliance**. Dépliez la
directive.

**Question :** rien n'est installé. Pourquoi la conformité peut-elle
afficher 50 %, et pas 0 ?

**Réponse :** la directive compte deux contrôles. **Package** est en rouge.
**Post-modification script** est en vert : vous n'avez demandé aucun script,
donc rien n'est en défaut. Une conformité partielle se lit en dépliant la
directive, pas sur le seul pourcentage.

Corrigez la directive, puis relancez un run sur `web-02.lab`. La ligne
devient :

```text
E| repaired      packageManagement         Package                   tinyproxy          Presence of package tinyproxy in any version  was repaired
```

Vous lisez déjà `compliant` ? L'agent se lance aussi tout seul, toutes les
5 minutes. Ce run automatique est passé avant vous, et c'est lui qui a
installé le paquet.

Vérifiez sur la machine, avec `dpkg` puis `systemctl`, que le paquet est
installé (`ii`) et que son service est actif.

Les deux autres machines doivent rendre compte à leur tour. Revenez sur
`rudder.lab` :

```bash
exit
```

Lancez-y un run. Passez ensuite sur `web-01.lab` :

```bash
ssh web-01.lab
```

Lancez un run, revenez avec `exit`, puis retournez sur `web-02.lab` :

```bash
ssh web-02.lab
```

Rechargez l'onglet **Compliance** de la règle jusqu'à lire 100 %.

**Prédiction :** que dira la ligne `packageManagement` si vous relancez un
run sur `web-02.lab` ? Vérifiez.

**Réponse :** `compliant`, avec `was correct`. L'agent n'a plus rien à
corriger.

## ⏸️ Exercice 4 : désactiver la règle

Désactivez `Proxy tinyproxy`, par son menu **Actions**. Puis retirez le
paquet à la main sur `web-02.lab` :

```bash
sudo apt purge -y tinyproxy
```

**Prédiction :** le prochain run va-t-il réinstaller `tinyproxy` ? Et le
paquet est-il encore sur `web-01.lab` ? Lancez le run.

**Réponse :** le run ne réinstalle rien. Il est revenu à 4 directives, sans
ligne `packageManagement` : une règle désactivée n'est plus envoyée aux
machines. Si la ligne est encore là, relancez le run quelques secondes plus
tard.

Sur `web-01.lab`, le paquet est toujours installé. Désactiver une règle
arrête la vérification, sans rien désinstaller.

Regardez maintenant la liste des règles, colonnes **Status** et
**Compliance**.

**Question :** la barre de `Proxy tinyproxy` affiche `100%`. La règle
est-elle respectée ?

**Réponse :** on n'en sait rien. La barre est grise, et le statut est
`Disabled`. Une règle désactivée ne vérifie plus rien : ce 100 % ne mesure
aucune conformité.

## 🧩 Exercice 5 : réactiver la règle

Réactivez la règle, par le même menu. Sur `web-02.lab`, lancez un run
jusqu'à revoir la ligne `packageManagement`, puis comparez-la avec
`dpkg -l tinyproxy`.

Le run et la machine se contredisent :

```text
E| compliant     packageManagement         Package                   tinyproxy          Presence of package tinyproxy in any version  was correct
```

```text
dpkg-query: no packages found matching tinyproxy
```

**Question :** qui a retiré le paquet ? L'agent avait-il un moyen de le
savoir ?

**Réponse :** c'est vous, avec `apt`, sans passer par Rudder. L'agent ne
relit pas la liste des paquets à chaque run : il la garde en mémoire
pendant 60 minutes. Pour lui, `tinyproxy` est toujours installé. Si votre
run affiche déjà `repaired`, c'est que ce délai est passé.

Une commande, vue au lab précédent, fait oublier à l'agent tout ce qu'il a
gardé. Retrouvez-la et lancez-la sur `web-02.lab`, puis relancez un run.

**Réponse :** `sudo rudder agent reset`. Le run suivant affiche `repaired`,
et `dpkg -l tinyproxy` montre de nouveau le paquet.

Jouez cette commande sur l'agent concerné, jamais sur `rudder.lab` : le
serveur refuserait les rapports des agents pendant quelques minutes.

## 🗑️ Exercice 6 : faire retirer le paquet par Rudder

Le proxy ne sert plus. Vous avez vu que désactiver la règle ne retire rien,
et qu'un `apt purge` ne traite qu'une machine. Faites retirer `tinyproxy`
des trois machines par Rudder, sans taper `apt`. La règle reste active.

Cherchez quel réglage de la directive changer, puis lancez un run sur
`web-02.lab`.

**Réponse :** le champ **Package state**, à passer de **Present** à
**Absent**. Le run affiche :

```text
E| repaired      packageManagement         Package                   tinyproxy          Absence of package tinyproxy in any version  was repaired
```

Regardez le début de la ligne de `dpkg -l tinyproxy`.

**Question :** il affichait `ii`, il affiche maintenant `rc`. Le paquet
est-il parti ?

**Réponse :** oui. `rc` veut dire que le paquet est désinstallé et que ses
fichiers de configuration sont restés. Rudder a retiré le paquet, sans
purger sa configuration.

Faites de même sur les deux autres machines. Depuis `web-02.lab`, revenez
sur `rudder.lab` avec `exit` et lancez un run. Passez ensuite sur
`web-01.lab` et lancez-en un autre :

```bash
ssh web-01.lab
```

## 🧹 Nettoyage

Le paquet est parti des trois machines. Il reste à supprimer les objets,
dans cet ordre :

1. la règle `Proxy tinyproxy` : menu **Actions**, puis **Delete** ;
2. la directive `tinyproxy` : ouvrez-la dans **Configurations**, puis
   **Directives**, et cliquez sur **Delete**, en haut à droite.

Contrôlez le résultat. Vous êtes sur `web-01.lab` : lancez un run. Il doit
afficher 4 directives, sans ligne `packageManagement`. Sinon, relancez-le
quelques secondes plus tard.

Revenez sur `rudder.lab` :

```bash
exit
```

Vous y êtes pour le challenge : restez-y.

## 🎯 Le challenge

Les deux serveurs web ont besoin d'un cache Redis, déployé par Rudder et
non à la main. L'énoncé détaille ce qui est attendu :

```bash
dsoxlab challenge rudder-premiere-regle
```
