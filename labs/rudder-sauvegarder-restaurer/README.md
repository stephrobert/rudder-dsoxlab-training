# Bring back a deleted rule and back up the Rudder server

A deleted rule undoes nothing on the machines: what it set up stays in place,
but nobody watches it any more. You will find who deleted a rule, bring it back
without losing the work done afterwards, then protect the server with a backup
that is encrypted and copied elsewhere.

Related page: [Operate the Rudder server](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/exploiter-serveur/).
Keep it open: it gives every command of the backup.

## 🔧 Before you start

If you follow this course in the training space (TUI), the lab is already
started. Otherwise, start it:

```bash
dsoxlab run rudder-sauvegarder-restaurer
```

You are connected to `rudder.lab`. The web interface opens at
`https://10.10.150.11/rudder`, with the account `admin` and the password
`Admin-Rudder-Lab`.

In the interface, the rules `Message d'équipe` and `Bannière de connexion` are
used by the challenge. Do not touch them during the course. The group
`Serveurs web` holds `web-01.lab` and `web-02.lab`.

## ⏸️ Exercise 1: disable a rule and look at the machine

In **Configurations**, then **Directives**, create a directive named
`essai exploitation` with the technique **File content**. Fill in the
**Parameters** tab:

| Field | Value |
|---|---|
| Full path of the file to manage | `/etc/essai-exploitation.conf` |
| Replace content | checked |
| Content of the file | `version 1` |

Then create the rule `Essai exploitation`, which applies this directive to the
group `Serveurs web`. Note its identifier: it is the string of characters
after `/rule/` in the address of its page.

Connect to `web-02.lab`, receive the rule and read the file:

```bash
ssh web-02.lab
sudo rudder agent update
sudo rudder agent run
cat /etc/essai-exploitation.conf
```

**Answer:** `version 1`.

A rule can be stopped without being deleted. On the page of the rule
`Essai exploitation`, open the **Actions** menu, choose **Disable**, then
confirm with the **Disable** button of the window. On `web-02.lab`, receive
the change, then edit the file by hand:

```bash
sudo rudder agent update
echo modifie | sudo tee /etc/essai-exploitation.conf
```

**Your turn:** will a run put `version 1` back? Run it, then read the file
again.

**Answer:** no, the file shows `modifie`. A disabled rule holds nothing any
more, like a deleted rule, and the run reports nothing.

If the file shows `version 1` again, the agent received the policies from
before the change: the server is still preparing them. Wait a minute, then do
the `update`, the edit and the run again.

## 🔍 Exercise 2: read what a change changed

Open **Configurations**, then **Change logs**. The log also lists the deletion
of the rule `Consignes d'exploitation` by the account `script-nocturne`. It
belongs to the challenge: do not open it to restore it during the course.
Otherwise the challenge starts half done, and the check at the end of the
course does not give 0.

**Your turn:** find the line of your change. Who made it, and what changed?

**Answer:** `admin`, on the line "Rule Essai exploitation modified". Click it:
the **Activation status** box shows the old value `true` on a red background
and the new one, `false`, on a green background. The time of the line is the
server's, in UTC: the page header says so ("dates in server time (Etc/UTC)").

The server's Git repository keeps the same change. Go back to `rudder.lab`
with `exit`. The repository belongs to the account `rudder-webapp`: run Git as
this account, and show the last commit with the list of the files it touched:

```bash
sudo -u rudder-webapp git -C /var/rudder/configuration-repository show --stat HEAD
```

**Your turn:** which file changed, and by how many lines?

**Answer:** one only, `rules/<identifier>.xml`, with the identifier noted in
exercise 1: one line added, one line removed. Run the command again without
`--stat` to read these two lines: `<isEnabled>true</isEnabled>` became
`<isEnabled>false</isEnabled>`.

## ↩️ Exercise 3: put the rule back in its previous state

