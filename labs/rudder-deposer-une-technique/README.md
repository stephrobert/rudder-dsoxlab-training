# Upload a technique to the Rudder server through the API

A technique built with `rudderc` is useless while it stays on the machine that
built it. In this course, you upload it to the server through the API, use it
in a directive, then ship successive versions. You will also see what the
server accepts without a word.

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
`~/rudder.pem`. To avoid typing them on every call, set a variable and a
function in your session:

```bash
A=https://rudder.lab/rudder/api/latest
api() { curl -sS --cacert ~/rudder.pem -H @"$HOME/.rudder-jeton" "$@"; }
```

`api` runs `curl` with the certificate and the token, then adds whatever you
write after it. If you open a new terminal, set them again.

The course takes place in `~/journal_taille`, a Git repository holding a
working technique. It writes `/etc/systemd/journald.conf.d/taille.conf` from
the `taille_max` parameter, then restarts journald if the file changed.

```bash
cd ~/journal_taille
```

## 📦 Exercise 1: what the archive holds

`rudderc build` compiles the technique. With `--export`, it also makes an
archive ready to send:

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

**Your turn:** list the archive content. `unzip` is not installed, but Python
reads zip files: `python3 -m zipfile -l <archive>`.

**Answer:** a single entry.

```text
File Name                                             Modified             Size
archive/techniques/ncf_techniques/journal_taille/1.0/technique ...          802
```

Note its name: `technique`, with no extension. It holds the content of
`technique.yml`.

## 🕳️ Exercise 2: an upload that says "success"

The server receives an archive on `/archives/import`, sent as a form:

```bash
api -X POST $A/archives/import --form archive=@target/journal_taille-1.0.zip
```

```text
{"action":"import","result":"success","data":{"success":true}}
```

**Your turn:** predict what the server now knows about `journal_taille`, then
ask it:

```bash
api $A/techniques/journal_taille | jq ".data.techniques"
```

**Answer:** nothing.

```text
[]
```

The server received the archive, answered `success`, and stored nothing. It
expects a file named `technique.yml`, and the one in the archive is called
`technique`. A `success` from the import does not prove the technique is
there: only the version list tells.

## 🔁 Exercise 3: rebuild the archive

Extract the archive into `target/z`, rename the file, then zip the `archive`
folder again:

```bash
python3 -m zipfile -e target/journal_taille-1.0.zip target/z
mv target/z/archive/techniques/ncf_techniques/journal_taille/1.0/technique target/z/archive/techniques/ncf_techniques/journal_taille/1.0/technique.yml
cd target/z
python3 -m zipfile -c ../depot.zip archive
cd ../..
```

**Your turn:** send `target/depot.zip` as in exercise 2, then ask for the
version list. `jq "[.data.techniques[].version]"` keeps only the numbers.

**Answer:**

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

You will run these five commands again for each version. Only the version
number changes, in the archive name and in the path.

## 🎯 Exercise 4: a directive, a group, a rule

A directive gives a value to each parameter of the technique. The API names
these parameters by their identifier, not by their name. Read them:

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

Write `directive.json`. The variable name is the parameter identifier,
**in upper case**:

```json
{"techniqueName": "journal_taille", "techniqueVersion": "1.0",
 "displayName": "Journal des web",
 "parameters": {"section": {"name": "sections", "sections": [
   {"section": {"name": "Technique parameters", "vars": [
     {"var": {"name": "86846ED2-3014-49E1-82D3-1FD40725D381", "value": "40M"}}]}}]}}}
```

Then `groupe.json`, a group that holds web-01 only:

```json
{"displayName": "Web-01 seul", "category": "GroupRoot", "dynamic": true,
 "query": {"select": "node", "composition": "and", "where": [
   {"objectType": "node", "attribute": "nodeHostname", "comparator": "eq", "value": "web-01.lab"}]}}
```

Create both. Each call returns the identifier of the new object: write them
down, yours will differ.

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

**Your turn:** write `regle.json`, which links the directive to the group, by
filling in the two blanks with your identifiers. A group is written as
`group:` followed by its identifier.

```json
{"displayName": "Journal des web", "directives": ["___"],
 "targets": [{"include": {"or": ["group:___"]}, "exclude": {"or": []}}], "enabled": true}
```

Create the rule, and keep its identifier:

```bash
api -X PUT -H "Content-Type: application/json" $A/rules --data @regle.json | jq -c ".result, .data.rules[0].id"
```

Then have web-01 fetch its policies, and start a run:

