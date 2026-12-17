# Check a machine without changing it: Audit and Enforce

You want to apply a new rule to servers that are already in use. What will it
change on each of them? Rudder can answer before touching anything. It has two
modes:

| Mode | What the agent does when it finds a gap |
|---|---|
| **Audit** | it reports the gap and leaves the machine as it is |
| **Enforce** | it fixes the gap |

The mode is set in several places, and two settings can disagree. You will see
which one wins.

Related page (in French): [Audit et Enforce](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/audit-enforce/).
Keep it open: it explains where each setting is.

## 🔧 Before you start

If you follow this course in the training workspace (TUI), the lab is already
started. Otherwise, start it:

```bash
dsoxlab run rudder-auditer-sans-appliquer
```

You are connected to `rudder.lab`. The web interface opens at
`https://10.10.150.11/rudder`, with the `admin` account and the
`Admin-Rudder-Lab` password.

The Rudder group `Serveurs web` (web servers) contains `web-01.lab` and
`web-02.lab`. On both machines, a file limits how many files a program can open.
Connect to `web-01.lab` and read it:

```bash
ssh web-01.lab
cat /etc/security/limits.d/90-equipe.conf
```

**Answer:** `* soft nofile 4096`. The limit is the same on `web-02.lab`.

In the interface, the rule `Journaux du portail` and the directive
`rotation portail` are for the challenge. Leave them alone during the course.

## 🔍 Exercise 1: switch a directive to Audit

In **Configurations**, then **Directives**, create a directive named
`limites equipe` with the **File content** technique, under
**Distributing files**. Fill in the **Parameters** tab:

| Field | Value |
|---|---|
| Full path of the file to manage | `/etc/security/limits.d/90-equipe.conf` |
| Replace content | to be ticked |
| Content of the file | `* soft nofile 4096` |

**Your turn:** before you save, open the **Information** tab. Which setting makes
sure that this directive never changes the file?

**Answer:** **Policy mode**, to be set to **Audit**. It starts on
**Global mode (enforce)**: the directive then follows the general setting of the
server, and it fixes the file.

Save. Then create the rule `Limites equipe`, which applies `limites equipe` to
the group `Serveurs web`.

On `web-01.lab`, start a run:

```bash
sudo rudder agent run
```

Look for the line about the file:

```text
A| compliant     checkGenericFileContent   File                      /etc/security/lim| The file /etc/security/limits.d/90-equipe.conf was already in accordance with the policy
```

**Question:** the lines of the run start with `A` or with `E`. What does this
letter mean?

**Answer:** it is the mode that was applied, `A` for Audit and `E` for Enforce.
Rudder's own lines stay in `E`: only your directive is in Audit.

## ✍️ Exercise 2: edit the file by hand

Still on `web-01.lab`, replace `4096` with `512`:

```bash
sudo nano /etc/security/limits.d/90-equipe.conf
```

**Prediction:** you start a run. Which state will the line about the file show?
What will the file contain afterwards? Write down both answers, then check.

```bash
sudo rudder agent run
cat /etc/security/limits.d/90-equipe.conf
```

**Answer:** the state is `non-compliant`, and the file still contains `512`:

```text
A| non-compliant checkGenericFileContent   File                      /etc/security/lim| The file /etc/security/limits.d/90-equipe.conf could not be updated
```

**Question:** the message says `could not be updated`. Did the agent try to fix
the file?

**Answer:** no. In Audit, it compares and stops there. Trust the letter `A` and
the state `non-compliant`, not this sentence.

In the interface, open the rule `Limites equipe`, **Compliance** tab, then unfold
the directive and its **File** component. `web-01.lab` is listed there: the
server has received the gap.

## 🔁 Exercise 3: let a second run go by

**Prediction:** you start another run without changing anything. Will the gap
still be there? Start a run to check.

**Answer:** yes, with the same line. A directive in Audit reports the gap on
every run. It never makes it go away.

