# Appliquer une première règle Rudder

Dans Rudder, on ne configure pas une machine à la main. On décrit un état
voulu, et l'agent de chaque machine le vérifie et le corrige à chaque run.
Cette description passe par trois objets :

- une **technique** : un savoir-faire fourni par Rudder, par exemple
  « gérer un paquet » ;
- une **directive** : une technique remplie avec vos valeurs, par exemple
  « le paquet `tinyproxy` doit être présent » ;
- une **règle** : elle relie des directives à des groupes de machines.
  Sans règle, une directive ne s'applique nulle part.

Le cours déploie le paquet `tinyproxy` sur le parc, puis provoque deux
pièges qu'on rencontre en exploitation. Le challenge vous demandera de
déployer un autre paquet, seul.

Page associée : [Les concepts de Rudder](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/concepts/).

## 🔧 Avant de commencer

Si vous suivez ce cours dans l'espace de formation (TUI), le lab est déjà
lancé. Sinon, lancez-le :

```bash
dsoxlab run rudder-premiere-regle
```

Vous êtes connecté à `rudder.lab`, le serveur Rudder. Les deux machines
`web-01.lab` et `web-02.lab` ont un agent, accepté par le serveur. Votre
compte a les droits `sudo` sur les trois machines. Le serveur ne porte
encore aucune règle à vous.

L'interface web s'ouvre depuis votre navigateur, à l'adresse
`https://10.10.150.11/rudder`, avec le compte `admin` et le mot de passe
`Admin-Rudder-Lab`.

Le cours travaille surtout sur `web-02.lab`. Pour y passer depuis
`rudder.lab` :

```bash
ssh web-02.lab
```

Pour revenir sur `rudder.lab`, tapez `exit`.

## 🔎 Exercice 1 : trouver la technique

Dans l'interface, ouvrez **Configurations**, puis **Directives**. La
colonne de gauche range les techniques par catégories.

Cherchez la technique qui installe un paquet. Dans quelle catégorie
est-elle ?

**Réponse :** elle s'appelle **Packages**, dans la catégorie
**Application management**.

Toutes les techniques ne sont pas là où on les attend. Où est rangée celle
qui gère un service (démarré, activé au boot) ?

**Réponse :** elle s'appelle **Services**, dans **System settings**, puis
**Process**. Quand une technique ne se trouve pas dans la catégorie qui
semble logique, le champ de recherche en haut de l'arbre fait gagner du
temps.

## 📝 Exercice 2 : une directive seule

Cliquez sur **Packages**, puis sur **Create with latest version**. Le
formulaire s'ouvre avec ce message :

```text
You are creating a new Directive. You must set its parameters before saving.
```

Remplissez-le :

1. onglet **Information**, champ **Name** : il contient déjà `Packages`,
   remplacez-le par `tinyproxy` ;
2. onglet **Parameters**, bloc **Package #1** : dans
   **Package name (or path)**, tapez `tinyproxy` ;
3. laissez **Package state** sur **Present** et la version sur
   **Any version**.

Enregistrez. Rudder demande confirmation (**Create a Directive**) :
cliquez sur **Create**.

Avant de lancer un run, notez sur `web-02.lab` l'identifiant de la
configuration actuelle. C'est la valeur entre crochets de cette ligne :

```bash
sudo rudder agent run
```

```text
Start execution with config [<identifiant>]
```

**Prédiction :** la directive existe maintenant. Que va faire le prochain
run de `web-02.lab` ? Lancez-le, puis cherchez le paquet avec `dpkg -l`.

**Réponse :** rien. L'identifiant de configuration n'a pas changé, et le
résumé compte toujours le même nombre de directives :

```text
9 components verified in 4 directives
```

Aucune ligne `packageManagement`, et `dpkg -l tinyproxy` répond :

```text
dpkg-query: no packages found matching tinyproxy
```

Ces 4 directives sont celles que Rudder applique d'office à chaque machine.
La vôtre n'en fait pas partie : aucune règle ne l'envoie à une machine.

## 🔗 Exercice 3 : la règle

Ouvrez **Configurations**, puis **Rules**, et cliquez sur **Create**.

1. onglet **Information** : nommez la règle `Proxy tinyproxy` ;
2. onglet **Directives** : cliquez sur le nom de la directive `tinyproxy`
   pour l'ajouter ;
3. onglet **Groups** : repérez le groupe **All Linux Nodes** et cliquez sur
   son **+ vert**. Il passe dans la liste
   **Apply to Nodes in any of these Groups**.

Le **+ rouge**, à côté, fait l'inverse : il exclut un groupe. Ne le
touchez pas ici.

L'onglet Information n'a pas de case « activée » : une règle neuve est
active dès sa création. Enregistrez, puis confirmez avec **Create**.

**Prédiction :** sur `web-02.lab`, quel état va afficher la ligne
`packageManagement` du prochain run ? Lancez-le.

**Réponse :** `repaired`. L'agent a trouvé le paquet absent, et l'a
installé :

```text
E| repaired      packageManagement         Package                   tinyproxy          Presence of package tinyproxy in any version  was repaired
```

Le résumé compte maintenant une directive de plus :

```text
11 components verified in 5 directives
```