```bash
ssh web-01.lab sudo rudder agent update
ssh web-01.lab sudo rudder agent run | grep journal_taille
```

```text
E| repaired      journal_taille            Le journal ne dépasse p| ... taille.conf  was repaired
E| repaired      journal_taille            journald relit sa config| ... Restart service systemd-journald  was repaired
```

If the technique does not show up, wait a few seconds and run both commands
again: the server must first compute the group and generate the policies.

**Your turn:** ask journald which limit it uses.

**Answer:** the remote command sits between double quotes. Without them,
`ssh` loses the single quotes around `System Journal`.

```bash
ssh web-01.lab "sudo journalctl -u systemd-journald -g 'System Journal' -n 1 --no-pager"
```

```text
... System Journal (...) is 94.2M, max 40M, 0B free.
```

The used size depends on the machine. The limit is indeed 40M.

## 🪤 Exercise 5: a property missing on one node

Extend the rule to every node except the server. Replace `<regle>` with your
rule identifier:

```bash
api -X POST -H 'Content-Type: application/json' $A/rules/<regle> --data '{"targets":[{"include":{"or":["special:all_exceptPolicyServers"]},"exclude":{"or":[]}}]}' | jq -c '.result'
```

Run an update and a run on web-02, then read its limit: `max 40M`.

Now you want one size per machine. A directive can read a node property with
`${node.properties[name]}`. Get the node identifiers:

```bash
api "$A/nodes?include=minimal" | jq -r '.data.nodes[] | "\(.hostname) \(.id)"'
```

```text
rudder.lab root
web-02.lab 713078b4-f819-4d03-86a3-38c441790ee9
web-01.lab 8b7f3f9b-b502-4a74-bf9a-5c6d574dc401
```

Set the `taille_journal` property on **web-01 only**:

```bash
api -X POST -H 'Content-Type: application/json' $A/nodes/<web-01> --data '{"properties":[{"name":"taille_journal","value":"50M"}]}' | jq -c '.result'
```

Then write `valeur.json`, which only changes the parameter value:

```json
{"parameters":{"section":{"name":"sections","sections":[{"section":{"name":"Technique parameters","vars":[{"var":{"name":"86846ED2-3014-49E1-82D3-1FD40725D381","value":"${node.properties[taille_journal]}"}}]}}]}}}
```

Send it to the directive (`<directive>` is its identifier):

```bash
api -X POST -H 'Content-Type: application/json' $A/directives/<directive> --data @valeur.json | jq -c '.result'
```

**Your turn:** web-01 has its property. Predict the limit it will use after an
update and a run, then check it.

**Answer:** still 40M.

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

The agent says `ok`, the run is compliant, and nothing changed. On the server,
policy generation failed, because web-02 lacks the property:

```text
ERROR policy.generation - ... Error with parameters expansion for node 'web-02.lab' ...
When processing directive 'Journal des web'; ... Missing property '${node.properties ...
```

A property missing on **one** node of the rule blocks generation for all of
them. web-01 keeps its old policies, and nothing tells you so on its side.

**Your turn:** unblock it without touching the rule.

**Answer:** set the property on web-02, for example to `60M`, with the same
command and web-02's identifier. After an update and a run on each machine:

```text
... System Journal (...) is 94.2M, max 50M, 0B free.
... System Journal (...) is 64M, max 60M, 0B free.
```

web-01 reads 50M, web-02 reads 60M.

## ♻️ Exercise 6: upload the same version number again

In `technique.yml`, add a line under `SystemMaxUse=${taille_max}`, aligned
with it:

```text
        MaxRetentionSec=1month
```

Without changing the version number, rebuild the archive and upload it: the
five commands of exercise 3, after an `rm -rf target` and a new
`rudderc build --export`. The version list still says `["1.0"]`.

**Your turn:** predict the content of `taille.conf` on web-01 after an update
and a run, then read it.

**Answer:** the new line arrived.

```text
[Journal]
SystemMaxUse=50M
MaxRetentionSec=1month
```

The server replaced 1.0 without a word, and the directive, which did not
change, serves the new content to every node of the rule. Two different
contents carry the same number. To go back:

```bash
git restore technique.yml
```

Then build, archive, upload, update and run on web-01: the `MaxRetentionSec`
line goes away.

## 🧪 Exercise 7: ship a 1.1 under watch

Add an item at the end of `technique.yml`:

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

