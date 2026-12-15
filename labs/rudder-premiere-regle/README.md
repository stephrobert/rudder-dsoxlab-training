# Apply a first Rudder rule

In Rudder, you describe a desired state. On every run, the agent compares
that state with what it knows about the machine, and fixes the gap it finds.
The description goes through four objects:

- a **technique**: a capability shipped with Rudder, for example "manage a
  package";
- a **directive**: a technique filled in with your values;
- a **group**: the target machines;
- a **rule**: it links directives to groups.

The lesson showed you where these objects live in the interface. Here you
create them from the expected values, to deploy the `tinyproxy` package. You
then troubleshoot a deployment that fails, and have Rudder remove the
package.

Related page: [Rudder concepts](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/concepts/).
Keep it open: if you cannot find a button, it shows the way.

## 🔧 Before you start

If you follow this course in the training workspace (TUI), the lab is
already started. Otherwise, start it:

```bash
dsoxlab run rudder-premiere-regle
```

You are connected to `rudder.lab`, the Rudder server. The two machines
`web-01.lab` and `web-02.lab` run an agent accepted by the server. Your
account has `sudo` rights on all three machines.

The web interface opens in your browser at `https://10.10.150.11/rudder`,
with the `admin` account and the `Admin-Rudder-Lab` password.

From `rudder.lab`, move to the course machine:

```bash
ssh web-02.lab
```

Stay there until the course asks you to move.

## 📝 Exercise 1: create the directive

First, record the starting state. On `web-02.lab`, run the agent:

```bash
sudo rudder agent run
```

Note two values:

- the configuration identifier, between brackets on the
  `Start execution with config [...]` line;
- the number of directives, in the summary:

```text
9 components verified in 4 directives
```

Now create a directive from the **Packages** technique. Copy these values
exactly as they are:

| Field | Value |
|---|---|
| Name | `tinyproxy` |
| Package name (or path) | `tinyproxi` |
| Package state | Present |
| Package version | Any version |

The **Name** field already holds `Packages`: replace it.

**Prediction:** the directive is saved. What will change in the next run of
`web-02.lab`? Run it and compare with your two values.

**Answer:** nothing. The identifier is the same, and the summary still
counts 4 directives. Those are the ones Rudder applies to the machine by
default. No rule sends yours to it.

## 🔗 Exercise 2: create the rule

The rule will target the **All Linux Nodes** group. Before using it, open
**Node management**, then **Groups**, and count its machines.

**Question:** on how many machines will the package be installed?

**Answer:** three. The group holds `web-01.lab`, `web-02.lab`, and also
`rudder.lab`: the server has its own agent. Always read the list of machines
in a group before applying a rule to it.

Create the rule:

| Item | Value |
|---|---|
| Name | `Proxy tinyproxy` |
| Directive | `tinyproxy` |
| Included group | All Linux Nodes |

It is active as soon as it is created.

## 🚨 Exercise 3: find out why the package does not install

Run the agent on `web-02.lab`, then look for the package:

```bash
dpkg -l tinyproxy
```

If the run shows no `packageManagement` line, the server has not finished
preparing the new policies. Run the agent again a few seconds later.

The package is not there. Read the output of the run again, from the first
line. **What is wrong?**

**Answer:** the package manager does not know that name. The message is
above the table:

```text
E: Unable to locate package tinyproxi
```

In the table, the package line is in `error`. The `Key` column holds the
requested name:

```text
E| error         packageManagement         Package                   tinyproxi          If you tried to install a virtual package, please use in place the concrete package you want to install.
```

The directive asks for `tinyproxi`, with an `i`. The name of the directive
is right, but Rudder does not use it to choose the package.

Now look at the same failure on the server side. In **Configurations**, then
**Rules**, open `Proxy tinyproxy` and its **Compliance** tab. Expand the
directive.

**Question:** nothing is installed. Why can compliance show 50%, and not 0?

**Answer:** the directive has two checks. **Package** is red.
**Post-modification script** is green: you asked for no script, so nothing
is at fault. To read a partial compliance, expand the directive instead of
relying on the percentage alone.

Fix the directive, then run the agent again on `web-02.lab`. The line
becomes:

```text
E| repaired      packageManagement         Package                   tinyproxy          Presence of package tinyproxy in any version  was repaired
```

Do you already read `compliant`? The agent also runs by itself, every
5 minutes. That automatic run came before yours, and it installed the
package.