In **Change logs**, click the line "Rule Essai exploitation modified", not the
one of `Consignes d'exploitation`. The box "Restore previous state of item"
offers the state `Before`, that is the rule before your change. Click
**Restore**, then **Confirm**.

**Your turn:** how do you check that the machine is held again?

**Answer:** on `web-02.lab`, receive the policies and start a run, then read
the file again. It shows `version 1` again: the rule is enabled, and the run
repaired the file. If it still shows `modifie`, wait a minute and do the
`update` and the run again.

The restore touched this rule only: the rest of the configuration stayed as it
was.

Go back to `rudder.lab` with `exit`.

## 🔒 Exercise 4: create files that only root reads

A backup holds the private key of the server and passwords in clear text. It
must be protected from the creation of each file. Open a `root` session and
create a test folder:

```bash
sudo -i
mkdir /root/essai
cd /root/essai
```

Create a first file and read its rights:

```bash
touch sans-umask
ls -l sans-umask
```

**Your turn:** can another account read this file?

**Answer:** yes, the rights start with `-rw-r--r--`: the group and the other
accounts can read it.

Now set the creation mask, then create a second file:

```bash
umask 077
touch avec-umask
ls -l avec-umask
```

The rights start with `-rw-------`: only `root` reads this file. The mask holds
for the whole session: everything you create next is protected.

## 📦 Exercise 5: archive a part of the server, and read it back

In the same `root` session, archive the settings folder of Rudder:

```bash
tar -C /opt/rudder -zcf etc.tar.gz etc/
ls -l etc.tar.gz
```

**Your turn:** how do you check that the archive holds the passwords of the
server, without extracting it?

**Answer:** by listing its content:

```bash
tar -tzf etc.tar.gz
```

The list holds `etc/rudder-passwords.conf`. An archive that exists is not
always a good archive: always read back what you saved.

## 🔐 Exercise 6: encrypt, copy, open elsewhere

Encrypt the archive with a password:

```bash
gpg --symmetric etc.tar.gz
```

Type `Essai-Lab` in both fields (move from one to the other with `Tab`). The
file `etc.tar.gz.gpg` is created.

`root` has no SSH key. Give the file to the account `ansible`, then copy it
from that account:

```bash
cp etc.tar.gz.gpg /home/ansible/
chown ansible:ansible /home/ansible/etc.tar.gz.gpg
exit
scp ~/etc.tar.gz.gpg web-02.lab:
```

On `web-02.lab`, try a wrong password first:

```bash
ssh web-02.lab
gpg --decrypt --output essai.tar.gz etc.tar.gz.gpg
```

**Your turn:** what does `gpg` answer if you type `mauvais`?

**Answer:** `decryption failed: Bad session key`, and no file is created. Run
the command again with `Essai-Lab`, then list the archive as in exercise 5.
The list is the same as on the server. This is the only proof that a copy is
useful: it opens on another machine.

## 🧹 Clean up

In the interface, first delete the rule `Essai exploitation`, then the
directive `essai exploitation`. Without a rule, nothing creates the test file
again.

On `web-02.lab`, where you are, receive this change and remove your files:

```bash
sudo rudder agent update
rm etc.tar.gz.gpg essai.tar.gz
sudo rm /etc/essai-exploitation.conf
exit
```

Do the same on `web-01.lab`:

```bash
ssh web-01.lab
sudo rudder agent update
sudo rm /etc/essai-exploitation.conf
exit
```

On `rudder.lab`, remove the test folder and the copy:

```bash
sudo rm -r /root/essai
rm ~/etc.tar.gz.gpg
```

From your workstation, check that the challenge is not started:

```bash
dsoxlab check rudder-sauvegarder-restaurer
```

The score is 0.

## 🎯 The challenge

A rule disappeared during the night, and the server has never been backed up.
The instructions detail what is expected:

```bash
dsoxlab challenge rudder-sauvegarder-restaurer
```
