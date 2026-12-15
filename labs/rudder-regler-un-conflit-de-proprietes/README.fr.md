# Trouver pourquoi une règle n'arrive pas sur une machine

Au lab précédent, vous avez posé une propriété à la main, dans l'interface.
Une machine peut aussi déclarer les siennes, et un groupe peut en donner une à
toutes ses machines. C'est pratique, mais deux groupes peuvent alors se
contredire.

Vous allez voir les deux cas, et les pannes qui vont avec :

- l'**inventaire**, la description que l'agent envoie au serveur, peut
  contenir des propriétés écrites par un petit script ;
- une propriété posée sur un **groupe** est transmise à chaque machine du
  groupe. On dit que la machine en **hérite**.

Page associée : [Cibler les bonnes machines : groupes et propriétés](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/groupes-proprietes/).
Gardez-la ouverte : si vous ne retrouvez plus un bouton, elle montre le
chemin.

## 🔧 Avant de commencer

Si vous suivez ce cours dans l'espace de formation (TUI), le lab est déjà
lancé. Sinon, lancez-le :

```bash
dsoxlab run rudder-regler-un-conflit-de-proprietes
```

Vous êtes connecté à `rudder.lab`. Tout le cours se joue sur `web-02.lab` :
passez sur cette machine.

```bash
ssh web-02.lab
```

L'interface web est à l'adresse `https://10.10.150.11/rudder`, avec le compte
`admin` et le mot de passe `Admin-Rudder-Lab`.

Le menu **Status**, en haut de l'interface, signale déjà une erreur sur
`web-01.lab`. C'est le sujet du challenge : n'y touchez pas pour l'instant.
Laissez aussi les groupes et la règle déjà présents tels quels.

## 🏷️ Exercice 1 : faire déclarer une propriété par la machine

`web-02.lab` est rangée dans la salle verte. Plutôt que de l'écrire dans
l'interface, vous allez le faire dire à la machine.

À chaque inventaire, l'agent lance les scripts du dossier
`/var/rudder/hooks.d`. Chaque script affiche du JSON, et chaque clé de ce JSON
devient une propriété. Créez le fichier `salle` dans ce dossier :

```bash
sudo nano /var/rudder/hooks.d/salle
```

Voici son contenu. Remplacez les points d'interrogation : la propriété
s'appelle `salle`, et sa valeur est `bleue` (c'est une erreur volontaire, vous
la corrigerez à l'exercice 2).

```sh
#!/bin/sh
echo '{"???": "???"}'
```

Le script doit être exécutable. Donnez-lui ce droit, puis lancez-le
vous-même pour lire ce qu'il affiche :

```bash
sudo chmod +x /var/rudder/hooks.d/salle
/var/rudder/hooks.d/salle
```

Vous devez obtenir :

```json
{"salle": "bleue"}
```

Envoyez maintenant un inventaire au serveur :

```bash
sudo rudder agent inventory
```

La ligne qui compte est celle-ci :

```text
E| compliant     Inventory                 Inventory                                    The inventory has been successfully sent
```

**Question :** ouvrez la page de `web-02.lab` dans l'interface (**Node
management**, puis **Nodes**), onglet **Properties**. Comparez la ligne
`salle` avec une propriété que vous auriez posée à la main. Qu'est-ce qui
change ?

**Réponse :** la ligne porte l'étiquette **inventory**, et elle n'a pas de
bouton pour la modifier ou la supprimer. C'est la machine qui décide : pour
changer la valeur, il faut changer le script.

## 🚨 Exercice 2 : réparer un inventaire qui ne part plus

Faites deux changements sur `web-02.lab`.

1. Dans le script `salle`, remplacez `bleue` par `verte`.
2. Créez un second script, `/var/rudder/hooks.d/etage`, avec ce contenu :

```sh
#!/bin/sh
echo '{"etage": "2"}'
```

Relancez l'inventaire avec la même commande qu'à l'exercice 1 :

```text
E| error         Inventory                 Inventory                                    Could not execute the inventory
```

**Prédiction :** le script `salle`, lui, est correct. Quelle valeur le serveur
affiche-t-il maintenant pour `salle` ? Rechargez la page de la machine.

**Réponse :** toujours `bleue`. Un seul script en défaut bloque tout
l'inventaire, et le serveur garde les anciennes valeurs.

Le message de l'agent ne dit pas pourquoi. Cette commande prépare
l'inventaire dans un dossier d'essai, sans l'envoyer, et en dit un peu plus :

```bash
sudo /opt/rudder/bin/run-inventory --local=/tmp/essai
```

```text
[error] Hook scripts failed, aborting inventory
```

Le problème vient donc des scripts. **Lequel, et pourquoi ?** Comparez les
deux fichiers avec `ls -l` :

```bash
ls -l /var/rudder/hooks.d/
```

**Réponse :** `etage` n'est pas exécutable, il lui manque les `x` que `salle`
possède. Corrigez-le comme vous l'avez fait à l'exercice 1, puis relancez
l'inventaire. Quelques secondes plus tard, la page de la machine affiche
`etage` à `2` et `salle` à `verte`.

**Question :** et si le script était exécutable, mais son JSON mal écrit ?

**Réponse :** l'inventaire échouerait de la même façon. Dans ce cas,
`run-inventory` nomme le script en faute et parle de `invalid JSON`.

## ⚔️ Exercice 3 : provoquer un conflit entre deux groupes

