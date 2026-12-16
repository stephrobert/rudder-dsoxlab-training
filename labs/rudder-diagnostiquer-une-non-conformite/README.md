# Find out why a rule is below 100%

A Rudder rule shows 87%. Which machine is at fault, which setting, and why? You
will always look for the answer in the same order:

| Step | Where to look | What you learn |
|---|---|---|
| 1 | the rule or the machine, in the interface | **where** the problem is |
| 2 | the run, on the machine | **why** it is there |

A rate of 100% also calls for caution. It can come from a machine that no longer
answers, or from a rule that checks too few things.

Related page (in French): [Conformité Rudder : lire un taux et trouver l'écart](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/compliance/).
Keep it open: it explains the words and colours of the interface.

## 🔧 Before you start

If you follow this course in the training workspace (TUI), the lab is already
started. Otherwise, start it:

```bash
dsoxlab run rudder-diagnostiquer-une-non-conformite
```

You are connected to `rudder.lab`. The web interface opens at
`https://10.10.150.11/rudder`, with the `admin` account and the
`Admin-Rudder-Lab` password.

The Rudder group `Serveurs web` (web servers) contains `web-01.lab` and
`web-02.lab`. Open a terminal on each of the two machines:

```bash
ssh web-01.lab
```

In the interface, the rule `Outils du portail` (portal tools) and its three
directives are for the challenge. The rule is disabled: leave it alone during the
course.

After each change in the interface, wait about ten seconds before you start a
run. If the run does not show the change, start it again a little later.

## 🔍 Exercise 1: predict a rate

In **Configurations**, then **Directives**, create two directives.

The first one is named `accueil web` (web welcome), with the **File content**
technique:

| Field | Value |
|---|---|
| Full path of the file to manage | `/etc/accueil-web.txt` |
| Replace content | to be ticked |
| Content of the file | `Bienvenue` |

The second one is named `outil web` (web tool), with the **Packages** technique:

| Field | Value |
|---|---|
| Package name (or path) | `ncdu` |
| Package state | Present |
| Package version | This specific version: |
| Specific package version | `9.9` |

Then create the rule `Socle web` (web baseline). It applies these two directives
to the group `Serveurs web`.

Version 9.9 of `ncdu` does not exist: Rudder will not be able to install it.

**Prediction:** on each machine, `accueil web` has six components and `outil web`
has two. Only one component will be in error. Which rate will the rule show?
Write down your calculation, then start a run on both machines:

```bash
sudo rudder agent update
sudo rudder agent run
```

The first command downloads the latest policies, the second one applies them. In the
rest of this course, "start a run" means: run these two commands.

**Answer:** 7 components out of 8 are good, which is 87.5%. The **Rules** page
shows a turquoise part of 87% and a red part of 12%, without the decimals.

## 🧭 Exercise 2: start from the machine

A colleague only tells you: "`web-01.lab` is not at 100%".

**Your turn:** without opening the page of the rule, find the directive and the
component in error. Which page do you go through?

**Answer:** **Node management**, **Nodes**, `web-01.lab`, then the **Compliance**
tab. Unfold `Socle web`, `outil web`, then **Package**. The `ncdu` line shows the
**Error** status and this message:

```text
If you tried to install a virtual package, please use in place the concrete package you want to install.
Presence of package ncdu in version 9.9  could not be repaired
```

**Question:** the first sentence is about a "virtual package". Is it the cause of
the error?

**Answer:** no. It is advice that Rudder shows when an installation fails. The
second sentence says what failed, but not yet why.

## 🚨 Exercise 3: read the cause and fix it

On `web-01.lab`, start another run and also read the lines placed **before** the
table.

**Question:** which line gives the cause?

**Answer:**

```text
E: Version '9.9' for 'ncdu' was not found
```

This message comes from `apt`. The interface does not show it: you have to start
a run on the machine to see it.

Now ask `apt` which version it offers:

```bash
apt-cache policy ncdu
```

**Your turn:** in the directive `outil web`, which field must change to accept the
version that `apt` offers, today and after an update?

**Answer:** **Package version**, to be set to **Any version**.

Save, then start a run on both machines. The package line becomes `repaired`:

```text
E| repaired  packageManagement  Package  ncdu  Presence of package ncdu in any version  was repaired
```

The rule `Socle web` is at 100%.

## 🔇 Exercise 4: 100%, but one machine no longer answers

On `rudder.lab`, run this script without reading it:

```bash
~/exercice-4.sh
```

It has changed the state of one agent. Look at the **Rules** page: `Socle web` is
still at 100%.

**Your turn:** which machine has stopped working? Ask each agent with this
command:

```bash
sudo rudder agent health
```

**Answer:** `web-01.lab` answers `OK`. `web-02.lab` answers
`Rudder agent disabled`.

**Question:** why is the rule still at 100%?

**Answer:** Rudder shows the last report it received, and the one from
`web-02.lab` was good. It waits about ten minutes before it treats the machine as
silent.

**Prediction:** if you do nothing, which rate will the rule show in ten minutes?

**Answer:** 50%. The 8 components of `web-02.lab` will become **No report**, and
only the 8 components of `web-01.lab` will still be good.

Do not wait. The message from `web-02.lab` gives the command that fixes it. Run it
with `sudo`, then start a run and check with `sudo rudder agent health`.

An agent can go silent for other reasons than being disabled. The lesson about agents
gives the order of the checks, with one command for each (in French):
[Que faire quand un agent ne remonte rien ?](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/agents/#que-faire-quand-un-agent-ne-remonte-rien-).
Read this section before you start the challenge.

## 👯 Exercise 5: a rule without results, machines at 100%

On `rudder.lab`, run this second script:

```bash
~/exercice-5.sh
```

It creates a rule named `Web accueil`. Wait a few seconds, then start a run on
both machines.

On the **Rules** page, the bar of `Web accueil` is grey. It shows "100%", but this
is the share of **No report**: the rule has received no result, its rate is 0%.
Yet both machines are at 100%.

**What is wrong?** Compare the directives and the groups of the rules
`Web accueil` and `Socle web`.

**Answer:** both rules apply `accueil web` to the same group. The agent handles
this directive only once, and Rudder stores the result in only one of the two
rules, here `Socle web`.

**Question:** which of the two rules should you delete?

**Answer:** `Web accueil`, which adds nothing. Delete the rule, but keep the
directive `accueil web`: `Socle web` uses it.

## 📏 Exercise 6: a rule at 100% that does not check everything

`Socle web` is at 100% again. Your team also wants each web server to have a file
`/etc/limites-web.conf`, with this line:

```text
connexions = 200
```

**Question:** does this file exist on `web-01.lab`? Did the rule tell you?

**Answer:** it does not exist, and the rule says nothing about it. A rule only
measures what you asked for.

**Your turn:** add this requirement to `Socle web`, with a directive named
`limites web` (web limits). It must report the gap without creating the file.
Which setting do you choose?

**Answer:** **Policy mode** on **Audit**, in the **Information** tab of the
directive.

**Prediction:** the new directive has six components, and one of them shows a gap.
What will the rate of the rule be after a run on both machines?

**Answer:** 13 components out of 14 are good, which is 92.86%.

**Question:** the rate went down. Are the machines in a worse state than before?

**Answer:** no, nothing has changed on them. The rule asks for more, and it shows
something that was already missing.

Switch `limites web` to **Enforce**, then start a run on both machines: the file
is created and the rule goes back to 100%.

## 🧩 Exercise 7: keep one machine apart

`web-02.lab` is under maintenance. Its file `/etc/accueil-web.txt` must contain
`Maintenance en cours` (maintenance in progress) for a few weeks.

Here is what you must obtain:

- on `web-02.lab`, Rudder no longer replaces this message;
- on `web-01.lab`, Rudder keeps fixing this file;
- `outil web` and `limites web` are still checked on both machines;
- a note, on the page of `web-02.lab`, explains the exception.

**Question:** why not simply exclude `web-02.lab` from `Socle web`?

**Answer:** an exclusion applies to the whole rule. `outil web` and `limites web`
would no longer be checked on this machine either.

**Question:** what happens if you write the message in the file before you touch
Rudder?

**Answer:** the next run replaces it with `Bienvenue`. First switch `accueil web`
to **Audit**, while you prepare the exception.

**Your turn:** write down the sequence of actions, then do them. Three pointers:

- a directive alone in its rule can have its own exclusions;
- in the **Groups** tab of a rule, the red **+** excludes a group. You then have
  to click **Confirm**, then **Save**, then **Update**;
- the note goes in the **Documentation** field of the machine page. It is limited
  to 255 characters and is saved with the tick.

**Answer:** here is an order that never loses the message.

1. Switch `accueil web` to **Audit** and start a run on `web-02.lab`.
2. On `web-02.lab`, write `Maintenance en cours` in the file.
3. Remove `accueil web` from `Socle web`, then put it alone in a new rule,
   `Accueil`, on the group `Serveurs web`.
4. Create a group `Exceptions accueil` that only contains `web-02.lab`, and
   exclude it from the rule `Accueil`.
5. Start a run on both machines: both rules are at 100%.
6. Switch `accueil web` back to **Enforce**.
7. Write the note: the reason, who decided, and the date on which to review the
   exception.

To check, replace the content of the file with `essai` on `web-01.lab`, then start
a run on both machines and display the file:

```bash
cat /etc/accueil-web.txt
```

`web-01.lab` shows `Bienvenue`, and `web-02.lab` keeps `Maintenance en cours`.

**Question:** both rules are at 100%. What still reminds you that `web-02.lab` is
different?

**Answer:** the excluded group and your note. The rate no longer shows anything.

## 🧹 Cleanup

In the interface:

1. delete the rules `Socle web` and `Accueil`, and `Web accueil` if it is still
   there;
2. delete the directives `accueil web`, `outil web` and `limites web`;
3. delete the group `Exceptions accueil`;
4. clear the note on the page of `web-02.lab`.

Keep the group `Serveurs web`, the rule `Outils du portail` and its three
directives: the challenge needs them.

On each agent, check that the agent is active, then start a run:

```bash
sudo rudder agent health
sudo rudder agent update
sudo rudder agent run
```

The first one answers `OK`. The summary of the run says
`9 components verified in 4 directives`: your directives are gone. Then remove
what Rudder had installed:

```bash
sudo rm /etc/accueil-web.txt /etc/limites-web.conf
sudo apt purge ncdu
```

From your own computer, check that the challenge has not been started:

```bash
dsoxlab check rudder-diagnostiquer-une-non-conformite
```

The score is 0.

## 🎯 The challenge

Two faults bring the same rule down, and they do not have the same cause. The
instructions describe what is expected:

```bash
dsoxlab challenge rudder-diagnostiquer-une-non-conformite
```