Check on the machine, with `dpkg` then `systemctl`, that the package is
installed (`ii`) and its service is active.

The other two machines must report in turn. Go back to `rudder.lab`:

```bash
exit
```

Run the agent there. Then move to `web-01.lab`:

```bash
ssh web-01.lab
```

Run the agent, come back with `exit`, then return to `web-02.lab`:

```bash
ssh web-02.lab
```

Reload the rule's **Compliance** tab until you read 100%.

**Prediction:** what will the `packageManagement` line say if you run the
agent again on `web-02.lab`? Check.

**Answer:** `compliant`, with `was correct`. The agent has nothing left to
fix.

## ⏸️ Exercise 4: disable the rule

Disable `Proxy tinyproxy` from its **Actions** menu. Then remove the package
by hand on `web-02.lab`:

```bash
sudo apt purge -y tinyproxy
```

**Prediction:** will the next run reinstall `tinyproxy`? And is the package
still on `web-01.lab`? Run the agent.

**Answer:** the run reinstalls nothing. It is back to 4 directives, with no
`packageManagement` line: a disabled rule is no longer sent to the machines.
If the line is still there, run the agent again a few seconds later.

On `web-01.lab`, the package is still installed. Disabling a rule stops the
checks, without uninstalling anything.

Now look at the rule list, **Status** and **Compliance** columns.

**Question:** the bar of `Proxy tinyproxy` shows `100%`. Is the rule
respected?

**Answer:** there is no way to tell. The bar is grey, and the status is
`Disabled`. A disabled rule no longer checks anything: this 100% measures no
compliance.

## 🧩 Exercise 5: enable the rule again

Enable the rule again, from the same menu. On `web-02.lab`, run the agent
until the `packageManagement` line is back, then compare it with
`dpkg -l tinyproxy`.

The run and the machine contradict each other:

```text
E| compliant     packageManagement         Package                   tinyproxy          Presence of package tinyproxy in any version  was correct
```

```text
dpkg-query: no packages found matching tinyproxy
```

**Question:** who removed the package? Did the agent have a way to know?

**Answer:** you did, with `apt`, without going through Rudder. The agent
does not read the list of packages on every run: it remembers it for
60 minutes. As far as it knows, `tinyproxy` is still installed. If your run
already shows `repaired`, that delay has passed.

One command, seen in the previous lab, makes the agent forget everything it
kept. Find it and run it on `web-02.lab`, then run the agent again.

**Answer:** `sudo rudder agent reset`. The next run shows `repaired`, and
`dpkg -l tinyproxy` lists the package again.

Use this command on the agent concerned, never on `rudder.lab`: the server
would refuse the agents' reports for a few minutes.

## 🗑️ Exercise 6: have Rudder remove the package

The proxy is no longer needed. You saw that disabling the rule removes
nothing, and that `apt purge` only handles one machine. Have Rudder remove
`tinyproxy` from all three machines, without typing `apt`. The rule stays
active.

Find which setting of the directive to change, then run the agent on
`web-02.lab`.

**Answer:** the **Package state** field, from **Present** to **Absent**. The
run shows:

```text
E| repaired      packageManagement         Package                   tinyproxy          Absence of package tinyproxy in any version  was repaired
```

Look at the beginning of the `dpkg -l tinyproxy` line.

**Question:** it showed `ii`, it now shows `rc`. Is the package gone?

**Answer:** yes. `rc` means that the package is uninstalled and that its
configuration files remain. Rudder removed the package without purging its
configuration.

Do the same on the other two machines. From `web-02.lab`, go back to
`rudder.lab` with `exit` and run the agent. Then move to `web-01.lab` and
run it there too:

```bash
ssh web-01.lab
```

## 🧹 Cleanup

The package is gone from all three machines. The objects remain to be
deleted, in this order:

1. the `Proxy tinyproxy` rule: **Actions** menu, then **Delete**;
2. the `tinyproxy` directive: open it in **Configurations**, then
   **Directives**, and click **Delete**, at the top right.

Check the result. You are on `web-01.lab`: run the agent. It must show
4 directives, with no `packageManagement` line. Otherwise, run it again a
few seconds later.

Go back to `rudder.lab`:

```bash
exit
```

This is where the challenge starts: stay there.

## 🎯 The challenge

Both web servers need a Redis cache, deployed by Rudder and not by hand. The
statement details what is expected:

```bash
dsoxlab challenge rudder-premiere-regle
```
