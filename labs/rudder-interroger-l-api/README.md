# Drive Rudder through its REST API with curl and jq

An API call talks to the Rudder server, never to the machines. The server
answers `success` as soon as it has recorded the request, and the machine only
changes at its next run. You will create an API account and store its token,
check the server before sending it that token, read nodes, then write a
property and a rule with `curl` and `jq`.

Related page: [Drive Rudder through its REST API with curl and jq](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/api-rest/).
Keep it open: it explains every answer of the API.

## 🔧 Before you start

If you follow this course in the training space (TUI), the lab is already
started. Otherwise, start it:

```bash
dsoxlab run rudder-interroger-l-api
```

You are connected to `web-01.lab`, the workstation the calls start from. The
name `rudder.lab` resolves there, and `curl`, `jq` and `openssl` are installed.
The web interface opens at `https://10.10.150.11/rudder`, with the account
`admin` and the password `Admin-Rudder-Lab`.

The directive `Configuration API`, the group `Serveurs API` and the property
`site=lyon` of `web-02.lab` are for the challenge. Do not touch them during the
course. The exercises work on `web-01.lab`, on the directive
`Message du cours` and the group `Postes du cours` prepared for you, and on
objects you create and then remove.

## ⏸️ Exercise 1: create a read-only account

In the interface, open **Users & access**, then **API accounts**. Create an
account named `cours-lecture`.

**Your turn:** which right does the form offer by default, and which one do you
choose for an account that only reads?

**Answer:** `Full access` is preselected. Choose `Read only`. Also set the end
date one week ahead: an account without an end stays valid until someone
deletes it.

The token is shown only once. Copy it, without pasting it into the terminal. On
`web-01.lab`, first create the empty file, with the right mode:

```bash
install -m 600 /dev/null entete-cours-lecture
```

Open it with `vi` and paste a single line, replacing `<token>` with the copied
token:

```text
X-API-Token: <token>
```

Save, then read the mode of the file with `ls -l entete-cours-lecture`.

**Answer:** the line starts with `-rw-------`. Only the `ansible` account reads
the file, and the token went neither through the history nor through a
variable.

## 🔒 Exercise 2: check the server before giving it the token

Fetch the certificate the server presents:

```bash
openssl s_client -connect rudder.lab:443 -servername rudder.lab < /dev/null 2>/dev/null | openssl x509 -out rudder.pem
```

The lesson explains this command, in the section on checking the server before
giving it the token.

Read its fingerprint:

```bash
openssl x509 -in rudder.pem -noout -fingerprint -sha256
```

**Your turn:** what do you compare this fingerprint with?

**Answer:** with the one of the certificate file, read on the server itself:

```bash
ssh rudder.lab sudo openssl x509 -in /opt/rudder/etc/ssl/server.cert -noout -fingerprint -sha256
```

Both lines are identical. Now make the first call, with the certificate and the
token:

```bash
curl --cacert rudder.pem -H @entete-cours-lecture https://rudder.lab/rudder/api/24/info
```

The answer is JSON, with `"result":"success"`.

**Your turn:** what happens if you replace `rudder.lab` with `10.10.150.11` in
the address? Predict, then try.

**Answer:** `curl` refuses the call and exits with code 60. The certificate
carries the name `rudder.lab`, not the address. Never add `-k` to get past it:
you would send the token to a server you have not checked.

## 🔍 Exercise 3: read the accepted nodes

Save the list of nodes in a file, to filter it without asking again:

```bash
curl --cacert rudder.pem -H @entete-cours-lecture -o nodes.json https://rudder.lab/rudder/api/24/nodes
```

Show the names of the machines:

```bash
jq -r '.data.nodes[].hostname' nodes.json
```

The output gives `rudder.lab`, `web-01.lab` and `web-02.lab`, in an order that
can change.

**Your turn:** write the `jq` filter that gives only the id of `web-01.lab`.
What is the id of the server?

**Answer:**

```bash
jq -r '.data.nodes[] | select(.hostname == "web-01.lab") | .id' nodes.json
```

The server has the id `root`. Keep the one of `web-01.lab`: the next exercises
use it.

## 🚫 Exercise 4: tell 401 from 403

Create a header file with a fake token. There is nothing secret in it, it can
go through the terminal:

```bash
printf 'X-API-Token: faux\n' > entete-faux
curl --cacert rudder.pem -H @entete-faux https://rudder.lab/rudder/api/24/info
```

The answer is an HTML page `Error 401 Unauthorized`. It does not say why: a
fake, expired or deleted token gets the same one.

Now try to write with the read-only account. Write the body in
`propriete.json`:

```json
{"properties": [{"name": "equipe", "value": "ops"}]}
```

