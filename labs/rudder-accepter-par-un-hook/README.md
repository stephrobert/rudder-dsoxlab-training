# Accept a Rudder machine with a hook

A machine that registers with Rudder stays pending until someone accepts it. A
hook is a script that Rudder starts when the inventory of a pending machine
arrives. You will read the example shipped with Rudder and find its flaw,
compute the fingerprint of an agent certificate in two ways, search a
"fingerprint name" list, and see what a hook leaves in the log of the server.

Related page: [Accept a Rudder machine with a hook](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/accepter-par-un-hook/).
Keep it open: it gives the complete hook.

## 🔧 Before you start

If you follow this course in the training space (TUI), the lab is already
started. Otherwise, start it:

```bash
dsoxlab run rudder-accepter-par-un-hook
```

You are connected to `rudder.lab`. `web-01.lab` and `web-02.lab` have just been
reinstalled and wait to be accepted. From the server, `ssh web-01.lab` and
`ssh web-02.lab` open a session on them. The web interface opens at
`https://10.10.150.11/rudder`, with the account `admin` and the password
`Admin-Rudder-Lab`.

Do not accept any machine during the course: that is the work of the challenge.

## ⏸️ Exercise 1: read the hooks folder

Acceptance hooks live in a folder of the server. List it:

```bash
ls -l /opt/rudder/etc/hooks.d/node-inventory-received-pending/
```

The output shows three files: `auto-accept-nodes.example`, `hook-template` and
`readme.adoc`.

**Your turn:** does Rudder start one of these files when an inventory arrives?

**Answer:** no. Their modes start with `-rw-r--r--`: none is executable. A hook
must be owned by `root` and executable, otherwise Rudder ignores it, without
any trace.

## 🔍 Exercise 2: find the flaw of the example

The shipped example accepts a machine that carries the property `accept` with
the value `auto-accept`. It picks this property with the `jq` line
`select(.name = "accept")`. Replay it on a list of two properties:

```bash
echo '[{"name":"site","value":"lyon"},{"name":"accept","value":"auto-accept"}]' | jq -c '.[] | select(.name = "accept")'
```

**Your turn:** how many properties does the line keep? Fix it so that it keeps
only `accept`.

**Answer:** it keeps both. In `jq`, `=` assigns a value, it does not compare.
The fixed filter uses `==`:

```bash
echo '[{"name":"site","value":"lyon"},{"name":"accept","value":"auto-accept"}]' | jq -c '.[] | select(.name == "accept")'
```

The output only holds `{"name":"accept","value":"auto-accept"}`. Even fixed,
the criterion stays weak: the property comes from the machine itself, and any
machine can declare `accept=auto-accept`.

## 🐚 Exercise 3: `sh` is not `bash`

The example starts with `#!/bin/sh`. On Debian 13, `sh` is `dash`. Try a test
written with `==`:

```bash
sh -c '[ "a" == "a" ] && echo oui'
```

**Your turn:** what does `dash` answer, and how do you write the same test for
it?

**Answer:** `sh: 1: [: a: unexpected operator`, and nothing is printed. `dash`
knows `=`, not `==`. `sh -c '[ "a" = "a" ] && echo oui'` prints `oui`. Write
your hooks in `#!/bin/bash` if you use the `bash` syntax.

## 🔑 Exercise 4: read the fingerprint of an agent in two ways

The fingerprint of the agent certificate is what the machine proves when it
signs its inventory. It can be read on the machine, and through the API.

In the interface, open **Users & access**, then **API accounts**. Create an
account `cours-hook`, with `Read only`, and an end date one week ahead. On
`rudder.lab`, store its token as in the lesson on the API: create the empty
file, then paste the line `X-API-Token: <token>` with `vi`.

```bash
install -m 600 /dev/null entete-cours
vi entete-cours
```

Copy the certificate of the server, then read the list of pending machines,
with all their details:

```bash
install -m 644 /opt/rudder/etc/ssl/server.cert rudder.pem
curl --cacert rudder.pem -H @entete-cours -o attente.json 'https://rudder.lab/rudder/api/24/nodes/pending?include=full'
jq -r '.data.nodes[].hostname' attente.json
```

The output gives `web-01.lab` and `web-02.lab`. Extract the certificate of
`web-01.lab`, then compute its fingerprint:

```bash
jq -r '.data.nodes[] | select(.hostname == "web-01.lab") | .managementTechnologyDetails.cfengineKeys[0]' attente.json > agent-web-01.pem
openssl x509 -in agent-web-01.pem -noout -fingerprint -sha256
```

**Your turn:** which command do you run on `web-01.lab` to get the same
fingerprint?

