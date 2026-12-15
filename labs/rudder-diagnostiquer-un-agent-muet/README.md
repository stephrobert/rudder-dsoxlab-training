# Troubleshoot a Rudder agent that no longer reports

An agent that goes silent warns nobody: the server simply keeps the date of
its last report, which stops moving. This course teaches you to walk the
chain that links an agent to its server, one link at a time:

1. is the agent enabled?
2. does it know its server?
3. can it reach it over the network?
4. is it in an allowed network?
5. does the server still recognize it?

The course causes four failures on `web-02.lab`, then repairs them. The
challenge will ask you to troubleshoot `web-01.lab`, alone.

Related page: [Rudder agents](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/agents/).

## 🔧 Before you start

If you follow this course in the training workspace (TUI), the lab is
already started. Otherwise, start it:

```bash
dsoxlab run rudder-diagnostiquer-un-agent-muet
```

You are connected to `rudder.lab`, the Rudder server. Both machines
`web-01.lab` and `web-02.lab` have an agent, accepted by the server. Your
account has `sudo` rights on the three machines. In the examples, this
account is called `ansible`.

From `rudder.lab`, move to the course machine:

```bash
ssh web-02.lab
```

To go back to `rudder.lab`, type `exit`: you leave `web-02.lab`, not the
lab.

The web interface opens from your browser, at
`https://10.10.150.11/rudder`, with the account `admin` and the password
`Admin-Rudder-Lab`.

## 🩺 Exercise 1: what a healthy agent looks like

You only recognize a failure if you know the normal state. Record it on
`web-02.lab` before breaking anything.

```bash
sudo rudder agent info
```

The beginning of the output:

```text
General
           Hostname: web-02.lab
               UUID: 5cb91102-eeea-472e-b130-ff139963a6c8
      Policy server: 10.10.150.11
               Role: node
            Version: 9.2.2

Policies
             Status: enabled
        Report mode: full-compliance
       Run interval: 5 min
```

Your UUID will be different. Write down the **Policy server** value: you
will need it in exercise 3.

Now start a run. Which lines do you look at first to judge that it went
well?

```bash
sudo rudder agent run
```

**Answer:** the `Update` line, the summary and the last line:

```text
E| compliant     Common                    Update                                       Policy and configuration library are already up to date. No action required.
...
      -> 7 compliant
      -> 2 not-applicable
Reports sent.
```

`Update` says the agent could ask the server for its policies.
`Reports sent.` says its report left. No `error` line.

On the server side, open **Node management**, **Nodes**, then
`web-02.lab`. The **Agent run log received** line gives the time of the
report you just sent. This is the line that freezes when an agent goes
silent.

## ⏸️ Exercise 2: the agent is disabled

First link: is the agent running? Rudder lets you suspend an agent, for
example during maintenance on the machine:

```bash
sudo rudder agent disable
```

```text
ok: Rudder agent is now disabled.
```

**Prediction:** is the `rudder-cf-execd` service, which starts the agent
every 5 minutes, stopped? Check with the `systemctl` command that answers
with a single word.

**Answer:** `systemctl is-active rudder-cf-execd` answers `active`. The
service is still running. It is the agent that refuses to run. A green
`systemctl` therefore does not prove that the agent works.

Run `rudder agent info` again. Which line changed?

**Answer:** the **Status** line:

```text
             Status: disabled since (...)
```

Start a run. What happens?

**Answer:** it stops at once, with exit code 1:

```text
error: The Rudder agent is currently disabled. You can enable it with 'rudder agent enable'.
```

The message gives the fix. Apply it:

```bash
sudo rudder agent enable
```

```text
ok: Rudder agent has been enabled but not started, wait for next cron run.
```

The agent will resume by itself on the next pass of `rudder-cf-execd`.
Do not wait: start a run yourself and check that it ends with
`Reports sent.`, without an `error` line.

## 🧭 Exercise 3: the agent targets the wrong server

Second and third links: does the agent know its server, and can it reach
it? Give it an address where no server answers:

```bash
sudo rudder agent policy-server 10.10.150.99
```

**Prediction:** the agent is enabled, the server has not moved. Will the
run fail, and on which line?

Start the run. It takes several seconds longer than usual.

**Answer:** the `Update` line goes into error, and the end of the output
names the problem:

```text
* rudder-agent could not get an updated configuration from the policy server.   *
* This can be caused by:                                                        *
*   * an agent key that has been changed                                        *
*   * if this node is not accepted or deleted node on the Rudder root server    *
*   * if this node has changed policy server without sending a new inventory    *
* Any existing configuration policy will continue to be applied without change. *
*********************************************************************************
error: Rudder agent policies could not be updated.
...
E| error         Common                    Update                                       Cannot update configuration policy
...
curl: (7) Failed to connect to 10.10.150.99 port 443 after 3060 ms: Could not connect to server
warning: Could not send /var/rudder/reports/ready//2026-12-14T12:04:21+00:00@5cb91102-eeea-472e-b130-ff139963a6c8.log.gz (error 7), it will be retried later
```

