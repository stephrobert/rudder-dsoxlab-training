# Enroll a Rudder agent and read its first run

This course brings `web-02.lab` into the fleet, step by step. You install
the agent, designate its server, send its inventory, then decide to accept
it after checking that it really is this machine. Then you read its first
run, and you learn how to remove a machine from the fleet cleanly.

The course works on `web-02.lab`. The challenge will ask you to enroll
`web-01.lab`, on your own.

Related page: [Rudder agents](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/agents/).

## 🔧 Before you start

If you follow this course in the training workspace (TUI), the lab is
already started. Otherwise, start it:

```bash
dsoxlab run rudder-enregistrer-un-agent
```

You are connected to `rudder.lab`, the Rudder server, ready to use. The
machines `web-01.lab` and `web-02.lab` have no agent. Your account has
`sudo` rights on the three machines. In the examples, this account is
called `ansible`.

From `rudder.lab`, move to the course machine:

```bash
ssh web-02.lab
```

On the first connection, SSH records the machine key and says so with a
line `Warning: Permanently added 'web-02.lab'`. This is expected. To go
back to `rudder.lab`, type `exit`: you leave `web-02.lab`, not the lab.

The web interface opens from your browser, at
`https://10.10.150.11/rudder`, with the account `admin` and the password
`Admin-Rudder-Lab`.

## 📦 Exercise 1: install the agent

The agent installs from the same repository as the server, with the same
key. You did these steps in the previous lab, on `rudder.lab`. Do them
again on `web-02.lab`.

What are the three steps, in order, before you can install a Rudder
package?

**Answer:** download the key into `/etc/apt/keyrings/` and compare its
fingerprint, write the repository line in `/etc/apt/sources.list.d/`, then
read the indexes again with `apt update`.

Type these commands yourself on `web-02.lab`. Nothing changes from the
previous lab: same key, same repository address, same Debian. `web-02.lab`
is a minimal Debian, as `rudder.lab` was: install `gnupg` first to get the
`gpg` command.

Check your work at each step:

- the fingerprint read by `gpg` is the same as in the previous lab:
  `7C16 9817 7904 212D D58C B4D1 9322 C330 474A 19E8`;
- `apt update` reads the new repository. Its output contains these two
  lines (the leading numbers may differ):

```text
Get:5 http://repository.rudder.io/apt/9.2.2 trixie InRelease [10.7 kB]
Get:6 http://repository.rudder.io/apt/9.2.2 trixie/main amd64 Packages [2081 B]
```

If they are missing, `apt update` ends with an `Error:` line that mentions
`repository.rudder.io`, and returns code `100`. The `Warning:` line just above
gives the cause. Two common typos:

- `Failed to parse keyring "…" … No such file or directory`: the path after
  `signed-by=` does not match the downloaded file;
- `Missing key 7C1698177904212DD58CB4D19322C330474A19E8`: the line has no
  `signed-by=`, so `apt` does not know which key to use.

The agent package is called `rudder-agent`. Before installing it, ask
`apt` which version it offers, and where it comes from. Which command?

**Answer:**

```bash
apt policy rudder-agent
```

```text
rudder-agent:
  Installed: (none)
  Candidate: 9.2.2-debian13
  Version table:
     9.2.2-debian13 500
        500 http://repository.rudder.io/apt/9.2.2 trixie/main amd64 Packages
```

Now install the pinned version. Fill in:

```bash
sudo apt install rudder-agent=______________
```

**Answer:** `sudo apt install rudder-agent=9.2.2-debian13`. Before asking
for confirmation, `apt` shows its summary:

```text
Summary:
  Upgrading: 0, Installing: 1, Removing: 0, Not Upgrading: 0
  Space needed: 60.3 MB / 8749 MB available
```

In the previous lab, the server installed about a hundred packages. Why does the agent
install only one?

**Answer:** the `rudder-agent` package ships everything it needs: the
engine that applies the policies and its libraries are in `/opt/rudder`.
The server needs a PostgreSQL database, Apache and Java.

## 🔎 Exercise 2: what the agent knows about itself

`rudder agent info` sums up the state of the agent: its identifier, its
server, its policies. Run it:

```bash
sudo rudder agent info
```

