# Deploy a configuration file whose value changes from one machine to the next

Two nginx servers need the same configuration file, except for one word: the
name of the team that looks after the machine. You could write two files. With
twenty servers, you would need twenty.

Rudder lets you write the file once. Each machine puts its own value in it, read
from a **property** of its node. You will do it with two techniques:

| Technique | Where the text of the file is |
|---|---|
| **File content** | in the directive |
| **File content (from remote template)** | in a **template**, a file with blanks stored on the Rudder server |

Related page: [Deploy configuration files and templates](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/fichiers-modeles/).
Keep it open: it shows the two ways to write a property.

## 🔧 Before you start

If you follow this course in the training workspace (TUI), the lab is already
started. Otherwise, start it:

```bash
dsoxlab run rudder-deployer-un-fichier-modele
```

You are connected to `rudder.lab`. The web interface opens at
`https://10.10.150.11/rudder`, with the account `admin` and the password
`Admin-Rudder-Lab`.

nginx already runs on `web-01.lab` and `web-02.lab`. The Rudder group
`Serveurs nginx` (nginx servers) contains these two machines.

You will add a small page to nginx, on port 8080, that gives the name of the
team. In **Nodes**, open `web-01.lab`, then `web-02.lab`, and read the
**Properties** tab.

**Question:** what is the value of the property `equipe` (team) on each machine?

**Answer:** `stock` on `web-01.lab`, `paiement` (payment) on `web-02.lab`. The
other property, `datacenter`, is for the challenge.

## 📄 Exercise 1: write the same file everywhere

In **Configurations**, then **Directives**, the technique **File content** is
under **Distributing files**. Create a directive named `team file`. In the
**Parameters** tab, fill in these fields:

| Field | Value |
|---|---|
| Full path of the file to manage | `/etc/nginx/conf.d/equipe.conf` |
| Replace content | to be ticked |
| Content of the file | the text below |

```nginx
server {
    listen 8080;
    return 200 "equipe stock\n";
}
```

The box **Replace content** is not ticked at first. Without it, Rudder adds your
text at the end of a file that already exists, instead of replacing it.

Save. Then create the rule `Team page`: it applies `team file` to the group
`Serveurs nginx`.

Connect to `web-01.lab`, start a run, then ask for the page:

```bash
ssh web-01.lab
sudo rudder agent run
curl http://localhost:8080
```

The run says that the file is written, but the page does not answer:

```text
E| repaired  checkGenericFileContent  File  The file /etc/nginx/conf.d/equipe.conf was successfully updated
```

```text
curl: (7) Failed to connect to localhost port 8080
```

**Question:** the file is there. What is missing, and which command fixes it?

**Answer:** nginx reads its configuration when it starts. It does not know yet
that the file exists. Restart it:

```bash
sudo systemctl restart nginx
```

`curl` now answers `equipe stock`. Do the same on `web-02.lab`: a run, then the
restart of nginx.

**Question:** what does `web-02.lab` answer, and why is it wrong?

**Answer:** `equipe stock` too. This machine belongs to the team `paiement`, but
the directive contains a fixed text.

## 🧩 Exercise 2: turn the file into a template

Go back to `rudder.lab` with `exit`. The beginning of a template is waiting for
you:

```bash
cat ~/modeles/equipe.conf
```

Templates are stored in a directory of the Rudder server. Copy the file to its
place, then open it:

```bash
sudo cp ~/modeles/equipe.conf /var/rudder/configuration-repository/shared-files/
sudo nano /var/rudder/configuration-repository/shared-files/equipe.conf
```

**Your turn:** replace `A_COMPLETER` (to be completed) with the property
`equipe` of the node. The related page gives the form to use in a template.

**Answer:** three braces on each side, and the name of the property at the end:

```nginx
    return 200 "equipe {{{vars.node.properties.equipe}}}\n";
```

In the interface, create a directive named `team template`, with the technique
**File content (from remote template)**, under **Distributing files**:

| Field | Value |
|---|---|
| Template source | **From a File**, already chosen |
| Relative template file path | ? |
| Destination file full path | ? |