The box lists possible causes, without deciding. Here, the `curl` line
gives the lead. The agent got no updated policy, and its report did not
leave: no `Reports sent.`. It keeps it and will retry.

Before blaming the server, check that the server answers. In the first
lab, you saw a `curl` command that only shows the HTTP code. Complete it
to query, from `web-02.lab`, the server you wrote down in exercise 1:

```bash
curl -k -s -o /dev/null -w "%{http_code}\n" https://______________/rudder/
```

**Answer:** with `10.10.150.11`, the server answers `200`. With
`10.10.150.99`, `curl` shows `000` and returns code 7: nobody answers at
this address. The server is fine, the agent knocks on the wrong door.

Give the agent its server back: reuse the `policy-server` command with the
value written down in exercise 1. Then start a run.

**Answer:** `sudo rudder agent policy-server 10.10.150.11`. The run sends
its report again, but the `Update` line stays in error:

```text
E| error         Common                    Update                                       Cannot update configuration policy
E| repaired      Common                    Log system for reports                       Reports forwarding to policy server was repaired
...
Reports sent.
```

You saw this case in the previous lab, right after the acceptance: the
agent remembers its recent failures for a few minutes. The cause is fixed,
so waiting is enough. After about 5 minutes, a new run gets the policies:

```text
E| repaired      Common                    Update                                       Policy or configuration library were updated
```

`repaired`: the agent got its policies back. On the next run, the line
goes back to `compliant`.

If you do not want to wait, a command makes the agent forget these
failures:

```bash
sudo rudder agent reset
```

```text
ok: Rudder agent policies were updated.
ok: Rudder agent state has been reset.
```

A run started right after shows the same `repaired` line. `reset` repairs
nothing: it clears the trace of the failures and downloads the policies
again. If the cause is still there, the next run fails the same way. So
fix first, then wait or run a `reset`.

## 🚧 Exercise 4: the machine leaves the allowed network

Fourth link: does the server agree to talk to this machine? It only
answers allowed networks, which you set in the first lab.

In the interface, open **Settings**, **General settings** tab,
**Allowed networks** section. Remove `10.10.150.0/24` and add instead the
single address of `web-01.lab`, `10.10.150.12/32`. Save with
**Save changes**.

On `rudder.lab`, apply the setting, as in the first lab: run the server's
agent, then check that `Require ip 10.10.150.12/32` is in
`/opt/rudder/etc/rudder-networks-24.conf`. If it is not there yet, wait a
few seconds and run it again.

**Prediction:** on `web-02.lab`, will a run fail? And what will `curl` to
the interface return?

Start the run on `web-02.lab`.

**Answer:** the `Update` line fails, and the report is refused:

```text
   error: No suitable server found for '/var/rudder/cfengine-community/inputs/rudder-promises-generated.tmp'
...
E| error         Common                    Update                                       Cannot update configuration policy
...
curl: (22) The requested URL returned error: 403
```

Run the `curl` command of exercise 3 again: it still returns `200`.

`403` means "forbidden": the machine reaches the server, but the server
refuses to talk to it. The interface stays open to everyone, only the
agent exchanges are filtered. `curl` is therefore not enough to rule out
this link: the `403` code of the run points to it.

`web-01.lab` is in the list. A run on that machine goes through without
error.

Put the network back: in **Allowed networks**, remove `10.10.150.12/32`,
add `10.10.150.0/24` again, save, then apply on `rudder.lab` as before.
On `web-02.lab`, how do you check right away that the machine is accepted
again?

**Answer:** `sudo rudder agent reset`, then a run, as in exercise 3. The
`Update` line becomes `repaired`, and the run ends with `Reports sent.`.
Without `reset`, the `Update` line stays in error for about 4 minutes,
then goes straight to `compliant`.

## 🔐 Exercise 5: what the server knows about the agent

Last link: does the server still recognize this agent? The server only
trusts machines it has accepted, and it checks every exchange.

In the interface, open the `web-02.lab` page and scroll down to the
**Security information** block. Which lines do you read there?

**Answer:**

```text
Security token status: Locked
Security token fingerprint (sha1): 38:9a:cd:6b:7c:7c:82:e5:fd:3e:f1:68:c1:19:0b:dc:e2:bf:eb:62
```

The text of the block states that inventories and reports must be signed
with this key. `Locked` means the server accepts no other.