## 🎯 Exercise 4: fix a single machine

You now want to fix `web-01.lab`, and keep `web-02.lab` as a simple check. Both
machines receive the same directive.

A node has its own setting: in **Nodes**, open the machine, then the
**Settings** tab, **Policy mode** section.

**Your turn:** complete this table before you touch the interface.

| Setting | Value |
|---|---|
| Directive `limites equipe` | ? |
| Node `web-02.lab` | ? |
| Node `web-01.lab` | does not change |

**Answer:** **Enforce** for the directive, **Audit** for `web-02.lab`.

**Question:** which of the two settings must come first?

**Answer:** `web-02.lab`. If the directive switches to Enforce first, an
automatic run can fix `web-02.lab` before you have protected it.

Set `web-02.lab` and click the **Save changes** button of the **Policy mode**
section: the page has one per section. Then switch the directive to **Enforce** and save it. Wait a few seconds, then start a run on `web-01.lab` and
display the file:

```text
E| repaired      checkGenericFileContent   File                      /etc/security/lim| The file /etc/security/limits.d/90-equipe.conf was successfully updated
```

The file contains `4096` again. If the line says `compliant` instead of
`repaired`, an automatic run came before yours.

## 🔮 Exercise 5: two settings that disagree

On `web-02.lab`, the directive says Enforce and the node says Audit. Connect to
this machine and replace `4096` with `256` in the file:

```bash
ssh web-02.lab
sudo nano /etc/security/limits.d/90-equipe.conf
```

**Prediction:** which letter will the line about the file show on the next run?
What will the file contain? Start a run, then display the file to check.

**Answer:** the letter is `A`, the state `non-compliant`, and the file keeps
`256`. On this server, overrides are allowed: a node or a directive can
choose another mode than the global setting. When overrides are allowed,
Audit wins between a node and a directive.

**Question:** you could also have left the directive in Audit and set
`web-01.lab` to Enforce. Would the file have been fixed on that machine?

**Answer:** no, for the same reason. As long as overrides are allowed, one of
the two settings in Audit is enough to block the fix. When they are not, the
global setting applies everywhere: the page shows where that setting lives.

The trial is over, you can fix both machines. Set `web-02.lab` back to
**Global mode**, save, then start a run on that machine. The file is back to
`4096`.

## 🚨 Exercise 6: "my directive in Enforce fixes nothing"

On `rudder.lab`, this script changes a setting of the server. Start it without
reading what it contains:

```bash
~/exercice-6.sh
```

On `web-01.lab`, replace `4096` with `128` in the file, then start a run. The
file keeps `128`. Yet the directive `limites equipe` is still in Enforce.

**What is wrong?** Start with the line about the file in the run: which letter
does it show? Then look for the setting that can explain it.

**Answer:** the letter is `A`. The directive is in Enforce, so it is the node that
is in Audit. The page of `web-01.lab`, **Settings** tab, confirms it.

Fix this setting, then start a run: the line shows `E| repaired` and the file
contains `4096`.

**Question:** why not trust the mode shown on the page of the directive?

**Answer:** that page shows what you have set. Only the run shows what the machine
has applied.

## 🧹 Cleanup

In the interface:

1. delete the rule `Limites equipe`, then the directive `limites equipe`;
2. check that `web-01.lab` and `web-02.lab` are on **Global mode**, in their
   **Settings** tab.

Keep the group `Serveurs web`, the rule `Journaux du portail` and the directive
`rotation portail`: the challenge needs them.

On each agent, start a run, then display the file one last time.

It contains `* soft nofile 4096`, as at the start, and the run no longer mentions
it. From your own computer, check that the challenge has not been started:

```bash
dsoxlab check rudder-auditer-sans-appliquer
```

The score is 0.

## 🎯 The challenge

A rule that is ready must fix one server without touching the other. The
instructions describe what is expected:

```bash
dsoxlab challenge rudder-auditer-sans-appliquer
```
