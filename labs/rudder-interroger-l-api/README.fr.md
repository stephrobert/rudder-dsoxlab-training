# Piloter Rudder par son API REST avec curl et jq

Un appel d'API parle au serveur Rudder, jamais aux machines. Le serveur répond
`success` dès qu'il a enregistré la demande, et la machine ne change qu'à son
prochain run. Vous allez créer un compte API et ranger son jeton, vérifier le
serveur avant de lui envoyer ce jeton, lire des nodes, puis écrire une
propriété et une règle avec `curl` et `jq`.

Page associée : [Piloter Rudder par son API REST avec curl et jq](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/api-rest/).
Gardez-la ouverte : elle explique chaque réponse de l'API.

## 🔧 Avant de commencer

Si vous suivez ce cours dans l'espace de formation (TUI), le lab est déjà
lancé. Sinon, lancez-le :

```bash
dsoxlab run rudder-interroger-l-api
```

Vous êtes connecté à `web-01.lab`, le poste d'où partent les appels. Le nom
`rudder.lab` s'y résout, et `curl`, `jq` et `openssl` sont installés.
L'interface web s'ouvre à l'adresse `https://10.10.150.11/rudder`, avec le
compte `admin` et le mot de passe `Admin-Rudder-Lab`.

La directive `Configuration API`, le groupe `Serveurs API` et la propriété
`site=lyon` de `web-02.lab` servent au challenge. N'y touchez pas pendant le
cours. Les exercices portent sur `web-01.lab`, sur la directive
`Message du cours` et le groupe `Postes du cours` préparés pour vous, et sur des
objets que vous créez puis retirez.

## ⏸️ Exercice 1 : créer un compte en lecture seule

Dans l'interface, ouvrez **Users & access**, puis **API accounts**. Créez un
compte nommé `cours-lecture`.

**À vous :** quel droit le formulaire propose-t-il par défaut, et lequel
choisissez-vous pour un compte qui ne fait que lire ?

**Réponse :** `Full access` est présélectionné. Choisissez `Read only`. Fixez
aussi la date de fin à une semaine : un compte sans fin reste valable jusqu'à ce
que quelqu'un le supprime.

Le jeton ne s'affiche qu'une fois. Copiez-le, sans le coller dans le terminal.
Sur `web-01.lab`, créez d'abord le fichier vide, avec les bons droits :

```bash
install -m 600 /dev/null entete-cours-lecture
```

Ouvrez-le avec `vi` et collez une seule ligne, en remplaçant `<jeton>` par le
jeton copié :

```text
X-API-Token: <jeton>
```

Enregistrez, puis lisez les droits du fichier avec `ls -l entete-cours-lecture`.

**Réponse :** la ligne commence par `-rw-------`. Seul le compte `ansible` lit
le fichier, et le jeton n'est passé ni par l'historique ni par une variable.

## 🔒 Exercice 2 : vérifier le serveur avant de lui donner le jeton

Récupérez le certificat que présente le serveur :

```bash
openssl s_client -connect rudder.lab:443 -servername rudder.lab < /dev/null 2>/dev/null | openssl x509 -out rudder.pem
```

La leçon explique cette commande, dans la section « Comment vérifier le serveur
avant de lui donner le jeton ? ».

Lisez son empreinte :

```bash
openssl x509 -in rudder.pem -noout -fingerprint -sha256
```

**À vous :** avec quoi comparez-vous cette empreinte ?

**Réponse :** avec celle du fichier de certificat, lue sur le serveur lui-même :

```bash
ssh rudder.lab sudo openssl x509 -in /opt/rudder/etc/ssl/server.cert -noout -fingerprint -sha256
```

Les deux lignes sont identiques. Faites maintenant le premier appel, avec le
certificat et le jeton :

```bash
curl --cacert rudder.pem -H @entete-cours-lecture https://rudder.lab/rudder/api/24/info
```

La réponse est du JSON, avec `"result":"success"`.

**À vous :** que se passe-t-il si vous remplacez `rudder.lab` par
`10.10.150.11` dans l'adresse ? Prédisez, puis essayez.

**Réponse :** `curl` refuse l'appel et sort avec le code 60. Le certificat porte
le nom `rudder.lab`, pas l'adresse. N'ajoutez jamais `-k` pour passer outre :
vous enverriez le jeton à un serveur que vous n'avez pas vérifié.

## 🔍 Exercice 3 : lire les nodes acceptés

Enregistrez la liste des nodes dans un fichier, pour la filtrer sans la
redemander :

```bash
curl --cacert rudder.pem -H @entete-cours-lecture -o nodes.json https://rudder.lab/rudder/api/24/nodes
```

Affichez les noms des machines :

```bash
jq -r '.data.nodes[].hostname' nodes.json
```

La sortie donne `rudder.lab`, `web-01.lab` et `web-02.lab`, dans un ordre qui
peut changer.

**À vous :** écrivez le filtre `jq` qui donne seulement l'identifiant de
`web-01.lab`. Quel est l'identifiant du serveur ?

**Réponse :**

```bash
jq -r '.data.nodes[] | select(.hostname == "web-01.lab") | .id' nodes.json
```

Le serveur a l'identifiant `root`. Gardez celui de `web-01.lab` : il sert aux
exercices suivants.

## 🚫 Exercice 4 : distinguer 401 et 403

Créez un fichier d'en-tête avec un jeton faux. Il n'a rien de secret, il peut
passer par le terminal :

```bash
printf 'X-API-Token: faux\n' > entete-faux
curl --cacert rudder.pem -H @entete-faux https://rudder.lab/rudder/api/24/info
```

La réponse est une page HTML `Error 401 Unauthorized`. Elle ne dit pas pourquoi :
un jeton faux, expiré ou supprimé reçoit la même.