```text
Warning: the 'rudder-cf-execd' service is stopped so the agent is
         not scheduled automatically. Enable it with:

           systemctl enable rudder-cf-execd

General
           Hostname: web-02.lab
               UUID: e3865015-9a39-4d94-8bf0-e311dc63f2ea
      Policy server: Not yet configured
         HTTPS port:
            Version: 9.2.2

Policies
             Status: enabled
       Run interval: 5 min
  Forced audit mode: no
     Policy updated: Not updated
     Inventory sent: Not sent

Key/Certificate
           Key hash: MD5=acefe9038b3505063cc0a6adcd702ccb
           Key hash: sha256//w91rIKTmGRkul0Qq5K9A/Tz+0IGR3amWcw+2E60vKOc=
  Cert. fingerprint: DB:2F:55:91:6E:83:F1:82:E6:00:8F:46:79:31:0D:35:BF:BF:5D:69
        Key pinning: none
     Cert. creation: 2026-12-14 11:36:34+0000
   Cert. expiration: 2036-12-11 11:36:34+0000
```

Your UUID and fingerprints will be different: the agent created them at
installation.

Which line says that the agent does not know whom to talk to yet? And
which line says that the server does not know it yet?

**Answer:** `Policy server: Not yet configured` for the first one,
`Inventory sent: Not sent` for the second one. The server discovers a
machine only when it receives its inventory.

The warning about `rudder-cf-execd` is not a failure. This service starts
the agent every 5 minutes. It is already enabled, just not started yet: the
`systemctl enable` command the warning suggests would change nothing. What
starts it is a cron job installed with the agent:

```bash
cat /etc/cron.d/rudder-agent
```

```text
0,5,10,15,20,25,30,35,40,45,50,55 * * * * root /opt/rudder/bin/rudder agent check -q >> /var/log/rudder/agent-check/check.log 2>&1
```

Every 5 minutes, `rudder agent check` checks the agent. As long as the
agent does not know its server, it does nothing. After that, it starts
`rudder-cf-execd` if it is not running. You will check it in exercise 6.

## 🧭 Exercise 3: designate the server and send the inventory

The `policy-server` subcommand of `rudder agent` tells the agent its
server. It accepts a name or an address. Designate `rudder.lab`:

```bash
sudo rudder agent policy-server rudder.lab
```

The command prints nothing when it succeeds. The agent keeps this name in
a file. Run `rudder agent info` again: which line changed?

**Answer:** the `Policy server` line, which now shows `rudder.lab`. The
file itself is `/var/rudder/cfengine-community/policy_server.dat`:

```bash
sudo cat /var/rudder/cfengine-community/policy_server.dat
```

```text
rudder.lab
```

The agent now knows where its server is, but the server knows nothing
about it. The `inventory` subcommand sends it the inventory of the
machine. Which command?

**Answer:**

```bash
sudo rudder agent inventory
```

The last lines:

```text
M| State         Technique                 Component                 Key                Message
E| compliant     Inventory                 Inventory                                    The inventory has been successfully sent
info     Rudder agent was run on a subset of policies - not all policies were checked
```

Note the node identifier, on the `Node uuid:` line at the start of the
output. You will find it again in the interface.

## ⏳ Exercise 4: a run before being accepted

The inventory is gone. Before opening the interface, predict: what does
the agent do if you start it now? Does it apply policies? Does it send a
report?

Run it:

```bash
sudo rudder agent run
```

```text
  *  You must accept this node on the server before updating this node            *
  *  This node uses initial policies, some error message are expected until       *
  *  the node is accepted.                                                        *
  *********************************************************************************
ok: Rudder node waiting to be accepted.
```

Then, at the end:

```text
info: initial policies, skipping reporting
```

**Answer:** the agent runs with initial policies, which manage nothing on
the machine. It sends no report: the last line says so. As long as the
server has not accepted it, the machine is not managed. The `error` lines
of this run are announced by the box: they come from the wait, not from a
failure.

## ✅ Exercise 5: accept the machine knowingly

Accepting a node means trusting the machine that sent the inventory: it
will receive the policies of the fleet, and its reports will count in the
compliance. An unknown machine that declares itself from an allowed
network shows up at the same place. So you check before accepting.

In the interface, open **Node management**, then **Pending nodes**. The
page lists the machines that are waiting:

| Hostname | OS | IP addresses | Since |
| --- | --- | --- | --- |
| web-02.lab | Debian GNU/Linux 13 (trixie) | 0:0:0:0:0:0:0:1, 127.0.0.1, fe80:0:0:0:5054:83ff:fefc:12, 10.10.150.13 | 2026-12-14 11:36:40Z |

Which piece of information on this row can you compare with the machine
itself? With which command, on `web-02.lab`?