The first path starts from the directory of the templates. The second one is the
path of the file on the agents.

**Answer:** `equipe.conf`, then `/etc/nginx/conf.d/equipe.conf`.

Save. In the rule `Team page`, remove `team file` and put `team template` in its
place. Keep the directive `team file`: you will use it again in exercise 7.

**Question:** why not leave both directives in the rule?

**Answer:** they write the same file. On each run, one would erase the work of
the other.

## 🔮 Exercise 3: compare the two agents

**Prediction:** after a run on each agent, what will
`/etc/nginx/conf.d/equipe.conf` contain on `web-01.lab`? And on `web-02.lab`?
Write the two `return` lines before you check.

On each agent, start a run, then display the file and the page:

```bash
sudo rudder agent run
sudo cat /etc/nginx/conf.d/equipe.conf
curl http://localhost:8080
```

**Answer:** the file contains `equipe stock` on `web-01.lab` and
`equipe paiement` on `web-02.lab`. A single template gave two different files.

**Question:** on `web-02.lab`, the file says `paiement`, but the page still
answers `equipe stock`. Why?

**Answer:** for the same reason as in exercise 1. nginx has not read its file
again. Do not restart it: Rudder will take care of it.

## 🔁 Exercise 4: restart nginx when the file changes

Open the directive `team template` and look, at the bottom of the
**Parameters** tab, for the field that starts a command on the agent. Put the
command that restarts nginx in it, then save.

**Answer:** the field **Command(s) to run after any modification made on the
destination file**, with `systemctl restart nginx`.

On `web-02.lab`, start a run, then `curl http://localhost:8080`.

**Question:** the page still answers `equipe stock`. Read the name of the field
again. Why did the command not start?

**Answer:** it only starts when the run changes the file. Here, the file was
already right before the run.

So a real change is needed. On `rudder.lab`, open the template with `sudo nano`
and replace `equipe` with `serveur de l equipe` (server of the team) at the
beginning of the text of the page. Do not touch the property. Start a run on each
agent, without going through the interface:

```text
E| repaired  fileTemplate  Load Template from a file  The copy of the file … was repaired
E| repaired  fileTemplate  Expand template            The expansion of the template … was repaired
E| repaired  fileTemplate  Posthook                   The command systemctl restart nginx from postHook execution  was repaired
```

The page answers `serveur de l equipe stock` on `web-01.lab`, and
`serveur de l equipe paiement` on `web-02.lab`.

**Prediction:** you start a second run right away. Is nginx restarted once more?
Write down its start time before and after the run:

```bash
systemctl status nginx
```

**Answer:** no. The file has not changed, the `Posthook` line is gone from the
run, and the start time stays the same.

## ✍️ Exercise 5: edit the file by hand

On `web-01.lab`, keep a copy of the file, then replace `stock` with `compta`:

```bash
sudo cp /etc/nginx/conf.d/equipe.conf /tmp/avant.conf
sudo nano /etc/nginx/conf.d/equipe.conf
sudo diff /tmp/avant.conf /etc/nginx/conf.d/equipe.conf
```

`diff` shows the line that changed.

**Prediction:** you start a run. What will the same `diff` command show next?
Will nginx be restarted?

```bash
sudo rudder agent run
sudo diff /tmp/avant.conf /etc/nginx/conf.d/equipe.conf
```

**Answer:** `diff` no longer displays anything: Rudder restored the file. The
`Posthook` line is back, because the run changed the file.

**Question:** is your version gone for good? Look in this directory:

```bash
sudo ls /var/rudder/modified-files
```

**Answer:** no. The agent keeps a copy of the file it has just replaced. Its
name starts with `_etc_nginx_conf_d_equipe_conf`.

Delete your copy with `sudo rm /tmp/avant.conf`.

## 🚨 Exercise 6: find out why the template is refused

A colleague has prepared a new version of the template. On `rudder.lab`, put
their file in place of yours:

```bash
sudo cp ~/modeles/equipe-v2.conf /var/rudder/configuration-repository/shared-files/equipe.conf
```

Start a run on both agents. Two lines are in error:

