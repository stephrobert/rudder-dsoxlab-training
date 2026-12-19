# Déposer une technique sur le serveur Rudder par l'API

Une technique écrite avec `rudderc` ne sert à rien tant qu'elle reste sur la
machine qui l'a construite. Dans ce cours, vous figez ses identifiants, vous la
déposez sur le serveur par l'API, vous l'employez dans une directive, puis vous
livrez des versions successives. Vous verrez aussi ce que le serveur accepte
sans rien dire.

Page associée : [Déposer une technique sur le serveur Rudder par l'API](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/techniques-deposer/).

## 🔧 Avant de commencer

Si vous suivez ce cours dans l'espace de formation (TUI), le lab est déjà
lancé. Sinon, lancez-le :

```bash
dsoxlab run rudder-deposer-une-technique
```

Vous êtes connecté à `poste-rudder.lab`, la machine jetable. Elle a `rudderc`,
la bibliothèque de méthodes sous `/opt/rudder-lib/tree`, Git, `jq`, et un accès
SSH vers `web-01.lab` et `web-02.lab`. Votre compte a les droits `sudo`.

Le compte API `depot-lab` peut écrire sur le serveur. Son jeton est rangé dans
`~/.rudder-jeton`, sur une ligne `X-API-Token: …`, et le certificat du serveur
dans `~/rudder.pem`, à la racine de votre compte. La leçon range ce certificat
dans le dossier de la technique : seul le chemin change. Posez l'adresse de
l'API dans une variable :

```bash
A=https://rudder.lab/rudder/api/24
```

Chaque appel suit la même forme. `--cacert` vérifie le certificat du serveur,
`-H @fichier` lit l'en-tête du jeton dans le fichier. Après `@`, écrivez
`$HOME` : le shell ne remplace pas `~` à cet endroit.

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton $A/techniques
```

Si vous ouvrez un nouveau terminal, reposez la variable `A`.

Le cours se joue dans `~/journal_taille`, un dépôt Git qui contient une
technique juste. Elle écrit `/etc/systemd/journald.conf.d/taille.conf` depuis
le paramètre `taille_max`, puis redémarre journald si le fichier a changé.

```bash
cd ~/journal_taille
```

## 🔒 Exercice 1 : figer les identifiants

Le serveur range chaque paramètre et chaque item d'une technique sous un
identifiant. Une directive retient la valeur d'un paramètre sous cet
identifiant. Ouvrez `technique.yml` : il n'en porte aucun.

Construisez la technique avec `--export`. En plus de l'archive, `rudderc`
écrit les identifiants qu'il a choisis dans `technique.ids.yml` :

```bash
rudderc build --export -l /opt/rudder-lib/tree
grep id: technique.ids.yml
```

```text
id: journal_taille
  id: ba74b316-e5b2-41c3-ba2d-38545ef09e33
  id: 77b3e07f-1f2e-42fc-90c8-a773d9b57e27
- id: 4ab1dbdf-805d-4108-8663-a6256bf540fc
```

La dernière ligne est l'identifiant du paramètre `taille_max`. Les vôtres
seront différents.

**À vous :** relancez les deux mêmes commandes. Prédisez si les identifiants
changent.

**Réponse :** ils changent tous, sauf celui de la technique.

```text
id: journal_taille
  id: af46748c-a50b-4fa6-8f11-30cdede20f6f
  id: 5030d8d1-5880-4774-ae6e-b475390c5911
- id: 7a4ec92a-7f7f-4389-a4c2-c9aef4e3d320
```

Sans identifiant écrit dans `technique.yml`, chaque build en tire de nouveaux.
Le jour où vous redéposez une version déjà employée, la directive perd la
valeur de son paramètre : elle la gardait sous l'ancien identifiant. Le
serveur ne génère plus les règles de **tous** les nodes qui utilisent cette
directive.

Pour figer les identifiants, remplacez `technique.yml` par le fichier que
`rudderc` vient d'écrire :

```bash
cp technique.ids.yml technique.yml
```

**À vous :** refaites un build avec `--export`, puis relisez les identifiants.

**Réponse :** ce sont ceux du build précédent, et ils ne bougent plus.

```text
id: journal_taille
  id: af46748c-a50b-4fa6-8f11-30cdede20f6f
  id: 5030d8d1-5880-4774-ae6e-b475390c5911
- id: 7a4ec92a-7f7f-4389-a4c2-c9aef4e3d320
```

`technique.yml` a changé de forme. Les clés sont dans un autre ordre, les
paramètres sont passés en fin de fichier, les valeurs ont des guillemets
simples, et les lignes de `lines` sont indentées de six espaces. C'est ce
fichier que vous modifierez désormais.

```bash
head -12 technique.yml
```

```text
id: journal_taille
name: Taille du journal
version: '1.0'
items:
- name: Le journal ne dépasse pas sa taille
  params:
    enforce: 'true'
    lines: |-
      [Journal]
      SystemMaxUse=${taille_max}
    path: /etc/systemd/journald.conf.d/taille.conf
  method: file_content
```

`technique.ids.yml` est réécrit à chaque build : ne le commitez pas. Ajoutez-le
à `.gitignore`, puis commitez `technique.yml` :

```bash
echo technique.ids.yml >> .gitignore
git add .gitignore technique.yml
git commit -m "Identifiants figés"
```

L'aide de `rudderc build` annonce aussi `--store-ids`, « Add ids to the source
technique ». Avec `rudderc` 9.2.2, cette option écrit `technique.ids.yml` et
ne touche pas à `technique.yml`. Le `cp` reste nécessaire.

## 📦 Exercice 2 : ce que contient l'archive

`rudderc build --export` a écrit l'archive dans `target/`. Refaites-la depuis
zéro :

```bash
rm -rf target
rudderc build --export -l /opt/rudder-lib/tree
ls target
```

```text
     Writing target/journal_taille-1.0.zip
journal_taille-1.0.zip
metadata.xml
technique.cf
technique.ps1
```

**À vous :** listez le contenu de l'archive. `unzip` n'est pas installé, mais
Python sait lire un zip : `python3 -m zipfile -l <archive>`.

**Réponse :** une seule entrée.

```text
File Name                                             Modified             Size
archive/techniques/ncf_techniques/journal_taille/1.0/technique ...          802
```

Notez son nom : `technique`, sans extension. C'est le contenu de
`technique.yml`.

## 🕳️ Exercice 3 : un dépôt qui dit « success »

**À vous :** demandez au serveur ce qu'il connaît de `journal_taille`. C'est
l'appel vu dans « Avant de commencer », sur `$A/techniques/journal_taille`.

**Réponse :** il ne la connaît pas encore.

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton $A/techniques/journal_taille
```

```text
{"action":"getTechniqueAllVersion","result":"success","data":{"techniques":[]}}
```

Il reçoit une archive sur `/archives/import`, envoyée en formulaire :

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -X POST $A/archives/import --form archive=@target/journal_taille-1.0.zip
```

```text
{"action":"import","result":"success","data":{"success":true}}
```

**À vous :** prédisez ce que le serveur connaît maintenant de
`journal_taille`, puis demandez-le-lui. `jq .data.techniques` ne garde que la
liste des versions.

**Réponse :** rien.

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton $A/techniques/journal_taille | jq .data.techniques
```

```text
[]
```

Le serveur a reçu l'archive, a répondu `success`, et n'a rien rangé. Le seul
écart constaté avec une archive qu'il accepte est le nom de l'entrée :
`technique` au lieu de `technique.yml`. Une réponse `success` de l'import ne
prouve pas que la technique est là : seule la liste des versions le dit.

## 🔁 Exercice 4 : refaire l'archive

Ouvrez l'archive dans `target/z`, renommez le fichier, puis refaites un zip
depuis le dossier `archive` :

```bash
python3 -m zipfile -e target/journal_taille-1.0.zip target/z
mv target/z/archive/techniques/ncf_techniques/journal_taille/1.0/technique target/z/archive/techniques/ncf_techniques/journal_taille/1.0/technique.yml
cd target/z
python3 -m zipfile -c ../depot.zip archive
cd ../..
```

**À vous :** envoyez `target/depot.zip` comme à l'exercice 3, puis demandez
la liste des versions. `jq '[.data.techniques[].version]'` n'en garde que les
numéros.

**Réponse :**

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -X POST $A/archives/import --form archive=@target/depot.zip
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton $A/techniques/journal_taille | jq '[.data.techniques[].version]'
```

```text
{"action":"import","result":"success","data":{"success":true}}
[
  "1.0"
]
```

Vous referez ces étapes à chaque version : `rm -rf target`, le build avec
`--export`, l'ouverture, le renommage, le zip et l'envoi. Seul le numéro de
version change, dans le nom de l'archive et dans le chemin.

## 🎯 Exercice 5 : une directive, un groupe, une règle

Une directive donne une valeur à chaque paramètre de la technique. L'API
nomme ces paramètres par leur identifiant. Lisez-les :

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton $A/techniques/journal_taille/1.0 | jq '.data.techniques[0].parameters'
```

```text
[
  {
    "id": "7a4ec92a-7f7f-4389-a4c2-c9aef4e3d320",
    "name": "taille_max",
    ...
```

C'est l'identifiant figé à l'exercice 1. Écrivez `directive.json` avec `vi`.
Le nom de la variable est l'identifiant du paramètre, **en majuscules**, et le
vôtre :

```json
{"techniqueName": "journal_taille", "techniqueVersion": "1.0",
 "displayName": "Journal des web",
 "parameters": {"section": {"name": "sections", "sections": [
   {"section": {"name": "Technique parameters", "vars": [
     {"var": {"name": "7A4EC92A-7F7F-4389-A4C2-C9AEF4E3D320", "value": "40M"}}]}}]}}}
```

Puis `groupe.json`, un groupe qui ne contient que web-01 :

```json
{"displayName": "Web-01 seul", "category": "GroupRoot", "dynamic": true,
 "query": {"select": "node", "composition": "and", "where": [
   {"objectType": "node", "attribute": "nodeHostname", "comparator": "eq", "value": "web-01.lab"}]}}
```

Créez les deux. Un envoi de JSON ajoute l'en-tête
`-H Content-Type:application/json`. Chaque appel rend l'identifiant de
l'objet créé : notez-les, les vôtres seront différents.

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -H Content-Type:application/json -X PUT $A/directives --data @directive.json | jq -c '.result, .data.directives[0].id'
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -H Content-Type:application/json -X PUT $A/groups --data @groupe.json | jq -c '.result, .data.groups[0].id'
```

```text
"success"
"c64bc344-5823-4ad7-842a-c40dcdae58d9"
"success"
"ccce6099-df3c-404a-ac9f-2fe4f3fcbe11"
```

**À vous :** écrivez `regle.json`, qui relie la directive au groupe, en
complétant les deux blancs avec vos identifiants. Un groupe se désigne par
`group:` suivi de son identifiant.

```json
{"displayName": "Journal des web", "directives": ["___"],
 "targets": [{"include": {"or": ["group:___"]}, "exclude": {"or": []}}], "enabled": true}
```

Créez la règle, en gardant son identifiant :

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -H Content-Type:application/json -X PUT $A/rules --data @regle.json | jq -c '.result, .data.rules[0].id'
```

Faites ensuite chercher ses règles à web-01, puis lancez un run :

```bash
ssh web-01.lab sudo rudder agent update
ssh web-01.lab sudo rudder agent run | grep journal_taille
```

```text
E| repaired      journal_taille            Le journal ne dépasse p| ... taille.conf  was repaired
E| repaired      journal_taille            journald relit sa config| ... Restart service systemd-journald  was repaired
```

Si la technique n'apparaît pas, attendez quelques secondes et refaites les
deux commandes : le serveur doit d'abord calculer le groupe et générer les
règles. Si l'agent est passé de lui-même entre-temps, la première ligne dit
déjà `compliant ... was correct`.

**À vous :** lisez sur web-01 le fichier que la technique a écrit.

**Réponse :**

```bash
ssh web-01.lab sudo cat /etc/systemd/journald.conf.d/taille.conf
```

```text
[Journal]
SystemMaxUse=40M
```

## 🪤 Exercice 6 : une propriété qui manque à un seul node

Étendez la règle à tous les nodes sauf le serveur. Écrivez `tous.json` :

```json
{"targets": [{"include": {"or": ["special:all_exceptPolicyServers"]}, "exclude": {"or": []}}]}
```

Envoyez-le sur la règle. Remplacez `<regle>` par son identifiant :

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -H Content-Type:application/json -X POST $A/rules/<regle> --data @tous.json | jq .result
```

Faites un update et un run sur web-02, puis lisez son `taille.conf` :
`SystemMaxUse=40M`.

On veut maintenant une taille par machine. Une directive peut lire une
propriété du node avec `${node.properties[nom]}`. Relevez les identifiants
des nodes :

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton "$A/nodes?include=minimal" | jq -c '.data.nodes[] | {hostname, id}'
```

```text
{"hostname":"rudder.lab","id":"root"}
{"hostname":"web-02.lab","id":"f3ef30c6-8f47-4df6-b9c3-2cb081944213"}
{"hostname":"web-01.lab","id":"e6bc1d4a-bf63-4b93-bdbd-5a9eec4f7e5a"}
```

Écrivez `web01.json`, la propriété `taille_journal` à `50M` :

```json
{"properties": [{"name": "taille_journal", "value": "50M"}]}
```

Posez-la sur **web-01 seulement** (`<web-01>` est son identifiant) :

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -H Content-Type:application/json -X POST $A/nodes/<web-01> --data @web01.json | jq .result
```

Puis écrivez `valeur.json`, qui ne change que la valeur du paramètre :

```json
{"parameters": {"section": {"name": "sections", "sections": [
  {"section": {"name": "Technique parameters", "vars": [
    {"var": {"name": "7A4EC92A-7F7F-4389-A4C2-C9AEF4E3D320", "value": "${node.properties[taille_journal]}"}}]}}]}}}
```

Envoyez-le sur la directive (`<directive>` est son identifiant) :

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -H Content-Type:application/json -X POST $A/directives/<directive> --data @valeur.json | jq .result
```

**À vous :** web-01 a sa propriété. Prédisez la valeur qu'il écrira après
un update et un run, puis vérifiez-le.

**Réponse :** toujours 40M.

```text
ok: Rudder agent policies were updated.
E| compliant     journal_taille            Le journal ne dépasse p| ... taille.conf  was correct
```

```text
[Journal]
SystemMaxUse=40M
```

L'agent dit `ok`, le run est conforme, et rien n'a changé. Sur le serveur,
la génération des règles a échoué, parce que web-02 n'a pas la propriété :

```text
ERROR policy.generation - ... Error with parameters expansion for node 'web-02.lab' ...
When processing directive 'Journal des web'; ... Missing property '${node.properties[taille_journal]}' on node 'web-02.lab' ...
```

Une propriété absente sur **un** node de la règle bloque la génération pour
tous. web-01 garde ses anciennes règles, et rien ne le signale de son côté.

**À vous :** débloquez la situation sans toucher à la règle.

**Réponse :** posez la propriété sur web-02, par exemple à `60M`, dans un
fichier `web02.json` envoyé avec l'identifiant de web-02. Après un update et un
run sur chaque machine, web-01 écrit `SystemMaxUse=50M` et web-02
`SystemMaxUse=60M`.

## ♻️ Exercice 7 : redéposer le même numéro de version

Dans `technique.yml`, ajoutez une ligne sous `SystemMaxUse=${taille_max}`,
alignée sur elle (six espaces) :

```text
      MaxRetentionSec=1month
```

Sans changer le numéro de version, refaites l'archive et déposez-la : les
étapes de l'exercice 4. La liste des versions dit toujours `["1.0"]`.

**À vous :** prédisez le contenu de `taille.conf` sur web-01 après un update
et un run, puis lisez-le.

**Réponse :** la nouvelle ligne est arrivée.

```text
[Journal]
SystemMaxUse=50M
MaxRetentionSec=1month
```

Le serveur a remplacé la 1.0 sans rien dire, et la directive, qui n'a pas
bougé, sert le nouveau contenu à tous les nodes de la règle. Deux contenus
différents portent le même numéro. La valeur du paramètre, elle, a tenu :
les identifiants étaient figés. Pour revenir en arrière :

```bash
git restore technique.yml
```

Puis archive, dépôt, update et run sur web-01 : la ligne `MaxRetentionSec`
disparaît.

## 🧪 Exercice 8 : une 1.1 qui ajoute un paramètre

La 1.1 limite aussi la taille de chaque fichier du journal, avec un nouveau
paramètre. Dans `technique.yml`, passez `version: '1.0'` à `version: '1.1'`.
Ajoutez cet item à la fin de la liste `items`, juste avant la ligne `params:` :

```yaml
- name: Taille de chaque fichier du journal
  method: file_content
  params:
    path: /etc/systemd/journald.conf.d/fichier.conf
    lines: |-
      [Journal]
      SystemMaxFileSize=${taille_fichier}
    enforce: 'true'
```

Puis ce paramètre, à la toute fin du fichier :

```yaml
- name: taille_fichier
  description: Taille maximale de chaque fichier du journal, par exemple 8M
```

**À vous :** le nouvel item et le nouveau paramètre n'ont pas d'identifiant.
Faites ce qu'il faut pour les figer avant de déposer la 1.1.

**Réponse :** un build avec `--export`, puis le même `cp` qu'à l'exercice 1.

```bash
rm -rf target
rudderc build --export -l /opt/rudder-lib/tree
cp technique.ids.yml technique.yml
```

Refaites l'archive avec `1.1` dans le nom et dans le chemin, déposez-la. La
liste des versions dit maintenant :

```text
[
  "1.0",
  "1.1"
]
```

Lisez les paramètres de la 1.1, comme à l'exercice 5. Il y en a deux :

```text
{"id":"7a4ec92a-7f7f-4389-a4c2-c9aef4e3d320","name":"taille_max"}
{"id":"c1b0024f-f721-417a-9848-724ec85986ae","name":"taille_fichier"}
```

Avant de basculer la directive, passez web-02 en mode Audit : il dira ce
qu'il ferait, sans le faire. Écrivez `audit.json` :

```json
{"policyMode": "audit"}
```

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -H Content-Type:application/json -X POST $A/nodes/<web-02> --data @audit.json | jq .result
```

Écrivez `version.json`, qui ne change que la version :

```json
{"techniqueVersion": "1.1"}
```

**À vous :** envoyez-le sur la directive. Prédisez la réponse du serveur.

**Réponse :** un refus.

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -H Content-Type:application/json -X POST $A/directives/<directive> --data @version.json | jq .errorDetails
```

```text
"Error with directive Parameters; cause was: Unexpected: Parameter 'C1B0024F-F721-417A-9848-724EC85986AE' value is not valid, values are: [  ] : 'Taille maximale de chaque fichier du journal, par exemple 8M' field must not be empty"
```

La 1.1 a un paramètre que la directive ne connaît pas, et il ne peut pas être
vide. La directive reste en 1.0. Il faut donner la version et la valeur du
nouveau paramètre dans le même appel. Écrivez `v11.json`, avec vos deux
identifiants en majuscules :

```json
{"techniqueVersion": "1.1",
 "parameters": {"section": {"name": "sections", "sections": [
   {"section": {"name": "Technique parameters", "vars": [
     {"var": {"name": "7A4EC92A-7F7F-4389-A4C2-C9AEF4E3D320", "value": "${node.properties[taille_journal]}"}},
     {"var": {"name": "C1B0024F-F721-417A-9848-724EC85986AE", "value": "8M"}}]}}]}}}
```

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -H Content-Type:application/json -X POST $A/directives/<directive> --data @v11.json | jq -c '.result, .data.directives[0].techniqueVersion'
```

```text
"success"
"1.1"
```

Donnez les deux variables : `taille_max` garde ainsi sa valeur.

**À vous :** faites un update et un run sur chaque machine. Prédisez ce que
chacune dira du nouveau fichier, puis listez `/etc/systemd/journald.conf.d/`
avec `sudo ls`.

**Réponse :** web-01 crée le fichier.

```text
E| repaired      journal_taille            Taille de chaque fichier| ... fichier.conf  was repaired
fichier.conf
taille.conf
```

web-02 signale l'écart et ne touche à rien. Les lignes commencent par `A|`,
pour Audit :

```text
A| non-compliant journal_taille            Taille de chaque fichier| ... fichier.conf  was not correct
taille.conf
```

Le résultat vous convient. Remettez web-02 dans le mode du parc avec un
fichier `defaut.json` qui contient `{"policyMode": "default"}`, puis faites un
update et un run. Le fichier est créé (`repaired`), avec
`SystemMaxFileSize=8M`. Gardez la 1.1 dans l'historique :

```bash
git commit -am "Version 1.1 : taille de chaque fichier"
```

## ⏪ Exercice 9 : revenir en arrière

Remettez la directive en 1.0. Écrivez `v10.json`, qui ne contient que
`{"techniqueVersion": "1.0"}`, et envoyez-le comme `version.json`.

**À vous :** le serveur accepte-t-il ? Relisez ensuite les variables de la
directive.

**Réponse :** il accepte, et la directive a perdu la valeur de
`taille_fichier`.

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton $A/directives/<directive> | jq -c '.data.directives[0].parameters.section.sections[0].section.vars'
```

```text
[{"var":{"name":"7A4EC92A-7F7F-4389-A4C2-C9AEF4E3D320","value":"${node.properties[taille_journal]}"}}]
```

La 1.0 n'a pas ce paramètre, donc la directive ne le garde pas. Pour revenir
en 1.1, il faudrait redonner `8M`.

**À vous :** après un update et un run sur web-01, `fichier.conf` est-il
encore là ?

**Réponse :** oui.

```text
E| compliant     journal_taille            Le journal ne dépasse p| ... taille.conf  was correct
fichier.conf
taille.conf
```

La 1.0 ne parle pas de `fichier.conf`, donc elle ne le retire pas. Revenir à
une version précédente ne défait pas ce que la suivante a fait.

**À vous :** écrivez une 1.2 qui retire le fichier. La méthode `file_absent`
ne prend qu'un paramètre, `path`. Le paramètre `taille_fichier` ne sert plus.

**Réponse :** remplacez l'item de la 1.1, retirez le paramètre et changez le
numéro de version. `git diff` montre :

```diff
-version: '1.1'
+version: '1.2'
...
-- name: Taille de chaque fichier du journal
+- name: Plus de limite par fichier
+  method: file_absent
   params:
     path: /etc/systemd/journald.conf.d/fichier.conf
-    lines: |-
-      [Journal]
-      SystemMaxFileSize=${taille_fichier}
-    enforce: 'true'
-  method: file_content
-  id: 6d3121c0-28ce-4f5f-be6c-34a799b08032
-  reporting:
-    mode: enabled
...
-- id: c1b0024f-f721-417a-9848-724ec85986ae
-  name: taille_fichier
-  description: Taille maximale de chaque fichier du journal, par exemple 8M
-  type: multiline-string
-  constraints:
-    allow_empty: false
```

Figez l'identifiant du nouvel item, déposez la 1.2, puis passez la directive
en 1.2 avec un `v12.json`. La 1.2 n'ajoute aucun paramètre : la version seule
suffit. Après un update et un run sur les deux machines :

```text
E| repaired      journal_taille            Plus de limite par fichi| ... Remove file /etc/systemd/journald.conf.d/fichier.conf  was repaired
```

Pour défaire un changement, on livre une version qui le défait. Commitez la
1.2.

## 🧹 Nettoyage

**À vous :** retirez la règle, la directive et le groupe, dans cet ordre.
C'est la méthode `DELETE`, sur l'adresse de chaque objet avec son
identifiant. `jq .result` doit rendre `"success"` à chaque appel.

**Réponse :**

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -X DELETE $A/rules/<regle> | jq .result
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -X DELETE $A/directives/<directive> | jq .result
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -X DELETE $A/groups/<groupe> | jq .result
```

**À vous :** retirez de même chaque version de la technique, puis demandez
la liste des versions.

**Réponse :**

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -X DELETE $A/techniques/journal_taille/1.0 | jq .result
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -X DELETE $A/techniques/journal_taille/1.1 | jq .result
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -X DELETE $A/techniques/journal_taille/1.2 | jq .result
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton $A/techniques/journal_taille | jq '[.data.techniques[].version]'
```

La dernière commande rend `[]`. Videz la propriété des deux nodes. Écrivez
`sans-propriete.json` :

```json
{"properties": [{"name": "taille_journal", "value": ""}]}
```

**À vous :** envoyez-le sur web-01 et sur web-02, comme `web01.json` plus
haut.

**Réponse :**

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -H Content-Type:application/json -X POST $A/nodes/<web-01> --data @sans-propriete.json | jq .result
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -H Content-Type:application/json -X POST $A/nodes/<web-02> --data @sans-propriete.json | jq .result
```

Sur chaque machine, retirez le fichier et redémarrez journald :

```bash
ssh web-01.lab sudo rm -f /etc/systemd/journald.conf.d/taille.conf
ssh web-01.lab sudo systemctl restart systemd-journald
ssh web-02.lab sudo rm -f /etc/systemd/journald.conf.d/taille.conf
ssh web-02.lab sudo systemctl restart systemd-journald
```

`sudo ls /etc/systemd/journald.conf.d/` ne rend plus rien sur les deux
machines. Enfin, retirez vos fichiers de travail :

```bash
rm -rf target
rm directive.json groupe.json regle.json tous.json web01.json web02.json valeur.json
rm audit.json defaut.json version.json v10.json v11.json v12.json sans-propriete.json
```

Le dépôt `~/journal_taille` garde vos commits jusqu'à la 1.2. Laissez-le : la
préparation du lab le refait en 1.0 à chaque `dsoxlab run`.

Depuis votre poste, vérifiez que le challenge n'est pas commencé :

```bash
dsoxlab check rudder-deposer-une-technique
```

Le score est de 0.

## 🎯 Le challenge

Un collègue a écrit la version 1.1 d'une technique qui règle le noyau de
web-02. Elle est commitée, et elle n'a jamais quitté la machine jetable.
L'énoncé détaille ce qui est attendu :

```bash
dsoxlab challenge rudder-deposer-une-technique
```
