# Apply a first Rudder rule

In Rudder, you do not configure a machine by hand. You describe a desired
state, and the agent on each machine checks and fixes it on every run. That
description goes through three objects:

- a **technique**: a capability shipped with Rudder, for example "manage a
  package";
- a **directive**: a technique filled in with your values, for example
  "the `tinyproxy` package must be present";
- a **rule**: it links directives to groups of machines. Without a rule, a
  directive applies nowhere.

The course deploys the `tinyproxy` package to the fleet, then triggers two
traps you meet in operations. The challenge will ask you to deploy another
package on your own.

Related page: [Rudder concepts](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/concepts/).

## 🔧 Before you start

If you follow this course in the training workspace (TUI), the lab is
already started. Otherwise, start it:

```bash
dsoxlab run rudder-premiere-regle
```

You are connected to `rudder.lab`, the Rudder server. The two machines
`web-01.lab` and `web-02.lab` run an agent accepted by the server. Your
account has `sudo` rights on all three machines. The server holds no rule
of yours yet.

The web interface opens in your browser at `https://10.10.150.11/rudder`,
with the `admin` account and the `Admin-Rudder-Lab` password.

The course works mostly on `web-02.lab`. To get there from `rudder.lab`:

```bash
ssh web-02.lab
```

To go back to `rudder.lab`, type `exit`.

## 🔎 Exercise 1: find the technique

In the interface, open **Configurations**, then **Directives**. The left
column sorts techniques into categories.

Look for the technique that installs a package. Which category is it in?

**Answer:** it is called **Packages**, in the **Application management**
category.

Not every technique sits where you expect it. Where is the one that
manages a service (started, enabled at boot)?

**Answer:** it is called **Services**, under **System settings**, then
**Process**. When a technique is not in the category that seems logical,
the search field at the top of the tree saves time.

## 📝 Exercise 2: a directive on its own

Click **Packages**, then **Create with latest version**. The form opens
with this message:

```text
You are creating a new Directive. You must set its parameters before saving.
```

Fill it in:

1. **Information** tab, **Name** field: it already holds `Packages`,
   replace it with `tinyproxy`;
2. **Parameters** tab, **Package #1** block: in
   **Package name (or path)**, type `tinyproxy`;
3. leave **Package state** on **Present** and the version on
   **Any version**.

Save. Rudder asks for confirmation (**Create a Directive**): click
**Create**.

Before running the agent, note on `web-02.lab` the identifier of the
current configuration. It is the value between brackets on this line:

```bash
sudo rudder agent run
```

```text
Start execution with config [<identifier>]
```

**Prediction:** the directive now exists. What will the next run of
`web-02.lab` do? Run it, then look for the package with `dpkg -l`.

**Answer:** nothing. The configuration identifier has not changed, and the
summary still counts the same number of directives:

```text
9 components verified in 4 directives
```

There is no `packageManagement` line, and `dpkg -l tinyproxy` answers:

```text
dpkg-query: no packages found matching tinyproxy
```

Those 4 directives are the ones Rudder applies to every machine by default.
Yours is not among them: no rule sends it to any machine.

## 🔗 Exercise 3: the rule

Open **Configurations**, then **Rules**, and click **Create**.

1. **Information** tab: name the rule `Proxy tinyproxy`;
2. **Directives** tab: click the name of the `tinyproxy` directive to add
   it;
3. **Groups** tab: find the **All Linux Nodes** group and click its
   **green +**. It moves to the list
   **Apply to Nodes in any of these Groups**.

The **red +** next to it does the opposite: it excludes a group. Leave it
alone here.

The Information tab has no "enabled" box: a new rule is active as soon as
it is created. Save, then confirm with **Create**.

**Prediction:** on `web-02.lab`, what state will the `packageManagement`
line show on the next run? Run it.

**Answer:** `repaired`. The agent found the package missing and installed
it:

```text
E| repaired      packageManagement         Package                   tinyproxy          Presence of package tinyproxy in any version  was repaired
```

The summary now counts one more directive:

```text
11 components verified in 5 directives
```

Check on the machine with `dpkg -l tinyproxy` and `systemctl is-active`.
The package is installed (`ii`), and its service already runs: Debian
starts a package's service as soon as it is installed.