`web-02.lab` passe par un proxy, un serveur qui relaie ses accès au réseau. Deux collègues vont, chacun de son côté, donner l'adresse de
ce proxy à un groupe.

Créez deux groupes **dynamiques**. Leur critère est du même type qu'au lab
précédent : objet **Properties**, attribut **Name=Value**, comparateur **=**.

| Groupe | Valeur du critère |
|---|---|
| `Salle verte` | `salle=verte` |
| `Etage 2` | `etage=2` |

Chacun doit contenir `web-02.lab`. Enregistrez-les.

Sur le groupe `Salle verte`, ouvrez l'onglet **Properties**. Dans la ligne
**Add a new property**, écrivez le nom `proxy` et la valeur
`proxy-salle.lab`, puis cliquez sur le bouton vert **+**. La propriété est
enregistrée aussitôt : le bouton **Save** du groupe ne sert pas ici.

Regardez ensuite l'onglet **Properties** de la machine `web-02.lab` : `proxy`
y est, avec l'étiquette **inherited**. La machine en hérite.

**Prédiction :** vous allez donner aussi `proxy` au groupe `Etage 2`, avec la
valeur `proxy-etage.lab`. Laquelle des deux valeurs la machine va-t-elle
garder ? Ajoutez la propriété, puis cherchez la réponse dans trois endroits :

1. le run de l'agent, sur `web-02.lab`, avec `sudo rudder agent run` ;
2. le menu **Status**, en haut de l'interface ;
3. l'onglet **Properties** de `web-02.lab`.

**Réponse :**

1. le run n'affiche aucune erreur. L'agent n'est au courant de rien ;
2. **Status** est rouge, et **Node configuration errors** passe de 1 à 2 :
   `web-02.lab` a rejoint `web-01.lab` ;
3. la ligne `proxy` porte un triangle rouge. En passant la souris dessus, vous
   lisez la cause :

```text
Inherited property error
ERROR: When trying to find overrides for group property 'proxy'
CAUSE: Several faulty groups are not in a proper inheritance relation, faulty groups are : … (Salle verte), … (Etage 2)
FIX: Define a new parent group for all these faulty groups and then manually define the order in which the overrides should be applied
```

Rudder refuse donc de choisir. Le tableau affiche encore une des deux valeurs,
mais ne vous y fiez pas : tant que le triangle rouge est là, Rudder ne
l'utilise pas.

**Question :** tant que ce conflit dure, que devient une nouvelle règle qui
vise `web-02.lab` ?

**Réponse :** elle n'arrive pas. Le serveur ne sait plus préparer la
configuration de cette machine, et l'agent continue d'appliquer l'ancienne.
Voilà pourquoi son run semble normal.

## 🪜 Exercice 4 : donner un ordre aux deux groupes

Le message de Rudder propose la réparation : un groupe de plus, qui cite les
deux autres dans un ordre choisi. On l'appelle un **sous-groupe**.

Créez un groupe **dynamique** nommé `Ordre proxy`, avec deux critères, dans
cet ordre. Gardez **AND** entre les deux :

| Objet | Attribut | Comparateur | Valeur |
|---|---|---|---|
| Groups | Group ID | = | `Salle verte` |
| Groups | Group ID | = | `Etage 2` |

Il n'y a aucune propriété à poser sur ce groupe. Cliquez sur **Search**,
vérifiez que `web-02.lab` est trouvée, puis enregistrez. Attendez quelques
secondes et rouvrez l'onglet **Properties** de la machine.

**Question :** quelle valeur a gagné ?

**Réponse :** `proxy-etage.lab`, celle du groupe de la **dernière** ligne. Le
triangle rouge a disparu, et **Node configuration errors** est revenu à 1.

**Prédiction :** retournez dans les critères de `Ordre proxy` et échangez les
deux groupes : `Etage 2` sur la première ligne, `Salle verte` sur la seconde.
Quelle valeur attendez-vous ? Relancez **Search**, enregistrez, et vérifiez
sur la machine.

**Réponse :** `proxy-salle.lab`. La dernière ligne l'emporte toujours. Écrivez
donc le groupe le plus général en premier, et le plus précis en dernier.

## 🧹 Nettoyage

Supprimez les trois groupes du cours, avec **Actions** puis **Delete** :
`Ordre proxy` d'abord, puis `Salle verte` et `Etage 2`.

**Question :** pourquoi commencer par `Ordre proxy` ?

**Réponse :** il cite les deux autres. Si vous supprimez `Etage 2` en premier,
Rudder vous prévient qu'un autre groupe s'en sert. `Ordre proxy` se retrouve
alors vide, et **Status** le signale en erreur.

Retirez ensuite les deux scripts de `web-02.lab` :

```bash
sudo rm /var/rudder/hooks.d/salle /var/rudder/hooks.d/etage
```

**Question :** les propriétés `salle` et `etage` sont encore affichées dans
l'interface, sans bouton pour les supprimer. Comment les faire disparaître ?

**Réponse :** en envoyant un nouvel inventaire. La machine ne les déclare
plus, donc le serveur les oublie :

```bash
sudo rudder agent inventory
```

Quittez `web-02.lab` avec `exit`. Il doit rester deux groupes à vous,
`Datacenter Nord` et `Equipe paiement` : ce sont ceux du challenge.

## 🎯 Le challenge

Une règle n'arrive pas sur `web-01.lab`, et l'agent ne signale rien. À vous de
trouver pourquoi :

```bash
dsoxlab challenge rudder-regler-un-conflit-de-proprietes
```