Vérifiez sur la machine avec `dpkg -l tinyproxy` et `systemctl is-active`.
Le paquet est installé (`ii`), et son service tourne déjà : Debian démarre
le service d'un paquet dès son installation.

**Question :** le groupe **All Linux Nodes** contient-il seulement
`web-01.lab` et `web-02.lab` ? Ouvrez **Node management**, puis
**Groups**, et regardez ce groupe.

**Réponse :** non, il contient aussi `rudder.lab`. Le serveur a son propre
agent, et il installera `tinyproxy` lui aussi. Vérifiez-le sur `rudder.lab`
avec un `sudo rudder agent run`, puis `dpkg -l tinyproxy`. Avant d'appliquer
une règle à un groupe, lisez la liste de ses machines.

## ✅ Exercice 4 : le run suivant

**Prédiction :** relancez un run sur `web-02.lab`. Quel état prend la ligne
`packageManagement` ?

**Réponse :** `compliant`. Le paquet est déjà là, il n'y a rien à faire :

```text
E| compliant     packageManagement         Package                   tinyproxy          Presence of package tinyproxy in any version  was correct
```

Ce passage de `repaired` à `compliant` est le cœur de Rudder : l'agent
corrige une fois, puis se contente de vérifier.

La ligne `Update`, elle, reste `repaired` pendant quelques minutes :

```text
E| repaired      Common                    Update                                       Policy or configuration library were updated
```

L'agent signale qu'il a reçu de nouvelles politiques. Elle repasse en
`compliant` après environ 4 minutes, sans rien faire de votre côté.

Dans la liste des règles, la colonne **Compliance** de `Proxy tinyproxy`
donne la part des contrôles conformes sur les machines du groupe. Elle ne
se remplit qu'au fil des rapports : une machine qui n'a pas encore fait son
run compte comme sans rapport.

## 🩶 Exercice 5 : la règle à « 100 % » qui ne fait rien

Désactivez la règle : ouvrez `Proxy tinyproxy`, menu **Actions**, puis
**Disable**.

Revenez à la liste des règles. La colonne **Status** affiche `Disabled`,
et un badge gris `DISABLED` accompagne le nom. Regardez la colonne
**Compliance**.

**Question :** la barre affiche `100%`. La règle est-elle conforme ?

**Réponse :** non. La barre est **grise**, pas verte. Une règle désactivée
ne vérifie plus rien, et l'API le dit sans ambiguïté : conformité à 0, et
100 % des contrôles sans rapport. Une barre « 100 % » ne se lit jamais sans
sa couleur ni la colonne Status.

Sur `web-02.lab`, retirez le paquet à la main :

```bash
sudo apt purge -y tinyproxy
```

**Prédiction :** la règle existe toujours. Le prochain run va-t-il
réinstaller le paquet ? Lancez-le.

**Réponse :** non. Le résumé est revenu à `9 components verified in
4 directives`, sans ligne `packageManagement`. Une règle désactivée n'est
plus envoyée aux machines.

Le paquet reste en revanche installé sur `web-01.lab` et `rudder.lab` :
désactiver une règle ne défait rien. Rudder arrête de vérifier, il ne
désinstalle pas.

## 🧩 Exercice 6 : la règle réactivée qui ne répare pas

Réactivez la règle : menu **Actions**, puis **Enable**. La colonne Status
repasse à `In application`.

**Prédiction :** `tinyproxy` est absent de `web-02.lab`, et la règle exige
sa présence. Que dit le prochain run ? Lancez-le, puis vérifiez avec
`dpkg -l tinyproxy`.

**Réponse :** le run affirme que tout va bien, et le paquet est absent :

```text
E| compliant     packageManagement         Package                   tinyproxy          Presence of package tinyproxy in any version  was correct
```

```text
dpkg-query: no packages found matching tinyproxy
```

L'agent garde en cache la liste des paquets installés, et ne la relit que
toutes les 60 minutes. Ce cache date d'avant votre `apt purge` : pour
l'agent, `tinyproxy` est toujours là. Le piège ne se présente que si
quelqu'un a modifié la machine à la main, en dehors de Rudder.

**Question :** quelle commande de l'agent remet son état à zéro ? Vous
l'avez déjà croisée au lab précédent.

**Réponse :**

```bash
sudo rudder agent reset
```

```text
ok: Rudder agent state has been reset.
```

Relancez un run. Le paquet revient :

```text
E| repaired      packageManagement         Package                   tinyproxy          Presence of package tinyproxy in any version  was repaired
```

Vérifiez avec `dpkg -l tinyproxy` et `systemctl is-active tinyproxy`.

## 🧹 Nettoyage

Le challenge utilise un autre paquet, et le cours ne doit rien laisser
derrière lui :

1. supprimez la règle `Proxy tinyproxy` : menu **Actions**, puis
   **Delete** ;
2. sur chacune des trois machines, retirez le paquet :

   ```bash
   sudo apt purge -y tinyproxy
   ```

La directive `tinyproxy` peut rester : sans règle, elle ne s'applique
nulle part, comme l'a montré l'exercice 2.

Revenez enfin sur `rudder.lab` :

```bash
exit
```

## 🎯 Le challenge

Les deux serveurs web ont besoin d'un cache Redis, déployé par Rudder et
non à la main. L'énoncé détaille ce qui est attendu :

```bash
dsoxlab challenge rudder-premiere-regle
```
