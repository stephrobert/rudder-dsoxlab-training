# Manage user accounts with Rudder

To open an account for someone on a server, you type `groupadd`, `useradd`,
then you copy their SSH key. On twenty servers, you do it twenty times. With
Rudder, you describe the account once, and each agent sets it up on its own
machine.

Here, an account needs three directives, one per subject:

| Subject | Technique |
|---|---|
| The Unix group | **Groups** |
| The account | **Users** |
| The SSH key | **SSH authorised keys** |

Be careful with the word "group": a **Unix** group gathers accounts on one
machine, a **Rudder** group gathers machines.

Related page: [Manage user accounts on a group](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/premier-cas-usage/).
Keep it open: if you cannot find a field, it shows the way.

## 🔧 Before you start

If you follow this course in the training workspace (TUI), the lab is already
started. Otherwise, start it:

```bash
dsoxlab run rudder-gerer-des-utilisateurs
```

You are connected to `rudder.lab`. The web interface opens at
`https://10.10.150.11/rudder`, with the account `admin` and the password
`Admin-Rudder-Lab`.

The course takes place on `web-01.lab`. This machine is already in the Rudder
group `Serveurs web` (web servers). The other group, `Serveurs de sauvegarde`
(backup servers), is for the challenge: leave it as it is.

You will open an account for Paul, who looks after the web servers. His
account is called `paul`, his Unix group `webteam`.

## 👥 Exercise 1: describe the Unix group

In **Configurations**, then **Directives**, the technique **Groups** is under
**System settings**, **User management**. Click it, then click **Create with
latest version**.

Name the directive `group webteam`. In the **Parameters** tab, fill in a
single field, **Name**, with the name of the Unix group. Save.

**Question:** the group `webteam` does not exist on any machine. Which setting
of the form tells Rudder to create it?

**Answer:** the box **Create the group if it doesn't exist**. It is already
ticked.

## 👤 Exercise 2: describe the account and its key

Create a second directive, named `account paul`, with the technique **Users**.
Complete the missing values:

| Field | Value |
|---|---|
| Login name for this account | ? |
| Primary group for this user | ? |
| Password for this account, **Enter pre-hashed value** tab | `*` |

Paul logs in with an SSH key, not with a password. The value `*` locks the
password of the account.

**Answer:** `paul`, then `webteam`, the group of exercise 1.

Create the third directive, named `key paul`, with the technique **SSH
authorised keys**, under **Remote access**. Put `key paul` in **Key tag** and
`paul` in **Username**. For the **Key** field, look at the files prepared for
you on `rudder.lab`:

```bash
ls ~/cles
```

**Question:** which one do you give to Rudder for Paul?

**Answer:** `paul.pub`, the public key. The other file, `paul`, is the private
key: it stays with its owner. Display the public key, then copy the whole line
into the field:

```bash
cat ~/cles/paul.pub
```

## 🔢 Exercise 3: find the order Rudder follows

Create the rule `Web accounts`: it applies your three directives to the Rudder
group `Serveurs web`. Do not start anything yet.

Rudder sorts the directives of a rule by name, in alphabetical order. The order
in which you created or ticked them does not matter.

**Prediction:** sort your three directives. On the first run, which one can
succeed? Write down your answer, then go to the machine and check:

```bash
ssh web-01.lab
sudo rudder agent run
```

**Answer:** the order is `account paul`, `group webteam`, `key paul`. The
account comes before its group, so it cannot be created, and the key has no
account to go to. Only the group is created. These are the three lines to look
for:

```text
E| error     userGroupManagement  Users    paul      The user paul ( Without any defined full name ) can not be created as the group is invalid
E| repaired  groupManagement      Groups   webteam   The group webteam has been updated
E| error     sshKeyDistribution   SSH key  key paul  The user paul does NOT exist on this machine, not adding SSH key
```

If the group already exists in your output, the agent started a run on its own
before you did: it does so every five minutes.

Run the same command twice more, and read the `repaired` lines:

| Run | What is repaired |
|---|---|
| 1 | the group |
| 2 | the account |
| 3 | the key |

Rudder gets there in the end, but it needs three runs. Without you, Paul would
have waited more than ten minutes.

**Your turn:** which names make the group come first, then the account, then
the key? Rename the directives in the interface, **Information** tab.

**Answer:** the simplest way is a number in front of each name:
`10 group webteam`, `20 account paul`, `30 key paul`. Start a run again. The
lines of your directives are all `compliant`, and their order has changed:
`groupManagement` now comes first.

**Question:** with these names, how many runs does a new machine need?

**Answer:** two. The group and the account are created on the first one. The
key of a new account is always added on the next run.

Go back to `rudder.lab` with `exit`, and log in with Paul's key:

```bash
ssh -i ~/cles/paul paul@web-01.lab
```

Type `id` to see the account and its group, then `exit`.

## 🔑 Exercise 4: give the account a password

Paul now needs a password. A password is never written as it is in a directive:
you give Rudder its **hash**, a text computed from the password, which does not
let anyone read the password back.