**Question:** does the **All Linux Nodes** group hold only `web-01.lab`
and `web-02.lab`? Open **Node management**, then **Groups**, and look at
that group.

**Answer:** no, it also holds `rudder.lab`. The server has its own agent,
and it will install `tinyproxy` too. Check it on `rudder.lab` with
`sudo rudder agent run`, then `dpkg -l tinyproxy`. Before applying a rule
to a group, read its list of machines.

## ✅ Exercise 4: the next run

**Prediction:** run the agent again on `web-02.lab`. What state does the
`packageManagement` line take?

**Answer:** `compliant`. The package is already there, there is nothing to
do:

```text
E| compliant     packageManagement         Package                   tinyproxy          Presence of package tinyproxy in any version  was correct
```

This move from `repaired` to `compliant` is the heart of Rudder: the agent
fixes once, then only checks.

The `Update` line, however, stays `repaired` for a few minutes:

```text
E| repaired      Common                    Update                                       Policy or configuration library were updated
```

The agent reports that it received new policies. It goes back to
`compliant` after about 4 minutes, with nothing to do on your side.

In the rule list, the **Compliance** column of `Proxy tinyproxy` gives the
share of compliant checks on the group's machines. It only fills in as
reports arrive: a machine that has not run yet counts as having no report.

## 🩶 Exercise 5: the "100%" rule that does nothing

Disable the rule: open `Proxy tinyproxy`, **Actions** menu, then
**Disable**.

Go back to the rule list. The **Status** column shows `Disabled`, and a
grey `DISABLED` badge sits next to the name. Look at the **Compliance**
column.

**Question:** the bar shows `100%`. Is the rule compliant?

**Answer:** no. The bar is **grey**, not green. A disabled rule no longer
checks anything, and the API says so plainly: compliance at 0, and 100% of
the checks without a report. Never read a "100%" bar without its colour and
the Status column.

On `web-02.lab`, remove the package by hand:

```bash
sudo apt purge -y tinyproxy
```

**Prediction:** the rule still exists. Will the next run reinstall the
package? Run it.

**Answer:** no. The summary is back to `9 components verified in
4 directives`, with no `packageManagement` line. A disabled rule is no
longer sent to the machines.

The package stays installed on `web-01.lab` and `rudder.lab`, though:
disabling a rule undoes nothing. Rudder stops checking, it does not
uninstall.

## 🧩 Exercise 6: the re-enabled rule that does not repair

Enable the rule again: **Actions** menu, then **Enable**. The Status column
goes back to `In application`.

**Prediction:** `tinyproxy` is missing from `web-02.lab`, and the rule
requires it. What does the next run say? Run it, then check with
`dpkg -l tinyproxy`.

**Answer:** the run claims everything is fine, and the package is missing:

```text
E| compliant     packageManagement         Package                   tinyproxy          Presence of package tinyproxy in any version  was correct
```

```text
dpkg-query: no packages found matching tinyproxy
```

The agent caches the list of installed packages, and only reads it again
every 60 minutes. That cache predates your `apt purge`: as far as the agent
knows, `tinyproxy` is still there. The trap only shows up when someone
changed the machine by hand, outside Rudder.

**Question:** which agent command resets its state? You met it in the
previous lab.

**Answer:**

```bash
sudo rudder agent reset
```

```text
ok: Rudder agent state has been reset.
```

Run the agent again. The package comes back:

```text
E| repaired      packageManagement         Package                   tinyproxy          Presence of package tinyproxy in any version  was repaired
```

Check with `dpkg -l tinyproxy` and `systemctl is-active tinyproxy`.

## 🧹 Cleanup

The challenge uses another package, and the course must leave nothing
behind:

1. delete the `Proxy tinyproxy` rule: **Actions** menu, then **Delete**;
2. on each of the three machines, remove the package:

   ```bash
   sudo apt purge -y tinyproxy
   ```

The `tinyproxy` directive can stay: without a rule, it applies nowhere, as
exercise 2 showed.

Finally, go back to `rudder.lab`:

```bash
exit
```

## 🎯 The challenge

Both web servers need a Redis cache, deployed by Rudder and not by hand.
The statement details what is expected:

```bash
dsoxlab challenge rudder-premiere-regle
```