Change `version: "1.0"` to `version: "1.1"`. Build, rebuild the archive with
`1.1` in the name and the path, upload it. The version list now says:

```text
[
  "1.0",
  "1.1"
]
```

Before switching the directive, put web-02 in Audit mode: it will tell what it
would do, without doing it.

```bash
api -X POST -H 'Content-Type: application/json' $A/nodes/<web-02> --data '{"policyMode":"audit"}' | jq -c '.result'
api -X POST -H 'Content-Type: application/json' $A/directives/<directive> --data '{"techniqueVersion":"1.1"}' | jq -c '.result, .data.directives[0].techniqueVersion'
```

```text
"success"
"success"
"1.1"
```

**Your turn:** run an update and a run on each machine. Predict what each one
will say about the new file, then list `/etc/systemd/journald.conf.d/` with
`sudo ls`.

**Answer:** web-01 creates the file.

```text
E| repaired      journal_taille            Taille de chaque fichier| ... fichier.conf  was repaired
fichier.conf
taille.conf
```

web-02 reports the gap and touches nothing. Its lines start with `A|`, for
Audit:

```text
A| non-compliant journal_taille            Taille de chaque fichier| ... fichier.conf  was not correct
taille.conf
```

The result suits you: put web-02 back in the fleet mode,
`{"policyMode":"default"}`, then run an update and a run. The file is created
(`repaired`). Keep 1.1 in the history:

```bash
git commit -qam "Version 1.1 : taille de chaque fichier"
```

## ⏪ Exercise 8: going back

Set the directive back to 1.0, with the same call as for 1.1.

**Your turn:** after an update and a run on web-01, is `fichier.conf` still
there?

**Answer:** yes.

```text
E| compliant     journal_taille            Le journal ne dépasse p| ... taille.conf  was correct
fichier.conf
taille.conf
```

Version 1.0 says nothing about `fichier.conf`, so it does not remove it. Going
back to a previous version does not undo what the next one did.

**Your turn:** write a 1.2 that removes the file. The `file_absent` method
takes a single parameter, `path`.

**Answer:** replace the 1.1 item, and change the version number. `git diff`
shows:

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

Build, upload 1.2, switch the directive to 1.2, then update and run on both
machines:

```text
E| repaired      journal_taille            Plus de limite par fichi| ... Remove file /etc/systemd/journald.conf.d/fichier.conf  was repaired
taille.conf
```

To undo a change, you ship a version that undoes it.

## 🧹 Cleanup

Delete the rule, the directive and the group, in that order:

```bash
api -X DELETE $A/rules/<regle> | jq -c '.result'
api -X DELETE $A/directives/<directive> | jq -c '.result'
api -X DELETE $A/groups/<groupe> | jq -c '.result'
```

Then each version of the technique:

```bash
api -X DELETE $A/techniques/journal_taille/1.0 | jq -c '.result'
api -X DELETE $A/techniques/journal_taille/1.1 | jq -c '.result'
api -X DELETE $A/techniques/journal_taille/1.2 | jq -c '.result'
api $A/techniques/journal_taille | jq "[.data.techniques[].version]"
```

The last command returns `[]`. Clear the property on both nodes by sending an
empty value:

```bash
api -X POST -H 'Content-Type: application/json' $A/nodes/<web-01> --data '{"properties":[{"name":"taille_journal","value":""}]}' | jq -c '.result'
api -X POST -H 'Content-Type: application/json' $A/nodes/<web-02> --data '{"properties":[{"name":"taille_journal","value":""}]}' | jq -c '.result'
```

On each machine, remove the file and restart journald:

```bash
ssh web-01.lab sudo rm -f /etc/systemd/journald.conf.d/taille.conf
ssh web-01.lab sudo systemctl restart systemd-journald
ssh web-02.lab sudo rm -f /etc/systemd/journald.conf.d/taille.conf
ssh web-02.lab sudo systemctl restart systemd-journald
```

journald goes back to its default limit, computed from the disk size:

```text
... System Journal (...) is 94.2M, max 987.6M, 893.3M free.
```

Finally, remove your work files:

```bash
rm -rf target directive.json groupe.json regle.json valeur.json
```

From your workstation, check that the challenge has not started:

```bash
dsoxlab check rudder-deposer-une-technique
```

The score is 0.

## 🎯 The challenge

A colleague wrote version 1.1 of a technique that tunes the kernel of web-02.
It is committed, and it never left the disposable machine. The statement
details what is expected:

```bash
dsoxlab challenge rudder-deposer-une-technique
```
