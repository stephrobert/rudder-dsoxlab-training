# Upload a technique to the Rudder server through the API

A technique built with `rudderc` is useless while it stays on the machine that
built it. In this course, you freeze its identifiers, upload it to the server
through the API, use it in a directive, then ship successive versions. You will
also see what the server accepts without a word.

Related page: [Déposer une technique sur le serveur Rudder par l'API](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/techniques-deposer/) (in French).

## 🔧 Before you start

If you follow this course in the training space (TUI), the lab is already
running. Otherwise, start it:

```bash
dsoxlab run rudder-deposer-une-technique
```

You are logged in to `poste-rudder.lab`, the disposable machine. It has
`rudderc`, the method library under `/opt/rudder-lib/tree`, Git, `jq`, and SSH
access to `web-01.lab` and `web-02.lab`. Your account has `sudo` rights.

The `depot-lab` API account can write to the server. Its token is stored in
`~/.rudder-jeton`, on an `X-API-Token: …` line, and the server certificate in
`~/rudder.pem`, at the root of your account. The lesson keeps this certificate
in the technique folder: only the path differs. Put the API address in a
variable:

```bash
A=https://rudder.lab/rudder/api/24
```

Every call has the same shape. `--cacert` checks the server certificate,
`-H @file` reads the token header from the file. After `@`, write `$HOME`: the
shell does not expand `~` at that position.

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton $A/techniques
```

If you open a new terminal, set the `A` variable again.

The course takes place in `~/journal_taille`, a Git repository that holds a
correct technique. It writes `/etc/systemd/journald.conf.d/taille.conf` from
the `taille_max` parameter, then restarts journald if the file changed.

```bash
cd ~/journal_taille
```

## 🔒 Exercise 1: freeze the identifiers

The server stores every parameter and every item of a technique under an
identifier. A directive keeps the value of a parameter under that identifier.
Open `technique.yml`: it carries none.

Build the technique with `--export`. Besides the archive, `rudderc` writes the
identifiers it picked into `technique.ids.yml`:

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

The last line is the identifier of the `taille_max` parameter. Yours will be
different.

**Your turn:** run the same two commands again. Predict whether the
identifiers change.

**Answer:** they all change, except the technique's.

```text
id: journal_taille
  id: af46748c-a50b-4fa6-8f11-30cdede20f6f
  id: 5030d8d1-5880-4774-ae6e-b475390c5911
- id: 7a4ec92a-7f7f-4389-a4c2-c9aef4e3d320
```

Without identifiers written in `technique.yml`, each build draws new ones. The
day you upload a version that is already in use again, the directive loses the
value of its parameter: it kept it under the old identifier. The server then
stops generating the policies of **every** node that uses this directive.

To freeze the identifiers, replace `technique.yml` with the file `rudderc` has
just written:

```bash
cp technique.ids.yml technique.yml
```

**Your turn:** build again with `--export`, then read the identifiers again.

**Answer:** they are those of the previous build, and they no longer move.

```text
id: journal_taille
  id: af46748c-a50b-4fa6-8f11-30cdede20f6f
  id: 5030d8d1-5880-4774-ae6e-b475390c5911
- id: 7a4ec92a-7f7f-4389-a4c2-c9aef4e3d320
```

`technique.yml` has changed shape. The keys are in another order, the
parameters moved to the end of the file, values have single quotes, and the
`lines` are indented by six spaces. This is the file you will edit from now
on.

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

`technique.ids.yml` is rewritten on every build: do not commit it. Add it to
`.gitignore`, then commit `technique.yml`:

```bash
echo technique.ids.yml >> .gitignore
git add .gitignore technique.yml
git commit -m "Identifiants figés"
```

The help of `rudderc build` also lists `--store-ids`, "Add ids to the source
technique". With `rudderc` 9.2.2, this option writes `technique.ids.yml` and
leaves `technique.yml` untouched. You still need the `cp`.

## 📦 Exercise 2: what the archive holds

`rudderc build --export` wrote the archive in `target/`. Rebuild it from
scratch:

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

**Your turn:** list the content of the archive. `unzip` is not installed, but
Python can read a zip: `python3 -m zipfile -l <archive>`.

**Answer:** a single entry.

```text
File Name                                             Modified             Size
archive/techniques/ncf_techniques/journal_taille/1.0/technique ...          802
```

Note its name: `technique`, with no extension. It holds the content of
`technique.yml`.

## 🕳️ Exercise 3: an upload that says "success"

**Your turn:** ask the server what it knows about `journal_taille`. It is the
call from "Before you start", on `$A/techniques/journal_taille`.

**Answer:** it does not know it yet.

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton $A/techniques/journal_taille
```

```text
{"action":"getTechniqueAllVersion","result":"success","data":{"techniques":[]}}
```

It receives an archive on `/archives/import`, sent as a form:

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -X POST $A/archives/import --form archive=@target/journal_taille-1.0.zip
```

```text
{"action":"import","result":"success","data":{"success":true}}
```

**Your turn:** predict what the server now knows about `journal_taille`, then
ask it. `jq .data.techniques` keeps only the list of versions.

**Answer:** nothing.

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton $A/techniques/journal_taille | jq .data.techniques
```

```text
[]
```

The server received the archive, answered `success`, and stored nothing. The
only difference found with an archive it accepts is the name of the entry:
`technique` instead of `technique.yml`. A `success` from the import does not
prove the technique is there: only the list of versions tells you.

## 🔁 Exercise 4: rebuild the archive

Extract the archive into `target/z`, rename the file, then zip again from the
`archive` folder:

```bash
python3 -m zipfile -e target/journal_taille-1.0.zip target/z
mv target/z/archive/techniques/ncf_techniques/journal_taille/1.0/technique target/z/archive/techniques/ncf_techniques/journal_taille/1.0/technique.yml
cd target/z
python3 -m zipfile -c ../depot.zip archive
cd ../..
```

**Your turn:** send `target/depot.zip` as in exercise 3, then ask for the list
of versions. `jq '[.data.techniques[].version]'` keeps only the numbers.

**Answer:**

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

You will repeat these steps for each version: `rm -rf target`, the build with
`--export`, the extraction, the rename, the zip and the upload. Only the
version number changes, in the archive name and in the path.

## 🎯 Exercise 5: a directive, a group, a rule

A directive gives a value to each parameter of the technique. The API names
these parameters by their identifier. Read them:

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

This is the identifier frozen in exercise 1. Write `directive.json` with `vi`.
The variable name is the parameter identifier, **in upper case**, and yours:

```json
{"techniqueName": "journal_taille", "techniqueVersion": "1.0",
 "displayName": "Journal des web",
 "parameters": {"section": {"name": "sections", "sections": [
   {"section": {"name": "Technique parameters", "vars": [
     {"var": {"name": "7A4EC92A-7F7F-4389-A4C2-C9AEF4E3D320", "value": "40M"}}]}}]}}}
```

Then `groupe.json`, a group that holds web-01 only:

```json
{"displayName": "Web-01 seul", "category": "GroupRoot", "dynamic": true,
 "query": {"select": "node", "composition": "and", "where": [
   {"objectType": "node", "attribute": "nodeHostname", "comparator": "eq", "value": "web-01.lab"}]}}
```

Create both. Sending JSON adds the `-H Content-Type:application/json` header.
Each call returns the identifier of the created object: write them down, yours
will be different.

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

**Your turn:** write `regle.json`, which links the directive to the group, by
filling the two blanks with your identifiers. A group is named by `group:`
followed by its identifier.

```json
{"displayName": "Journal des web", "directives": ["___"],
 "targets": [{"include": {"or": ["group:___"]}, "exclude": {"or": []}}], "enabled": true}
```

Create the rule, keeping its identifier:

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -H Content-Type:application/json -X PUT $A/rules --data @regle.json | jq -c '.result, .data.rules[0].id'
```

Then make web-01 fetch its policies, and start a run:

```bash
ssh web-01.lab sudo rudder agent update
ssh web-01.lab sudo rudder agent run | grep journal_taille
```

```text
E| repaired      journal_taille            Le journal ne dépasse p| ... taille.conf  was repaired
E| repaired      journal_taille            journald relit sa config| ... Restart service systemd-journald  was repaired
```

If the technique does not show up, wait a few seconds and run both commands
again: the server must first compute the group and generate the policies. If
the agent ran on its own in the meantime, the first line already says
`compliant ... was correct`.

**Your turn:** read on web-01 the file the technique wrote.

**Answer:**

```bash
ssh web-01.lab sudo cat /etc/systemd/journald.conf.d/taille.conf
```

```text
[Journal]
SystemMaxUse=40M
```

## 🪤 Exercise 6: a property missing on a single node

Extend the rule to every node except the server. Write `tous.json`:

```json
{"targets": [{"include": {"or": ["special:all_exceptPolicyServers"]}, "exclude": {"or": []}}]}
```

Send it to the rule. Replace `<regle>` with its identifier:

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -H Content-Type:application/json -X POST $A/rules/<regle> --data @tous.json | jq .result
```

Run an update and a run on web-02, then read its `taille.conf`:
`SystemMaxUse=40M`.

Now you want one size per machine. A directive can read a node property with
`${node.properties[name]}`. Get the node identifiers:

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton "$A/nodes?include=minimal" | jq -c '.data.nodes[] | {hostname, id}'
```

```text
{"hostname":"rudder.lab","id":"root"}
{"hostname":"web-02.lab","id":"f3ef30c6-8f47-4df6-b9c3-2cb081944213"}
{"hostname":"web-01.lab","id":"e6bc1d4a-bf63-4b93-bdbd-5a9eec4f7e5a"}
```

Write `web01.json`, the `taille_journal` property set to `50M`:

```json
{"properties": [{"name": "taille_journal", "value": "50M"}]}
```

Set it on **web-01 only** (`<web-01>` is its identifier):

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -H Content-Type:application/json -X POST $A/nodes/<web-01> --data @web01.json | jq .result
```

Then write `valeur.json`, which only changes the value of the parameter:

```json
{"parameters": {"section": {"name": "sections", "sections": [
  {"section": {"name": "Technique parameters", "vars": [
    {"var": {"name": "7A4EC92A-7F7F-4389-A4C2-C9AEF4E3D320", "value": "${node.properties[taille_journal]}"}}]}}]}}}
```

Send it to the directive (`<directive>` is its identifier):

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -H Content-Type:application/json -X POST $A/directives/<directive> --data @valeur.json | jq .result
```

**Your turn:** web-01 has its property. Predict the value it will write after
an update and a run, then check.

**Answer:** still 40M.

```text
ok: Rudder agent policies were updated.
E| compliant     journal_taille            Le journal ne dépasse p| ... taille.conf  was correct
```

```text
[Journal]
SystemMaxUse=40M
```

The agent says `ok`, the run is compliant, and nothing changed. On the server,
policy generation failed, because web-02 does not have the property:

```text
ERROR policy.generation - ... Error with parameters expansion for node 'web-02.lab' ...
When processing directive 'Journal des web'; ... Missing property '${node.properties[taille_journal]}' on node 'web-02.lab' ...
```

A property missing on **one** node of the rule blocks generation for all of
them. web-01 keeps its old policies, and nothing on its side says so.

**Your turn:** unblock the situation without touching the rule.

**Answer:** set the property on web-02, for example to `60M`, in a
`web02.json` file sent with the web-02 identifier. After an update and a run
on each machine, web-01 writes `SystemMaxUse=50M` and web-02
`SystemMaxUse=60M`.

## ♻️ Exercise 7: upload the same version number again

In `technique.yml`, add a line under `SystemMaxUse=${taille_max}`, aligned on
it (six spaces):

```text
      MaxRetentionSec=1month
```

Without changing the version number, rebuild the archive and upload it: the
steps of exercise 4. The list of versions still says `["1.0"]`.

**Your turn:** predict the content of `taille.conf` on web-01 after an update
and a run, then read it.

**Answer:** the new line has arrived.

```text
[Journal]
SystemMaxUse=50M
MaxRetentionSec=1month
```

The server replaced the 1.0 without a word, and the directive, which did not
move, serves the new content to every node of the rule. Two different contents
carry the same number. The parameter value held: the identifiers were frozen.
To go back:

```bash
git restore technique.yml
```

Then archive, upload, update and run on web-01: the `MaxRetentionSec` line
goes away.

## 🧪 Exercise 8: a 1.1 that adds a parameter

The 1.1 also limits the size of each journal file, with a new parameter. In
`technique.yml`, change `version: '1.0'` to `version: '1.1'`. Add this item at
the end of the `items` list, just before the `params:` line:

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

Then this parameter, at the very end of the file:

```yaml
- name: taille_fichier
  description: Taille maximale de chaque fichier du journal, par exemple 8M
```

**Your turn:** the new item and the new parameter have no identifier. Do what
is needed to freeze them before uploading the 1.1.

**Answer:** a build with `--export`, then the same `cp` as in exercise 1.

```bash
rm -rf target
rudderc build --export -l /opt/rudder-lib/tree
cp technique.ids.yml technique.yml
```

Rebuild the archive with `1.1` in the name and in the path, and upload it. The
list of versions now says:

```text
[
  "1.0",
  "1.1"
]
```

Read the parameters of the 1.1, as in exercise 5. There are two:

```text
{"id":"7a4ec92a-7f7f-4389-a4c2-c9aef4e3d320","name":"taille_max"}
{"id":"c1b0024f-f721-417a-9848-724ec85986ae","name":"taille_fichier"}
```

Before switching the directive, put web-02 in Audit mode: it will tell what it
would do, without doing it. Write `audit.json`:

```json
{"policyMode": "audit"}
```

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -H Content-Type:application/json -X POST $A/nodes/<web-02> --data @audit.json | jq .result
```

Write `version.json`, which only changes the version:

```json
{"techniqueVersion": "1.1"}
```

**Your turn:** send it to the directive. Predict the server's answer.

**Answer:** a refusal.

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -H Content-Type:application/json -X POST $A/directives/<directive> --data @version.json | jq .errorDetails
```

```text
"Error with directive Parameters; cause was: Unexpected: Parameter 'C1B0024F-F721-417A-9848-724EC85986AE' value is not valid, values are: [  ] : 'Taille maximale de chaque fichier du journal, par exemple 8M' field must not be empty"
```

The 1.1 has a parameter the directive does not know, and it cannot be empty.
The directive stays on 1.0. You must give the version and the value of the new
parameter in the same call. Write `v11.json`, with your two identifiers in
upper case:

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

Give both variables: this way `taille_max` keeps its value.

**Your turn:** run an update and a run on each machine. Predict what each one
will say about the new file, then list `/etc/systemd/journald.conf.d/` with
`sudo ls`.

**Answer:** web-01 creates the file.

```text
E| repaired      journal_taille            Taille de chaque fichier| ... fichier.conf  was repaired
fichier.conf
taille.conf
```

web-02 reports the gap and touches nothing. The lines start with `A|`, for
Audit:

```text
A| non-compliant journal_taille            Taille de chaque fichier| ... fichier.conf  was not correct
taille.conf
```

The result suits you. Put web-02 back in the fleet's mode with a
`defaut.json` file that holds `{"policyMode": "default"}`, then run an update
and a run. The file is created (`repaired`), with `SystemMaxFileSize=8M`. Keep
the 1.1 in the history:

```bash
git commit -am "Version 1.1 : taille de chaque fichier"
```

## ⏪ Exercise 9: go back

Put the directive back on 1.0. Write `v10.json`, which holds only
`{"techniqueVersion": "1.0"}`, and send it like `version.json`.

**Your turn:** does the server accept? Then read the directive variables
again.

**Answer:** it accepts, and the directive has lost the value of
`taille_fichier`.

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton $A/directives/<directive> | jq -c '.data.directives[0].parameters.section.sections[0].section.vars'
```

```text
[{"var":{"name":"7A4EC92A-7F7F-4389-A4C2-C9AEF4E3D320","value":"${node.properties[taille_journal]}"}}]
```

The 1.0 does not have this parameter, so the directive does not keep it. To
go back to 1.1, you would have to give `8M` again.

**Your turn:** after an update and a run on web-01, is `fichier.conf` still
there?

**Answer:** yes.

```text
E| compliant     journal_taille            Le journal ne dépasse p| ... taille.conf  was correct
fichier.conf
taille.conf
```

The 1.0 says nothing about `fichier.conf`, so it does not remove it. Going
back to a previous version does not undo what the next one did.

**Your turn:** write a 1.2 that removes the file. The `file_absent` method
takes a single parameter, `path`. The `taille_fichier` parameter is no longer
used.

**Answer:** replace the item of the 1.1, remove the parameter and change the
version number. `git diff` shows:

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

Freeze the identifier of the new item, upload the 1.2, then switch the
directive to 1.2 with a `v12.json`. The 1.2 adds no parameter: the version
alone is enough. After an update and a run on both machines:

```text
E| repaired      journal_taille            Plus de limite par fichi| ... Remove file /etc/systemd/journald.conf.d/fichier.conf  was repaired
```

To undo a change, you ship a version that undoes it. Commit the 1.2.

## 🧹 Clean up

**Your turn:** remove the rule, the directive and the group, in that order.
Use the `DELETE` method on the address of each object, with its ID.
`jq .result` must return `"success"` for each call.

**Answer:**

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -X DELETE $A/rules/<regle> | jq .result
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -X DELETE $A/directives/<directive> | jq .result
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -X DELETE $A/groups/<groupe> | jq .result
```

**Your turn:** remove each version of the technique the same way, then ask
for the list of versions.

**Answer:**

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -X DELETE $A/techniques/journal_taille/1.0 | jq .result
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -X DELETE $A/techniques/journal_taille/1.1 | jq .result
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -X DELETE $A/techniques/journal_taille/1.2 | jq .result
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton $A/techniques/journal_taille | jq '[.data.techniques[].version]'
```

The last command returns `[]`. Empty the property on both nodes. Write
`sans-propriete.json`:

```json
{"properties": [{"name": "taille_journal", "value": ""}]}
```

**Your turn:** send it to web-01 and to web-02, like `web01.json` earlier.

**Answer:**

```bash
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -H Content-Type:application/json -X POST $A/nodes/<web-01> --data @sans-propriete.json | jq .result
curl -sS --cacert ~/rudder.pem -H @$HOME/.rudder-jeton -H Content-Type:application/json -X POST $A/nodes/<web-02> --data @sans-propriete.json | jq .result
```

On each machine, remove the file and restart journald:

```bash
ssh web-01.lab sudo rm -f /etc/systemd/journald.conf.d/taille.conf
ssh web-01.lab sudo systemctl restart systemd-journald
ssh web-02.lab sudo rm -f /etc/systemd/journald.conf.d/taille.conf
ssh web-02.lab sudo systemctl restart systemd-journald
```

`sudo ls /etc/systemd/journald.conf.d/` returns nothing on both machines.
Finally, remove your work files:

```bash
rm -rf target
rm directive.json groupe.json regle.json tous.json web01.json web02.json valeur.json
rm audit.json defaut.json version.json v10.json v11.json v12.json sans-propriete.json
```

The `~/journal_taille` repository keeps your commits up to 1.2. Leave it: the
lab preparation rebuilds it at 1.0 on every `dsoxlab run`.

From your workstation, check that the challenge has not started:

```bash
dsoxlab check rudder-deposer-une-technique
```

The score is 0.

## 🎯 The challenge

A colleague wrote version 1.1 of a technique that tunes the kernel of web-02.
It is committed, and it has never left the disposable machine. The brief
details what is expected:

```bash
dsoxlab challenge rudder-deposer-une-technique
```
