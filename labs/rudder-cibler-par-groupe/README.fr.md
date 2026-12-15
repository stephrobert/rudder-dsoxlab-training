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

## 📌 Exercice 1 : créer un groupe statique

Ouvrez **Node management**, puis **Groups**, et cliquez sur **Create**. Dans
la fenêtre, remplissez :

| Champ | Valeur |
|---|---|
| Item to create | Group |
| Group type | Static |
| Name | `Test statique` |

Validez avec **Create**. Le groupe s'ouvre, vide. Il faut maintenant lui dire
quelles machines prendre :

1. ouvrez l'onglet **Criteria** ;
2. cliquez sur le bouton **+** : une ligne apparaît ;
3. choisissez **Node summary**, puis **Hostname**, puis **=** ;
4. écrivez `web-01.lab` dans le dernier champ ;
5. cliquez sur **Search**.

Le tableau du bas affiche la machine trouvée :

```text
Showing 1 to 1 of 1 entry
```

Cliquez sur **Save**, puis confirmez.

**Question :** le bouton **Save** est resté gris jusqu'à un certain moment.
Lequel ?

**Réponse :** jusqu'à **Search**. Rudder vous oblige à lancer la recherche
avant d'enregistrer. Profitez-en pour lire la liste des machines à chaque
fois.

## 🔎 Exercice 2 : créer un groupe dynamique

Créez un second groupe, nommé `Test Debian`, de type **Dynamic**. Son critère
doit retenir les machines dont le système est Debian : cherchez, dans
**Node summary**, l'attribut qui porte le nom du système.

**Prédiction :** les trois machines du parc sont sous Debian. Combien de
machines le groupe va-t-il contenir ? Cliquez sur **Search**.

**Réponse :** deux, `web-01.lab` et `web-02.lab`. L'attribut est
**Operating System Name**, et la valeur **Linux - Debian**. Le serveur
`rudder.lab` remplit le critère, mais un nouveau groupe le laisse dehors.

Enregistrez le groupe.

**Question :** ce critère peut-il servir à viser `web-01.lab` seule ?

**Réponse :** non. Les deux agents ont le même système : tout critère sur
Debian les prend tous les deux.

## 🖥️ Exercice 3 : faire entrer le serveur, puis le sortir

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

**Question :** pourquoi Rudder laisse-t-il le serveur dehors par défaut ?

**Réponse :** une règle prévue pour les agents peut gêner le serveur, par
exemple en installant un service qui prend un port déjà utilisé. Vous
décidez donc vous-même de l'y mettre.

## 🏷️ Exercice 4 : poser une propriété sur une machine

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

## 🎯 Exercice 5 : créer un groupe à partir de la propriété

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

Toutes les fautes ne sont pas signalées ainsi : l'exercice suivant le montre.

## 🚨 Exercice 6 : trouver pourquoi un groupe reste vide

Créez un groupe **dynamique** nommé `Zone test`. Recopiez ce critère tel
quel :

| Objet | Attribut | Comparateur | Valeur |
|---|---|---|---|
| Properties | Name=Value | = | `zone = DMZ` |

Cliquez sur **Search** :

```text
Showing 0 to 0 of 0 entries
```

Aucun message d'erreur, et **Save** est actif : vous pourriez enregistrer ce
groupe vide et l'utiliser dans une règle. Pourtant, `web-01.lab` a bien sa
propriété `zone`.

**Qu'est-ce qui ne va pas ?** Comparez le critère avec la propriété, caractère
par caractère. Corrigez une chose à la fois, et relancez **Search** à chaque
essai.

**Réponse :** il y a deux fautes. Rudder cherche exactement ce que vous
écrivez :

- les espaces autour du `=` comptent. Avec `zone=DMZ`, le groupe est encore
  vide ;
- les majuscules comptent aussi. Avec `zone=dmz`, il contient `web-01.lab`.

**Question :** une règle visait ce groupe vide. Qu'auriez-vous vu sur les
agents ?

**Réponse :** rien du tout, ni effet ni erreur. Quand une règle ne fait rien,
regardez d'abord les membres de son groupe.

## 🧹 Nettoyage

Commencez par la propriété. Sur la page de `web-01.lab`, onglet
**Properties**, passez la souris sur la ligne `zone`, cliquez sur
la croix rouge, puis confirmez.

**Prédiction :** vous n'avez pas touché au groupe `Zone DMZ`. Que
contient-il maintenant ? Rouvrez-le.

**Réponse :** plus aucune machine. Rudder connaît lui-même les propriétés
posées dans l'interface : il met le groupe à jour aussitôt, sans attendre
l'agent.

Supprimez ensuite les groupes que vous avez créés : `Test statique`,
`Test Debian`, `Zone DMZ`, et `Zone test` si vous l'avez enregistré.
Pour chacun, ouvrez le menu **Actions**, puis **Delete**, et confirmez.
Dans la liste, il ne doit rester que les groupes du dossier
**System groups**.

## 🎯 Le challenge

Une machine du parc va servir de cache, et elle seule doit recevoir le
paquet. L'énoncé détaille ce qui est attendu :

```bash
dsoxlab challenge rudder-cibler-par-groupe
```
