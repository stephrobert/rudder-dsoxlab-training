# Cibler les bonnes machines avec les groupes Rudder

Une règle s'applique à des groupes de machines. Au lab précédent, vous avez
utilisé un groupe fourni par Rudder, qui contenait tout le parc. Ici, vous
créez les vôtres :

- un groupe **statique** garde la liste des machines trouvées au moment où
  vous l'enregistrez ;
- un groupe **dynamique** garde une question, par exemple « quelles machines
  sont sous Debian ? ». Rudder met la liste à jour quand la réponse change.

`web-01.lab` et `web-02.lab` ont le même système. Pour n'en viser qu'une, il
vous faudra un troisième outil : la **propriété**, une étiquette avec un nom
et une valeur, que vous posez vous-même sur une machine.

Page associée : [Cibler les bonnes machines : groupes et propriétés](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/groupes-proprietes/).
Gardez-la ouverte : si vous ne retrouvez plus un bouton, elle montre le
chemin.

## 🔧 Avant de commencer

Si vous suivez ce cours dans l'espace de formation (TUI), le lab est déjà
lancé. Sinon, lancez-le :

```bash
dsoxlab run rudder-cibler-par-groupe
```

Tout le cours se passe dans l'interface web, à l'adresse
`https://10.10.150.11/rudder`, avec le compte `admin` et le mot de passe
`Admin-Rudder-Lab`. Le parc compte trois machines : le serveur `rudder.lab`,
et les agents `web-01.lab` et `web-02.lab`.

La liste des directives contient déjà `memcached`. Elle sert au challenge :
laissez-la telle quelle.

## 🔎 Exercice 1 : créer un groupe dynamique

Ouvrez **Node management**, puis **Groups**, et cliquez sur **Create**. Dans
la fenêtre, remplissez :

| Champ | Valeur |
|---|---|
| Item to create | Group |
| Group type | Dynamic |
| Name | `Test Debian` |

Validez avec **Create**. Le groupe s'ouvre, vide. Il faut maintenant lui dire
quelles machines prendre, ici celles dont le système est Debian :

1. ouvrez l'onglet **Criteria** ;
2. cliquez sur le bouton **+** : une ligne apparaît ;
3. choisissez **Node summary**, puis cherchez l'attribut qui porte le nom du
   système, et gardez **=** ;
4. choisissez Debian dans le dernier champ.

**Prédiction :** les trois machines du parc sont sous Debian. Combien de
machines le groupe va-t-il contenir ? Cliquez sur **Search**.

**Réponse :** deux, `web-01.lab` et `web-02.lab`. L'attribut est
**Operating System Name**, et la valeur **Linux - Debian**. Le serveur
`rudder.lab` remplit le critère, mais un nouveau groupe le laisse dehors.

Cliquez sur **Save**, puis confirmez. Ce bouton reste gris tant que vous
n'avez pas cliqué sur **Search** : lisez la liste des machines à chaque fois.

**Question :** ce critère peut-il servir à viser `web-01.lab` seule ?

**Réponse :** non. Les deux agents ont le même système : tout critère sur
Debian les prend tous les deux.

## 🖥️ Exercice 2 : faire entrer le serveur, puis le sortir

Le groupe `Test Debian` doit maintenant contenir aussi `rudder.lab`. Ne
changez pas le critère : il est juste. Cherchez, dans l'onglet **Criteria**,
le réglage qui laisse le serveur dehors. Relancez **Search** après l'avoir
changé.

**Réponse :** la case **Include Rudder root**, au-dessus des critères. Une
fois cochée, la recherche rend trois machines :

```text
Showing 1 to 3 of 3 entries
```

Enlevez la coche, relancez **Search**, et vérifiez que vous êtes revenu à
deux machines avant d'enregistrer.

**Question :** qu'est-ce que ce réglage vous évite ?

**Réponse :** une règle SSH ou de pare-feu prévue pour les agents ne touche pas
le serveur. Pour l'y appliquer aussi, vous devez cocher la case vous-même.

## 🏷️ Exercice 3 : poser une propriété sur une machine

`web-01.lab` est placée dans une zone réseau ouverte sur Internet, une DMZ.
Rien, dans la description de la machine, ne le dit à Rudder. Vous allez
l'écrire avec une propriété :

| Nom | Valeur | Format |
|---|---|---|
| `zone` | `dmz` | String |

Une propriété se pose sur la machine, pas sur le groupe. Trouvez la page de
`web-01.lab` et l'endroit où ajouter la propriété.

**Réponse :** **Node management**, puis **Nodes**, puis `web-01.lab`, onglet
**Properties**. Remplissez la ligne **Add a new property**, puis cliquez sur
le bouton vert **+**. La propriété apparaît dans le tableau : elle est déjà
enregistrée, il n'y a pas de bouton **Save**.

## 🎯 Exercice 4 : créer un groupe à partir de la propriété

Créez un groupe **dynamique** nommé `Zone DMZ`. Son critère commence ainsi, à
vous de compléter le dernier champ :

| Objet | Attribut | Comparateur | Valeur |
|---|---|---|---|
| Properties | Name=Value | = | ? |