**Answer:** the IP address. `hostname -I` shows the addresses of the
machine:

```bash
hostname -I
```

```text
10.10.150.13
```

It matches the listed address. The time in the **Since** column must also
match the moment you ran `rudder agent inventory`.

Click on `web-02.lab`: the inventory details open. Look for the `Agent`
and `Policy server` lines. What do you read there?

**Answer:** `Agent: Rudder (9.2.2 …)` and `Policy server: rudder.lab`: the
version you installed, and the server you designated.

Everything matches. Tick the box at the end of the row, then click
**Accept**. An **Accept nodes in Rudder** window asks you to confirm, and
reminds you that the machine will receive the rules of the fleet. Confirm
with **Accept**. The list then shows `No nodes found.`.

## 📨 Exercise 6: the first run

Go back to `web-02.lab` and start a run:

```bash
sudo rudder agent run
```

The end of the output:

```text
E| error         Common                    Update                                       Cannot update configuration policy
E| compliant     Common                    Security parameters                          The internal environment security is acceptable
E| compliant     Common                    CRON Daemon                                  CRON is correctly running
E| compliant     Common                    Log system for reports                       Reports forwarding to policy server was correct
E| compliant     Common                    Events scheduler                             Scheduling internal events was correct
E| compliant     Inventory                 Inventory                                    Next inventory scheduled between 00:00 and 06:00

## Summary #####################################################################
9 components verified in 4 directives
   => 9 components in Enforce mode
      -> 6 compliant
      -> 2 not-applicable
      -> 1 error
Execution time: 0.82s
################################################################################
Reports sent.
```

Compare the last line with the one from the run before the acceptance.
What changed?

**Answer:** the agent wrote `skipping reporting`, it now writes
`Reports sent.`. The report left. This line does not say the server
received it: the agent also writes it when the server no longer recognises its key, as you will see in the next lab.
Reception shows on the server side, you will see it at the end of this
exercise.

The `error` line on `Update` is expected right after an acceptance. The
agent keeps, for a few minutes, the trace of its update failures from
before the acceptance. Wait 5 minutes, then run the same command again.
What happens to the `Update` line?

**Answer:**

```text
E| compliant     Common                    Update                                       Policy and configuration library are already up to date. No action required.
```

The summary moves to `7 compliant` and `2 not-applicable`, with no error.
Also check the service that `rudder agent info` reported as stopped:

```bash
systemctl is-active rudder-cf-execd
```

```text
active
```

The cron job seen in exercise 2 started it. The agent now starts every 5
minutes, without you.

In the interface, open **Node management**, then **Nodes**, and click on
`web-02.lab`. On the node page, the **Agent run log received** line gives
the time of the last report received. This is the line that proves the
reports arrive: it must match the time of your last run.

## 🗑️ Exercise 7: uninstalling the agent does not remove the machine

A machine that leaves the fleet must disappear from the server. Start with
the step that is not enough: uninstalling the agent. On `web-02.lab`:

```bash
sudo apt purge rudder-agent
```

```text
Summary:
  Upgrading: 0, Installing: 0, Removing: 1, Not Upgrading: 0
  Freed space: 60.3 MB
```

Predict: in the interface, is `web-02.lab` still in the **Nodes** list?

**Answer:** yes. Reload the node page: it is still there, and the **Agent
run log received** line stays frozen at the time of the last run. The
server does not know that the machine is gone. It keeps a node that will
never send a report again.

This ghost node skews what the server shows of the fleet. This is why the
removal is also done on the server side, in the cleanup.

## 🧹 Cleanup

Remove the node of `web-02.lab` from the server. In the interface, open the
node page (**Node management**, **Nodes**, then `web-02.lab`), click on the
**Delete** button at the top of the page. A **Delete node** window warns
that all the information about the machine will be removed from Rudder.
Validate with **Confirm**: the interface goes back to the **Nodes** list,
which must show only `rudder.lab`.

If you skipped exercise 7, also remove the agent of `web-02.lab`
(`sudo apt purge rudder-agent`). An agent that is still installed keeps
running. At the next sending of its inventory, by hand or by the scheduled
sending every night between 00:00 and 06:00, the machine comes back in
**Pending nodes**.

Finally, go back to `rudder.lab`:

```bash
exit
```

## 🎯 The challenge

Now enroll `web-01.lab`, on your own. The challenge statement details what
is expected:

```bash
dsoxlab challenge rudder-enregistrer-un-agent
```
