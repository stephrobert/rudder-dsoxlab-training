# Challenge: Shorten log retention on a single server

## The situation

A portal runs on `web-01.lab` and `web-02.lab`. Its logs must be kept for
30 days. Today, `web-01.lab` keeps them for 7 days and `web-02.lab` for
90 days.

A colleague has prepared everything in Rudder, then left the rule disabled. She
warns you: an investigation is under way on `web-02.lab`, and it needs the
90 days. If this machine switches to 30 days, the oldest logs will be deleted.

You must enable the rule, fix `web-01.lab`, and keep an eye on `web-02.lab`
without changing it.

The interface opens at `https://10.10.150.11/rudder`, with the `admin`
account and the `Admin-Rudder-Lab` password.

If you follow this lab in the training workspace (TUI), the session is
already open on `rudder.lab`. Otherwise, start the lab:
`dsoxlab run rudder-auditer-sans-appliquer`. From that session,
`ssh web-01.lab` and `ssh web-02.lab` connect you to the agents. Your account
has `sudo` rights on all three machines.

## What you must obtain

1. On `web-02.lab`, the agent checks the file `/etc/logrotate.d/portail`, but
   does not change it: it keeps its 90 days.
2. On the Rudder server, the rule shows that this file is not compliant on
   `web-02.lab`.
3. On `web-01.lab`, the file keeps 30 days of logs. If someone edits it by hand,
   the next run fixes it.
4. The directive stays in Enforce mode: other servers will use it.

## Landmarks

- The rule `Journaux du portail` (portal logs) already exists, but it is
  disabled. It applies the directive `rotation portail` to the group
  `Serveurs web`, which contains both machines.
- Change neither the content of the directive nor the group.
- The agent of each machine starts a run every 5 minutes, without waiting for
  you. Think about the order of your actions before you enable the rule.
- If `web-02.lab` has been changed, Rudder will not give the old file back.
  Start again with `dsoxlab reset rudder-auditer-sans-appliquer`.

## How you will know it works

Start a run on each agent and look for the line about
`/etc/logrotate.d/portail`. Read its first letter and its state:

```bash
sudo rudder agent run
cat /etc/logrotate.d/portail
```

The tests force runs on both agents, then read the file, the line of the run and
the gap received by the server. They also edit the file on `web-01.lab` to see
whether Rudder fixes it:

```bash
dsoxlab check rudder-auditer-sans-appliquer
```
