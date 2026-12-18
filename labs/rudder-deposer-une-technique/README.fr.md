# Déposer une technique sur le serveur Rudder par l'API

Une technique écrite avec `rudderc` ne sert à rien tant qu'elle reste sur la
machine qui l'a construite. Dans ce cours, vous la déposez sur le serveur par
l'API, vous l'employez dans une directive, puis vous livrez des versions
successives. Vous verrez aussi ce que le serveur accepte sans rien dire.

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
dans `~/rudder.pem`. Pour ne pas les retaper à chaque appel, posez une
variable et une fonction dans votre session :

```bash
A=https://rudder.lab/rudder/api/latest
api() { curl -sS --cacert ~/rudder.pem -H @"$HOME/.rudder-jeton" "$@"; }
```

`api` lance `curl` avec le certificat et le jeton, puis ajoute ce que vous
écrivez après. Si vous ouvrez un nouveau terminal, reposez-les.

Le cours se joue dans `~/journal_taille`, un dépôt Git qui contient une
technique juste. Elle écrit `/etc/systemd/journald.conf.d/taille.conf` depuis
le paramètre `taille_max`, puis redémarre journald si le fichier a changé.

```bash
cd ~/journal_taille
```

## 📦 Exercice 1 : ce que contient l'archive

`rudderc build` compile la technique. Avec `--export`, il en fait aussi une
archive prête à envoyer :