Send it to `web-01.lab`, replacing `ID_WEB_01` with its id:

```bash
curl --cacert rudder.pem -H @entete-cours-lecture -H 'Content-Type: application/json' -X POST --data @propriete.json https://rudder.lab/rudder/api/24/nodes/ID_WEB_01
```

**Your turn:** what is different from the previous answer?

**Answer:** this time the answer is JSON, with `"result" : "error"` and the
message `Authorization error: User 'cours-lecture' is not allowed to access
POST api/24/nodes/{id}`. A `401` says the token is wrong, a `403` that the
right is missing.

## ✏️ Exercise 5: set a property, then remove it

In the interface, create a second account, `cours-ecriture`, with
`Full access`, and an end date one week ahead. Store its token in
`entete-cours-ecriture` as in exercise 1.

**Your turn:** send `propriete.json` to `web-01.lab` again with this account.
Write the command.

**Answer:** only the header file changes:

```bash
curl --cacert rudder.pem -H @entete-cours-ecriture -H 'Content-Type: application/json' -X POST --data @propriete.json https://rudder.lab/rudder/api/24/nodes/ID_WEB_01
```

The answer shows `"result":"success"` and lists the properties of the node:
`equipe` is `ops`. A `POST` sets the named property and keeps the others.

To remove it, send the same property with an empty value. Change the file
`propriete.json`:

```json
{"properties": [{"name": "equipe", "value": ""}]}
```

Run the same command again. The answer lists `"properties":[]`: `web-01.lab`
carries no property any more.

## 📋 Exercise 6: find ids, create a rule, delete it

A rule names its directive and its group by their id, never by their name. The
lab prepared the directive `Message du cours` and the group `Postes du cours`
for the course. The group is empty: the rule you are about to create reaches no
machine.

Save the list of directives, then keep the id of the one with the right name:

```bash
curl --cacert rudder.pem -H @entete-cours-lecture -o directives.json https://rudder.lab/rudder/api/24/directives
jq -r '.data.directives[] | select(.displayName == "Message du cours") | .id' directives.json
```

The output is an id that looks like `6b09674c-4b57-…`. Note it.

**Your turn:** do the same for the group `Postes du cours`. Write both commands.

**Answer:** the address becomes `/groups`, and the list sits under
`.data.groups`:

```bash
curl --cacert rudder.pem -H @entete-cours-lecture -o groupes.json https://rudder.lab/rudder/api/24/groups
jq -r '.data.groups[] | select(.displayName == "Postes du cours") | .id' groupes.json
```

Note this id too. Write the body of the rule in `regle.json`, replacing
`ID_DIRECTIVE` and `ID_GROUPE` with the two ids:

```json
{"displayName": "Regle du cours", "directives": ["ID_DIRECTIVE"], "targets": ["group:ID_GROUPE"]}
```

A rule is created by a `PUT` on `/rules`. Send it with the write account:

```bash
curl --cacert rudder.pem -H @entete-cours-ecriture -H 'Content-Type: application/json' -X PUT --data @regle.json https://rudder.lab/rudder/api/24/rules
```

The answer contains the id of the rule, `"enabled":true`, and a status
`Not applied` with the detail `Empty groups`. The server rewrote `targets` as
`include` and `exclude`. The rule is active, but its group holds no machine.
Note its id.

Read its compliance, replacing `ID_REGLE` with that id:

```bash
curl --cacert rudder.pem -H @entete-cours-lecture https://rudder.lab/rudder/api/24/rules/ID_REGLE/compliance
```

The compliance is `0.0` and `complianceDetails` is empty: no machine is
concerned.

Delete the rule with the write account:

```bash
curl --cacert rudder.pem -H @entete-cours-ecriture -X DELETE https://rudder.lab/rudder/api/24/rules/ID_REGLE
```

**Your turn:** run exactly the same deletion again. What does the API answer for
a rule that no longer exists?

**Answer:** `"result":"success"`, again. A successful `DELETE` does not prove the
rule existed. To know whether it exists, read it with a `GET` on
`/rules/ID_REGLE`: the answer is an error `Rule with id '…' was not found`.

## 🧹 Cleanup

In the interface, delete the accounts `cours-lecture` and `cours-ecriture`. On
`web-01.lab`, remove the files of the course:

```bash
rm entete-cours-lecture entete-cours-ecriture entete-faux propriete.json regle.json nodes.json directives.json groupes.json
```

Keep `rudder.pem`: the challenge uses it. From your workstation, check that the
challenge has not started:

```bash
dsoxlab check rudder-interroger-l-api
```

The score is 0.

## 🎯 The challenge

An API server must receive its configuration, and everything goes through the
API. The statement details what is expected:

```bash
dsoxlab challenge rudder-interroger-l-api
```