The command `openssl passwd` computes this hash. It needs the option that
chooses the method, here **SHA512**. Find it in the help:

```bash
openssl passwd -help
```

**Answer:** `-6`. Run the command and type twice a password made up for the
exercise:

```bash
openssl passwd -6
```

The hash starts with `$6$`. Copy the whole line. In the directive
`20 account paul`, next to the current password, click **Change**, choose
**Enter pre-hashed value**, paste the hash and save.

On `web-01.lab`, start a run, then ask for the state of the password:

```bash
sudo passwd -S paul
```

The second word of the answer gives the state: `L` for a locked password, `P`
for a usable one.

**Prediction:** what do you read now? And if you put `*` back in the
directive?

**Answer:** `P`, then `L` after another run. Put `*` back before you go on:
Paul logs in with his key.

## 💥 Exercise 5: delete the account by hand

On `web-01.lab`, a colleague picks the wrong machine and deletes the account.
Do the same:

```bash
sudo userdel paul
```

If the command answers that `paul` is used by a process, one of Paul's
connections is still open. Close it, wait a few seconds and try again.

**Prediction:** before you start the run, answer these three questions:

1. Will the directive of the group be `compliant` or `repaired`?
2. And the one of the account?
3. Will Paul be able to log in right after this run?

Start the run:

```bash
sudo rudder agent run
```

```text
E| compliant  groupManagement      Groups    webteam   The group webteam is already present and compliant with the policy
E| repaired   userManagement       Password  paul      User paul password definition  was repaired
E| repaired   userGroupManagement  Users     paul      The user paul ( Without any defined full name ) has been created on the system
E| error      sshKeyDistribution   SSH key   key paul  The user paul does NOT exist on this machine, not adding SSH key
```

**Answer:**

1. `compliant`: the Unix group is still there.
2. `repaired`: the account is created again.
3. Yes, even though the line of the key is in error. `userdel` deleted the
   account, but not the folder `/home/paul`: the key stayed inside, and the new
   account finds it there.

Check it from `rudder.lab`, with the login command of exercise 3. On the next
run, the line of the key is `compliant` again.

## 🚨 Exercise 6: find out why a secondary group is refused

Paul must also belong to the Unix group `sudo`. A colleague, who no longer
knows whether this group is called `sudo` or `wheel`, writes both. Do the same:
in the directive `20 account paul`, field **Secondary groups name for this
user**, type `sudo,wheel`, then save.

Start a run on `web-01.lab`. One line is in error:

```text
E| error  userManagement  User secondary groups  paul  Some groups do not exist. Can't set up secondary groups  could not be repaired
```

Then ask for Paul's groups:

```bash
id paul
```

**What is wrong?** The group `sudo` does exist. Use `getent group`, followed by
the name of a group, to find the mistake.

**Answer:** `getent group sudo` answers with a line, `getent group wheel`
answers nothing. On Debian, the group `wheel` does not exist: it is the name
used by Red Hat. A single wrong name in the list is enough, and Rudder adds
Paul to neither group.

Fix the field, start another run, and check with `id paul`.

**Question:** the command `rudder agent run` ended without an error, even when
the line was red. Where can you see the problem without reading every run?

**Answer:** in the interface, on the rule `Web accounts`. Its compliance had
dropped below 100 %.

## 🚪 Exercise 7: remove the account

Paul leaves the team. In the directive `20 account paul`, the field **Policy to
apply on this account** is set to **Create / update**. You will change it to
**Remove**.

**Prediction:** on how many machines will the account disappear? Where can you
check it before you save?

**Answer:** on every machine of the Rudder group the rule targets. Open
`Serveurs web` and read the list: here, only one, `web-01.lab`. With twenty
machines in the group, the account would go from all twenty.

Save, then start a run on `web-01.lab`.

**Prediction:** one directive of the rule goes into error. Which one?

**Answer:** `30 key paul`. It tries to add a key for an account that no longer
exists. Take this directive out of the rule `Web accounts`.

**Question:** what is left of Paul on the machine? Search with these three
commands:

```bash
getent passwd paul
getent group webteam
ls /home
```

**Answer:** the account is gone, but the Unix group `webteam` and the folder
`/home/paul` are still there. Rudder does not delete someone's files for you.

## 🧹 Clean-up

In the interface, delete the rule `Web accounts`, then your three directives.
Do not delete the groups `Serveurs web` and `Serveurs de sauvegarde`.

**Question:** why start with the rule and the directives, before cleaning the
machine?

**Answer:** as long as the rule exists, the agent puts the group `webteam` back
on every run.

On `web-01.lab`, remove what Rudder left behind:

```bash
sudo groupdel webteam
sudo rm -r /home/paul
```

Start one last run. The summary only counts Rudder's own directives:

```text
9 components verified in 4 directives
```

## 🎯 The challenge

A new colleague needs an account on the backup server, and nowhere else. The
brief details what is expected:

```bash
dsoxlab challenge rudder-gerer-des-utilisateurs
```