Essayez maintenant d'écrire avec le compte en lecture seule. Écrivez le corps
dans `propriete.json` :

```json
{"properties": [{"name": "equipe", "value": "ops"}]}
```

Envoyez-le sur `web-01.lab`, en remplaçant `ID_WEB_01` par son identifiant :

```bash
curl --cacert rudder.pem -H @entete-cours-lecture -H 'Content-Type: application/json' -X POST --data @propriete.json https://rudder.lab/rudder/api/24/nodes/ID_WEB_01
```

**À vous :** quelle différence avec la réponse précédente ?

**Réponse :** cette fois la réponse est du JSON, avec `"result" : "error"` et
le message `Authorization error: User 'cours-lecture' is not allowed to access
POST api/24/nodes/{id}`. Le `401` dit que le jeton n'est pas bon, le `403` que
le droit manque.

## ✏️ Exercice 5 : poser une propriété, puis la retirer

Dans l'interface, créez un second compte, `cours-ecriture`, en `Full access`,
avec une date de fin à une semaine. Rangez son jeton dans
`entete-cours-ecriture` comme à l'exercice 1.

**À vous :** renvoyez `propriete.json` sur `web-01.lab` avec ce compte. Écrivez
la commande.

**Réponse :** seul le fichier d'en-tête change :

```bash
curl --cacert rudder.pem -H @entete-cours-ecriture -H 'Content-Type: application/json' -X POST --data @propriete.json https://rudder.lab/rudder/api/24/nodes/ID_WEB_01
```

La réponse indique `"result":"success"` et liste les propriétés du node :
`equipe` vaut `ops`. Un `POST` pose la propriété nommée et garde les autres.

Pour la retirer, envoyez la même propriété avec une valeur vide. Changez le
fichier `propriete.json` :

```json
{"properties": [{"name": "equipe", "value": ""}]}
```

Relancez la même commande. La réponse liste `"properties":[]` : `web-01.lab` ne
porte plus aucune propriété.

## 📋 Exercice 6 : trouver des identifiants, créer une règle, la supprimer

Une règle désigne sa directive et son groupe par leur identifiant, jamais par
leur nom. Le lab a préparé pour le cours la directive `Message du cours` et le
groupe `Postes du cours`. Ce groupe est vide : la règle que vous allez créer
n'atteint aucune machine.

Enregistrez la liste des directives, puis gardez l'identifiant de celle qui
porte le bon nom :

```bash
curl --cacert rudder.pem -H @entete-cours-lecture -o directives.json https://rudder.lab/rudder/api/24/directives
jq -r '.data.directives[] | select(.displayName == "Message du cours") | .id' directives.json
```

La sortie est un identifiant de la forme `6b09674c-4b57-…`. Relevez-le.

**À vous :** faites de même pour le groupe `Postes du cours`. Écrivez les deux
commandes.

**Réponse :** l'adresse devient `/groups`, et la liste se trouve sous
`.data.groups` :

```bash
curl --cacert rudder.pem -H @entete-cours-lecture -o groupes.json https://rudder.lab/rudder/api/24/groups
jq -r '.data.groups[] | select(.displayName == "Postes du cours") | .id' groupes.json
```

Relevez cet identifiant aussi. Écrivez le corps de la règle dans `regle.json`,
en remplaçant `ID_DIRECTIVE` et `ID_GROUPE` par les deux identifiants :

```json
{"displayName": "Regle du cours", "directives": ["ID_DIRECTIVE"], "targets": ["group:ID_GROUPE"]}
```

Une règle se crée par un `PUT` sur `/rules`. Envoyez-le avec le compte en
écriture :

```bash
curl --cacert rudder.pem -H @entete-cours-ecriture -H 'Content-Type: application/json' -X PUT --data @regle.json https://rudder.lab/rudder/api/24/rules
```

La réponse contient l'identifiant de la règle, `"enabled":true`, et un état
`Not applied` avec le détail `Empty groups`. Le serveur a réécrit `targets` en
`include` et `exclude`. La règle est active, mais son groupe ne contient aucune
machine. Relevez son identifiant.

Lisez sa conformité, en remplaçant `ID_REGLE` par cet identifiant :

```bash
curl --cacert rudder.pem -H @entete-cours-lecture https://rudder.lab/rudder/api/24/rules/ID_REGLE/compliance
```

La conformité vaut `0.0` et `complianceDetails` est vide : aucune machine
n'est concernée.

Supprimez la règle avec le compte en écriture :

```bash
curl --cacert rudder.pem -H @entete-cours-ecriture -X DELETE https://rudder.lab/rudder/api/24/rules/ID_REGLE
```

**À vous :** relancez exactement la même suppression. Que répond l'API pour une
règle qui n'existe plus ?

**Réponse :** `"result":"success"`, encore. Un `DELETE` réussi ne prouve pas que
la règle existait. Pour savoir si elle existe, lisez-la par un `GET` sur
`/rules/ID_REGLE` : la réponse est une erreur `Rule with id '…' was not found`.

## 🧹 Nettoyage

Dans l'interface, supprimez les comptes `cours-lecture` et `cours-ecriture`.
Sur `web-01.lab`, retirez les fichiers du cours :

```bash
rm entete-cours-lecture entete-cours-ecriture entete-faux propriete.json regle.json nodes.json directives.json groupes.json
```

Gardez `rudder.pem` : il sert au challenge. Depuis votre poste, vérifiez que le
challenge n'est pas commencé :

```bash
dsoxlab check rudder-interroger-l-api
```

Le score est de 0.

## 🎯 Le challenge

Un serveur d'API doit recevoir sa configuration, et tout se fait par l'API.
L'énoncé détaille ce qui est attendu :

```bash
dsoxlab challenge rudder-interroger-l-api
```
