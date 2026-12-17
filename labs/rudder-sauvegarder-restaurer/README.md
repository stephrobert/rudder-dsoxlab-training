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

## 🗑️ Exercise 1: delete a rule and look at the machine

In **Configurations**, then **Directives**, create a directive named
`essai exploitation` with the technique **File content**. Fill in the
**Parameters** tab:

| Field | Value |
|---|---|
| Full path of the file to manage | `/etc/essai-exploitation.conf` |
| Replace content | checked |
| Content of the file | `version 1` |

Then create the rule `Essai exploitation`, which applies this directive to the
group `Serveurs web`. Write down its id: it is the string after `/rule/` in the
address of its page.

Connect to `web-02.lab`, receive the rule and read the file:

```bash
ssh web-02.lab
sudo rudder agent update
sudo rudder agent run
cat /etc/essai-exploitation.conf
```

**Answer:** `version 1`.

In the interface, delete the rule `Essai exploitation`. Keep the directive.
Wait a few seconds, while the server prepares the new policies. On
`web-02.lab`, receive the change, then edit the file by hand:

```bash
sudo rudder agent update
echo modifie | sudo tee /etc/essai-exploitation.conf
```

**Your turn:** will a run put `version 1` back?

```bash
sudo rudder agent run
cat /etc/essai-exploitation.conf
```

**Answer:** no, the file shows `modifie`. No rule keeps it any more. The run
does not fail and nothing warns you: the machine drifts silently.

## 🔍 Exercise 2: find who deleted the rule

Open **Configurations**, then **Change logs**. Each line gives a date, a user
and a description.

**Your turn:** find the line of your deletion. Who is its author?

**Answer:** `admin`, on a line « Rule … deleted ». A change made by a script
with an API account carries the name of that account.

The Git repository of the server keeps the same changes. Go back to
`rudder.lab` with `exit`, then read the last commits:

```bash
sudo git -C /var/rudder/configuration-repository log -n 3
```

**Question:** why does Git refuse?

**Answer:** the repository belongs to the account `rudder-webapp`, and Git does
not read a repository that belongs to another account
(`detected dubious ownership`). Fix the command by running it as that account:

```bash
sudo -u rudder-webapp git -C /var/rudder/configuration-repository log -n 3
```

The first commit is the one of your deletion, with its author and its time.

## ↩️ Exercise 3: bring the rule back, and only the rule

Before restoring, create a witness: an empty static group `Témoin`. It is
created after the deletion, so it must survive the restoration.

In **Change logs**, click the line of the deletion. The box « Restore previous
state of item » offers the `Before` state. Click **Restore**, then **Confirm**.

**Your turn:** what do you check before concluding?

**Answer:** three things. The rule `Essai exploitation` is back with the id
written down in exercise 1, the same directive and the same group. The group
`Témoin` still exists. And the file of `web-02.lab` is repaired:

```bash
ssh web-02.lab
sudo rudder agent update
sudo rudder agent run
cat /etc/essai-exploitation.conf
```

The file shows `version 1` again. Had you created the rule again by hand, it
would have a new id. With **Rollback**, or with **Policy Backup**, the group
`Témoin` would have disappeared.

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
the command again with `Essai-Lab`, then list the archive:

```bash
tar -tzf essai.tar.gz
```

The list is the same as on the server. This is the only proof that a copy is
useful: it opens on another machine.

## 🧹 Clean up

In the interface, first delete the rule `Essai exploitation`, then the
directive `essai exploitation` and the group `Témoin`. Without a rule, nothing
creates the test file again.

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