This fingerprint is the one of the agent's certificate. On `web-02.lab`,
which command you already know shows it, and on which line?

**Answer:** `sudo rudder agent info`, in the **Key/Certificate** block:

```text
  Cert. fingerprint: 38:9A:CD:6B:7C:7C:82:E5:FD:3E:F1:68:C1:19:0B:DC:E2:BF:EB:62
        Key pinning: only CFEngine
```

Both fingerprints are identical: only the case differs. Your fingerprint
will differ from the example, but it must be the same on both sides.

Last check, the node state. In **Node management**, **Nodes**,
`web-02.lab` is in the list: it is accepted. A machine that only shows up
in **Pending nodes**, or nowhere, would not get its policies, whatever
the state of its agent.

You now have the five links and where to read each one. The run's error
message often gives the lead: read again the box shown when the `Update`
line fails. It lists the possible causes.

## 🔑 Exercise 6: the agent changes its key

A reinstalled machine, or one restored without its keys, keeps its name and
UUID, but its agent creates a new key. The server still expects the old
one. Trigger this case on `web-02.lab`.

Delete the agent's private key, the file
`/var/rudder/cfengine-community/ppkeys/localhost.priv`, then run:

```bash
sudo rudder agent check
```

The command takes one to two minutes: it creates a new key, then a
certificate. The start of its output:

```text
INFO: Rudder key pair is missing, creating it... Done
INFO: Rudder certificate is missing or incorrect, creating one... Done
```

If it answers `rudder agent check is already running`, the cron job is
running the same check at the same time. Wait a minute and run it again.

**Prediction:** compare the `Cert. fingerprint` line of
`sudo rudder agent info` with the fingerprint noted in exercise 5. Then
start a run. Will the `Update` line fail? And does the output end with
`Reports sent.`?

**Answer:** the fingerprint changed. The run fails on `Update`, and the box
lists the right cause first (your machine's UUID will differ):

```text
   error: Can't stat file '/var/rudder/share/afe3fb9b-ad6d-496d-b1c0-f0c5b4c7b4ae/rules/cfengine-community/rudder-promises-generated' on '10.10.150.11' in files.copy_from promise, it may be missing or access may not be authorized
...
* rudder-agent could not get an updated configuration from the policy server.   *
* This can be caused by:                                                        *
*   * an agent key that has been changed                                        *
...
E| error         Common                    Update                                       Cannot update configuration policy
...
Reports sent.
```

`Reports sent.` is there. The agent sends its report, but with a key the
server does not recognise. As in the previous lab, this line says the
report left, not that it was accepted.

In the interface, open the `web-02.lab` page again, **Security information**
block. The fingerprint shown is still the old one, and the status `Locked`.
Click **Reset security token**. The dialog explains what will happen:

```text
The server will automatically trust the next incoming inventory. The token with which it is signed will become the new security token for this node, and subsequent inventories, reports and policies will need to be signed with the same token.
```

Confirm with **Reset security token**. The status becomes `Unlocked`, and
the button disappears.

**Question:** according to this text, what must `web-02.lab` do for the
server to take its new key?

**Answer:** send an inventory. On `web-02.lab`:

```bash
sudo rudder agent inventory
```

```text
E| compliant     Inventory                 Inventory                                    The inventory has been successfully sent
```

Start a run right away. The `Update` line is still in error. Start another
run one minute later. It prints, before the table:

```text
ok: Rudder agent policies were updated.
```

So the server has taken the new key. Yet the `Update` line stays in error
for a few more minutes. Start a run every minute. After 2 to 5 minutes, it
becomes `compliant` or `repaired`:

```text
E| compliant     Common                    Update                                       Policy and configuration library are already up to date. No action required.
```

```text
E| repaired      Common                    Update                                       Policy or configuration library were updated
```

Run right after the inventory, `rudder agent reset` does not shorten the
wait: the next run stays in error, and does not even send its report.

Open the node page again. The status is back to `Locked`, and the
fingerprint is now the one from `sudo rudder agent info`.

## 🧹 Cleanup

The challenge checks that `web-02.lab` still works. Before starting it,
make sure the course left nothing behind:

1. `sudo rudder agent info` on `web-02.lab` shows `Status: enabled` and
   the server written down in exercise 1.
2. **Allowed networks** contains `10.10.150.0/24`, and the setting is
   applied on `rudder.lab`.
3. On `web-02.lab`, `sudo rudder agent reset` then a run end with
   `Reports sent.`, without an `error` line.

Finally, go back to `rudder.lab`:

```bash
exit
```

## 🎯 The challenge

`web-01.lab` no longer reports. Find out why and fix the cause. The
statement details what is expected:

```bash
dsoxlab challenge rudder-diagnostiquer-un-agent-muet
```