Le nom de l'attribut vous donne la forme attendue.

**Réponse :** `zone=dmz`. La recherche rend une seule machine,
`web-01.lab`. Enregistrez le groupe.

**Question :** si vous n'écrivez que `dmz`, que se passe-t-il au clic sur
**Search** ?

**Réponse :** Rudder refuse, et le bouton **Save** reste gris :

```text
Inconsistency: When looking for 'key=value', the '=' is mandatory. The left part is a key name, and the right part is the string to look for.
```

Toutes les fautes ne sont pas signalées ainsi : l'exercice 6 le montre.

## 📌 Exercice 5 : comparer un groupe statique et un groupe dynamique

Créez un groupe nommé `Liste DMZ`, cette fois de type **Static**. Donnez-lui
le même critère qu'à `Zone DMZ`, lancez **Search**, puis enregistrez.

Vous avez maintenant deux groupes qui contiennent la même machine,
`web-01.lab` :

| Groupe | Type | Critère |
|---|---|---|
| `Zone DMZ` | Dynamic | `zone=dmz` |
| `Liste DMZ` | Static | `zone=dmz` |

`web-02.lab` rejoint à son tour la DMZ. Posez la propriété `zone`, de valeur
`dmz`, sur cette machine. Ne touchez pas aux groupes.

**Prédiction :** combien de machines chaque groupe contient-il maintenant ?
Écrivez vos deux réponses, puis rouvrez les groupes, onglet **Criteria**.

**Réponse :** `Zone DMZ` en contient deux, `Liste DMZ` une seule. Le groupe
statique garde la liste enregistrée, même si son critère donnerait
aujourd'hui une autre réponse.

**Question :** que faut-il faire pour que `web-02.lab` entre aussi dans
`Liste DMZ` ? Essayez.

**Réponse :** relancer **Search**, puis enregistrer. Il faudra recommencer à
chaque changement du parc.

## 🚨 Exercice 6 : trouver pourquoi un groupe vise la mauvaise machine

On vous demande ceci : « `web-02.lab` garde les sauvegardes. Elle seule doit
être dans le groupe `Sauvegardes`. » Un collègue s'en est chargé. Refaites
exactement ses deux gestes :

1. il pose la propriété `sauvegarde`, de valeur `oui`, sur `web-01.lab` ;
2. il crée le groupe **dynamique** `Sauvegardes`, avec le critère
   **Properties**, **Name=Value**, **=**, `sauvegarde=oui`, et l'enregistre.

Au clic sur **Search**, il a vu ceci :

```text
Showing 1 to 1 of 1 entry
```

Une machine attendue, une machine trouvée, aucun message d'erreur : il a
refermé la page.

**Qu'est-ce qui ne va pas ?** Trouvez la faute, puis dites ce qu'il faut
corriger : le critère, ou autre chose ?

**Réponse :** le nombre est bon, mais pas la machine : le tableau affiche
`web-01.lab`. Le critère est juste. C'est la propriété qui est posée sur la
mauvaise machine.

Réparez sans ouvrir le groupe : sur la page de `web-01.lab`, onglet
**Properties**, passez la souris sur la ligne `sauvegarde`, cliquez sur la
croix rouge, puis confirmez. Posez ensuite la propriété sur `web-02.lab`.

**Prédiction :** faut-il enregistrer de nouveau le groupe `Sauvegardes` ?
Rouvrez-le pour vérifier.

**Réponse :** non. Il est dynamique : il contient déjà `web-02.lab`, et elle
seule.

**Question :** une règle visait ce groupe avant la réparation. Rudder
vous aurait-il prévenu ?

**Réponse :** non. La règle se serait appliquée à `web-01.lab`, sans erreur.
Rudder ne sait pas quelle machine vous vouliez : lisez toujours les noms dans
le tableau, pas seulement leur nombre.

## 🧹 Nettoyage

Retirez d'abord les propriétés que vous avez posées : `zone` sur `web-01.lab`
et sur `web-02.lab`, et `sauvegarde` sur `web-02.lab`.

**Prédiction :** vous n'avez pas touché aux groupes. Que contiennent
maintenant `Zone DMZ` et `Liste DMZ` ? Rouvrez-les.

**Réponse :** `Zone DMZ` est vide. Rudder connaît lui-même les propriétés
posées dans l'interface : il met le groupe à jour aussitôt, sans attendre
l'agent. `Liste DMZ` contient toujours les machines de son dernier
enregistrement, alors que plus aucune ne porte la propriété.

Supprimez ensuite les groupes que vous avez créés : `Test Debian`,
`Zone DMZ`, `Liste DMZ` et `Sauvegardes`.
Pour chacun, ouvrez le menu **Actions**, puis **Delete**, et confirmez.
Dans la liste, il ne doit rester que les groupes du dossier
**System groups**.

## 🎯 Le challenge

Une machine du parc va servir de cache, et elle seule doit recevoir le
paquet. L'énoncé détaille ce qui est attendu :

```bash
dsoxlab challenge rudder-cibler-par-groupe
```