**Answer:** the same `openssl` command, on the certificate of the agent:

```bash
ssh web-01.lab sudo openssl x509 -in /opt/rudder/etc/ssl/agent.cert -noout -fingerprint -sha256
```

Both lines are identical. This is the comparison the hook makes at each
inventory.

## 📝 Exercise 5: compare a whole line

The hook looks for the fingerprint in a list with `grep -qxF`: exact text,
whole line. Write a test list that keeps the prefix of `openssl`:

```bash
printf 'sha256 Fingerprint=AA:BB\n' > essai-liste
grep -qxF 'AA:BB' essai-liste
echo $?
```

**Your turn:** what is the exit code, and why?

**Answer:** `1`: the line of the list is `sha256 Fingerprint=AA:BB`, not
`AA:BB`. Write the list without the prefix. In the hook, the line of `openssl`
loses its prefix with `${LIGNE#*=}`, which removes everything up to the first
`=`:

```bash
LIGNE='sha256 Fingerprint=AA:BB'
echo "${LIGNE#*=}"
```

The output is `AA:BB`.

## 📋 Exercise 6: search a two-column list

A list of expected machines often has two columns: the fingerprint, a space,
then the name. Write a test list of two lines:

```bash
printf 'AA:11 db-01.lab\nBB:22 db-02.lab\n' > equipe.txt
```

`awk` splits each line on spaces: `$1` is the first column, `$2` the second.
Print the first column:

```bash
awk '{print $1}' equipe.txt
```

The output gives `AA:11` then `BB:22`.

**Your turn:** complete the command `awk '{print …}' equipe.txt` to print only
the names.

**Answer:** `awk '{print $2}' equipe.txt` prints `db-01.lab` then `db-02.lab`.

A machine `db-09.lab` comes with the fingerprint `BB:22`. Look for this
fingerprint in the first column only:

```bash
awk '$1 == "BB:22"' equipe.txt
```

The output is `BB:22 db-02.lab`: the fingerprint is known, but under another
name. A hook that only looks at the first column would accept `db-09.lab`.

**Your turn:** write a `grep -xF` command that looks for the whole
"fingerprint name" line of `db-09.lab`, then read its exit code with
`echo $?`. Do it again for `db-02.lab`.

**Answer:** for `db-09.lab`, `grep` prints nothing and the code is `1`:

```bash
grep -xF 'BB:22 db-09.lab' equipe.txt
echo $?
```

For `db-02.lab`, `grep -xF 'BB:22 db-02.lab' equipe.txt` prints
`BB:22 db-02.lab`, and the code is `0`. With `-x`, the fingerprint and the
name must be together on the same line.

## 📜 Exercise 7: see the trace of a hook that refuses

A hook that ends in `0` leaves nothing in the log of the server. A hook that
ends in `32` writes a warning there. Set up a test hook that always refuses:

```bash
sudo install -m 755 /dev/null /opt/rudder/etc/hooks.d/node-inventory-received-pending/05-essai
sudo vi /opt/rudder/etc/hooks.d/node-inventory-received-pending/05-essai
```

Write these three lines in it:

```bash
#!/bin/bash
echo "essai : $RUDDER_NODE_HOSTNAME"
exit 32
```

Make `web-01.lab` send its inventory again, then look for the trace:

```bash
ssh web-01.lab sudo rudder agent inventory
sudo grep -A1 'Exit code=32' /var/log/rudder/webapp/webapp.log | tail -2
```

**Your turn:** what do the two lines found hold?

**Answer:** two `WARN` warnings. The first gives the code and the hook:
`Exit code=32 for hook:` followed by the path of `05-essai`. The second copies
the output of the hook: `-> stdout : essai : web-01.lab`. If `grep` finds
nothing, wait a few seconds for the server to process the inventory, then run
it again. Then remove the test hook:

```bash
sudo rm /opt/rudder/etc/hooks.d/node-inventory-received-pending/05-essai
```

## 🧹 Cleanup

In the interface, delete the account `cours-hook`. On `rudder.lab`, remove the
files of the course:

```bash
rm entete-cours attente.json agent-web-01.pem essai-liste equipe.txt
```

Keep `rudder.pem`: it can help in the challenge. Check that the hooks folder
only holds the three shipped files:

```bash
ls /opt/rudder/etc/hooks.d/node-inventory-received-pending/
```

From your workstation, check that the challenge has not started:

```bash
dsoxlab check rudder-accepter-par-un-hook
```

The score is 0.

## 🎯 The challenge

Only one of the two machines is expected. Your hook must accept it, and leave
the other one pending. The statement details what is expected:

```bash
dsoxlab challenge rudder-accepter-par-un-hook
```