```text
E| error  fileTemplate  Expand template  The expansion of the template /var/rudder/tmp/templates/equipe.conf in /etc/nginx/conf.d/equipe.conf could not be repaired
E| error  fileTemplate  Put permissions  The application of the rights 700 on the file /etc/nginx/conf.d/equipe.conf, owner=root  group=root could not be repaired
```

**Question:** what does the page answer on each agent? What happened to the
file?

**Answer:** the page answers as before. Rudder could not fill in the template:
it left the old file in place.

**What is wrong?** The message does not give the cause. Display the template on
`rudder.lab`, and compare it with the **Properties** tab of an agent:

```bash
sudo cat /var/rudder/configuration-repository/shared-files/equipe.conf
```

**Answer:** the template asks for the property `equipes`, with an `s`. On the
agents, it is called `equipe`.

Fix the template with `sudo nano`, then start a run on each agent. The page
answers `page de l equipe stock` on `web-01.lab`, and `page de l equipe paiement`
on `web-02.lab`.

## 🕳️ Exercise 7: remove the property from a single machine

A property can also be written in **File content**, without a template. Open the
directive `team file` and replace `stock` with the property. It is not written
the same way as in a template: find the form in the related page.

**Answer:**

```nginx
    return 200 "equipe ${node.properties[equipe]}\n";
```

Save. In the rule `Team page`, put `team file` back in place of `team template`.
Start a run on each agent and display the file: it contains the right team on
both machines. This directive does not restart nginx, so look at the file and
not at the page.

Now make these two changes in the interface:

1. In **Nodes**, open `web-02.lab`, **Properties** tab, and delete the property
   `equipe`.
2. In the directive `team file`, replace `"equipe` with `"contact equipe`, then
   save.

**Prediction:** `web-01.lab` still has its property. After a run on each agent,
which machines will have the new text?

Check, then look at the compliance of the rule `Team page`.

**Answer:** neither of them. The runs are `compliant`, the rule shows 100 %, and
yet `web-01.lab` keeps the old text too.

**Where is the problem?** Neither the runs nor the rule show it. In the
interface, open the **Status** menu, at the top of the page, then **Details**.

**Answer:** the menu displays `Error during policy update`. The details name the
directive, the property and the machine:

```text
When processing directive 'team file';
Unexpected: Missing property '${node.properties[equipe]}' on node 'web-02.lab'
```

The server prepares the instructions of all the machines at the same time. A
value is missing for `web-02.lab`: it stops, and nobody receives anything new.
The agents go on with their old instructions, and they follow them. This is why
the rule shows 100 %.

Give `web-02.lab` its property `equipe` back, with the value `paiement`.

**Question:** do you have to click **Regenerate all policies**? Look at the
**Status** menu before you answer.

**Answer:** no. The menu already displays `Policies updated`: the server started
again on its own. Start a run on each agent, both files now have the new text.

**Question:** compare with exercise 6. When a value is missing, what happens in
each case?

| Technique | Who is affected | Where to see it |
|---|---|---|
| **File content (from remote template)** | ? | ? |
| **File content** | ? | ? |

**Answer:** with a template, only the machine whose value is missing is in
error, and its run shows it. With **File content**, all the machines wait, and
only the **Status** menu shows it.

## 🧹 Clean-up

In the interface, delete the rule `Team page`, then the directives `team file`
and `team template`. Do not delete the group `Serveurs nginx`, nor the
properties of the agents.

**Question:** will the file `equipe.conf` disappear from the agents on the next
run?

**Answer:** no. Rudder stops taking care of the file, but it does not delete it.

On each agent, start a run, then remove the file and restart nginx:

```bash
sudo rudder agent run
sudo rm /etc/nginx/conf.d/equipe.conf
sudo systemctl restart nginx
```

The summary of the run only counts Rudder's own directives:

```text
9 components verified in 4 directives
```

On `rudder.lab`, remove the template:

```bash
sudo rm /var/rudder/configuration-repository/shared-files/equipe.conf
```

## 🎯 The challenge

Each nginx server must announce the datacenter where it stands. The instructions
give the details of what is expected:

```bash
dsoxlab challenge rudder-deployer-un-fichier-modele
```