```bash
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

## 🕳️ Exercice 2 : un dépôt qui dit « success »

Le serveur reçoit une archive sur `/archives/import`, envoyée en formulaire :

```bash
api -X POST $A/archives/import --form archive=@target/journal_taille-1.0.zip
```

```text
{"action":"import","result":"success","data":{"success":true}}
```

**À vous :** prédisez ce que le serveur connaît maintenant de
`journal_taille`, puis demandez-le-lui :

```bash
api $A/techniques/journal_taille | jq ".data.techniques"
```

**Réponse :** rien.

```text
[]
```

Le serveur a reçu l'archive, a répondu `success`, et n'a rien rangé. Il
attend un fichier nommé `technique.yml`, et celui de l'archive s'appelle
`technique`. Une réponse `success` de l'import ne prouve pas que la technique
est là : seule la liste des versions le dit.

## 🔁 Exercice 3 : refaire l'archive

Ouvrez l'archive dans `target/z`, renommez le fichier, puis refaites un zip
depuis le dossier `archive` :

```bash
python3 -m zipfile -e target/journal_taille-1.0.zip target/z
mv target/z/archive/techniques/ncf_techniques/journal_taille/1.0/technique target/z/archive/techniques/ncf_techniques/journal_taille/1.0/technique.yml
cd target/z
python3 -m zipfile -c ../depot.zip archive
cd ../..
```

**À vous :** envoyez `target/depot.zip` comme à l'exercice 2, puis demandez
la liste des versions. `jq "[.data.techniques[].version]"` n'en garde que les
numéros.

**Réponse :**

```bash
api -X POST $A/archives/import --form archive=@target/depot.zip
api $A/techniques/journal_taille | jq "[.data.techniques[].version]"
```

```text
{"action":"import","result":"success","data":{"success":true}}
[
  "1.0"
]
```

Vous referez ces cinq commandes à chaque version. Seul le numéro de version
change, dans le nom de l'archive et dans le chemin.

## 🎯 Exercice 4 : une directive, un groupe, une règle

Une directive donne une valeur à chaque paramètre de la technique. L'API
nomme ces paramètres par leur identifiant, pas par leur nom. Lisez-les :

```bash
api $A/techniques/journal_taille/1.0 | jq ".data.techniques[0].parameters"
```

```text
[
  {
    "id": "86846ed2-3014-49e1-82d3-1fd40725d381",
    "name": "taille_max",
    ...
```

Écrivez `directive.json`. Le nom de la variable est l'identifiant du
paramètre, **en majuscules** :

```json
{"techniqueName": "journal_taille", "techniqueVersion": "1.0",
 "displayName": "Journal des web",
 "parameters": {"section": {"name": "sections", "sections": [
   {"section": {"name": "Technique parameters", "vars": [
     {"var": {"name": "86846ED2-3014-49E1-82D3-1FD40725D381", "value": "40M"}}]}}]}}}
```

Puis `groupe.json`, un groupe qui ne contient que web-01 :

```json
{"displayName": "Web-01 seul", "category": "GroupRoot", "dynamic": true,
 "query": {"select": "node", "composition": "and", "where": [
   {"objectType": "node", "attribute": "nodeHostname", "comparator": "eq", "value": "web-01.lab"}]}}
```

Créez les deux. Chaque appel rend l'identifiant de l'objet créé : notez-les,
les vôtres seront différents.

```bash
api -X PUT -H "Content-Type: application/json" $A/directives --data @directive.json | jq -c ".result, .data.directives[0].id"
api -X PUT -H "Content-Type: application/json" $A/groups --data @groupe.json | jq -c ".result, .data.groups[0].id"
```

```text
"success"
"238056b1-6565-4b15-8e31-451199b64466"
"success"
"e6b48796-5afc-4bf7-a384-06c8b39371df"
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
api -X PUT -H "Content-Type: application/json" $A/rules --data @regle.json | jq -c ".result, .data.rules[0].id"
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
règles.

**À vous :** vérifiez auprès de journald la limite qu'il emploie.

**Réponse :** la commande distante est entre guillemets doubles. Sans eux,
`ssh` perd les apostrophes autour de `System Journal`.

```bash
ssh web-01.lab "sudo journalctl -u systemd-journald -g 'System Journal' -n 1 --no-pager"
```

```text
... System Journal (...) is 94.2M, max 40M, 0B free.
```

La taille occupée dépend de la machine. La limite, elle, vaut bien 40M.

## 🪤 Exercice 5 : une propriété qui manque à un seul node

Étendez la règle à tous les nodes sauf le serveur. Remplacez `<regle>` par
l'identifiant de votre règle :

```bash
api -X POST -H 'Content-Type: application/json' $A/rules/<regle> --data '{"targets":[{"include":{"or":["special:all_exceptPolicyServers"]},"exclude":{"or":[]}}]}' | jq -c '.result'
```

Faites un update et un run sur web-02, puis lisez sa limite : `max 40M`.

On veut maintenant une taille par machine. Une directive peut lire une
propriété du node avec `${node.properties[nom]}`. Relevez les identifiants
des nodes :

```bash
api "$A/nodes?include=minimal" | jq -r '.data.nodes[] | "\(.hostname) \(.id)"'
```

```text
rudder.lab root
web-02.lab 713078b4-f819-4d03-86a3-38c441790ee9
web-01.lab 8b7f3f9b-b502-4a74-bf9a-5c6d574dc401
```

Posez la propriété `taille_journal` sur **web-01 seulement** :

```bash
api -X POST -H 'Content-Type: application/json' $A/nodes/<web-01> --data '{"properties":[{"name":"taille_journal","value":"50M"}]}' | jq -c '.result'
```

Puis écrivez `valeur.json`, qui ne change que la valeur du paramètre :

```json
{"parameters":{"section":{"name":"sections","sections":[{"section":{"name":"Technique parameters","vars":[{"var":{"name":"86846ED2-3014-49E1-82D3-1FD40725D381","value":"${node.properties[taille_journal]}"}}]}}]}}}
```

Envoyez-le sur la directive (`<directive>` est son identifiant) :

```bash
api -X POST -H 'Content-Type: application/json' $A/directives/<directive> --data @valeur.json | jq -c '.result'
```

**À vous :** web-01 a sa propriété. Prédisez la limite qu'il emploiera après
un update et un run, puis vérifiez-le.

**Réponse :** toujours 40M.

```text
ok: Rudder agent policies were updated.
E| compliant     journal_taille            Le journal ne dépasse p| ... taille.conf  was correct
```

```bash
ssh web-01.lab sudo cat /etc/systemd/journald.conf.d/taille.conf
```

```text
[Journal]
SystemMaxUse=40M
```

L'agent dit `ok`, le run est conforme, et rien n'a changé. Sur le serveur,
la génération des règles a échoué, parce que web-02 n'a pas la propriété :

```text
ERROR policy.generation - ... Error with parameters expansion for node 'web-02.lab' ...
When processing directive 'Journal des web'; ... Missing property '${node.properties ...
```

Une propriété absente sur **un** node de la règle bloque la génération pour
tous. web-01 garde ses anciennes règles, et rien ne le signale de son côté.

**À vous :** débloquez la situation sans toucher à la règle.

**Réponse :** posez la propriété sur web-02, par exemple à `60M`, avec la même
commande et l'identifiant de web-02. Après un update et un run sur chaque
machine :

```text
... System Journal (...) is 94.2M, max 50M, 0B free.
... System Journal (...) is 64M, max 60M, 0B free.
```

web-01 lit 50M, web-02 lit 60M.

## ♻️ Exercice 6 : redéposer le même numéro de version

Dans `technique.yml`, ajoutez une ligne sous `SystemMaxUse=${taille_max}`,
alignée sur elle :

```text
        MaxRetentionSec=1month
```

Sans changer le numéro de version, refaites l'archive et déposez-la : les
cinq commandes de l'exercice 3, après un `rm -rf target` et un nouveau
`rudderc build --export`. La liste des versions dit toujours `["1.0"]`.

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
différents portent le même numéro. Pour revenir en arrière :

```bash
git restore technique.yml
```

Puis rebuild, archive, dépôt, update et run sur web-01 : la ligne
`MaxRetentionSec` disparaît.

## 🧪 Exercice 7 : livrer une 1.1 sous surveillance

Ajoutez un item à la fin de `technique.yml` :

```yaml
  - name: Taille de chaque fichier du journal
    method: file_content
    params:
      path: /etc/systemd/journald.conf.d/fichier.conf
      lines: |-
        [Journal]
        SystemMaxFileSize=8M
      enforce: "true"
```

Passez `version: "1.0"` à `version: "1.1"`. Construisez, refaites l'archive
avec `1.1` dans le nom et le chemin, déposez-la. La liste des versions dit
maintenant :

```text
[
  "1.0",
  "1.1"
]
```

Avant de basculer la directive, passez web-02 en mode Audit : il dira ce qu'il
ferait, sans le faire.

```bash
api -X POST -H 'Content-Type: application/json' $A/nodes/<web-02> --data '{"policyMode":"audit"}' | jq -c '.result'
api -X POST -H 'Content-Type: application/json' $A/directives/<directive> --data '{"techniqueVersion":"1.1"}' | jq -c '.result, .data.directives[0].techniqueVersion'
```

```text
"success"
"success"
"1.1"
```

**À vous :** faites un update et un run sur chaque machine. Prédisez ce que
chacune dira du nouveau fichier, puis listez
`/etc/systemd/journald.conf.d/` avec `sudo ls`.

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

Le résultat vous convient : remettez web-02 dans le mode du parc,
`{"policyMode":"default"}`, puis faites un update et un run. Le fichier est
créé (`repaired`). Gardez la 1.1 dans l'historique :

```bash
git commit -qam "Version 1.1 : taille de chaque fichier"
```

## ⏪ Exercice 8 : revenir en arrière

Remettez la directive en 1.0, avec le même appel que pour la 1.1.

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
ne prend qu'un paramètre, `path`.

**Réponse :** remplacez l'item de la 1.1, et changez le numéro de version.
`git diff` montre :

```diff
-version: "1.1"
+version: "1.2"
...
-  - name: Taille de chaque fichier du journal
-    method: file_content
+  - name: Plus de limite par fichier
+    method: file_absent
     params:
       path: /etc/systemd/journald.conf.d/fichier.conf
-      lines: |-
-        [Journal]
-        SystemMaxFileSize=8M
-      enforce: "true"
```

Construisez, déposez la 1.2, passez la directive en 1.2, puis update et run
sur les deux machines :

```text
E| repaired      journal_taille            Plus de limite par fichi| ... Remove file /etc/systemd/journald.conf.d/fichier.conf  was repaired
taille.conf
```

Pour défaire un changement, on livre une version qui le défait.

## 🧹 Nettoyage

Retirez la règle, la directive et le groupe, dans cet ordre :

```bash
api -X DELETE $A/rules/<regle> | jq -c '.result'
api -X DELETE $A/directives/<directive> | jq -c '.result'
api -X DELETE $A/groups/<groupe> | jq -c '.result'
```

Puis chaque version de la technique :

```bash
api -X DELETE $A/techniques/journal_taille/1.0 | jq -c '.result'
api -X DELETE $A/techniques/journal_taille/1.1 | jq -c '.result'
api -X DELETE $A/techniques/journal_taille/1.2 | jq -c '.result'
api $A/techniques/journal_taille | jq "[.data.techniques[].version]"
```

La dernière commande rend `[]`. Videz la propriété des deux nodes, en
envoyant une valeur vide :

```bash
api -X POST -H 'Content-Type: application/json' $A/nodes/<web-01> --data '{"properties":[{"name":"taille_journal","value":""}]}' | jq -c '.result'
api -X POST -H 'Content-Type: application/json' $A/nodes/<web-02> --data '{"properties":[{"name":"taille_journal","value":""}]}' | jq -c '.result'
```

Sur chaque machine, retirez le fichier et redémarrez journald :

```bash
ssh web-01.lab sudo rm -f /etc/systemd/journald.conf.d/taille.conf
ssh web-01.lab sudo systemctl restart systemd-journald
ssh web-02.lab sudo rm -f /etc/systemd/journald.conf.d/taille.conf
ssh web-02.lab sudo systemctl restart systemd-journald
```

journald revient à sa limite par défaut, calculée d'après la taille du
disque :

```text
... System Journal (...) is 94.2M, max 987.6M, 893.3M free.
```

Enfin, retirez vos fichiers de travail :

```bash
rm -rf target directive.json groupe.json regle.json valeur.json
```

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
