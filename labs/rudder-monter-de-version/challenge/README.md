# Challenge: Upgrade the fleet to 9.2.2 without losing reports

## The situation

The server `rudder.lab` and the two agents `web-01.lab` and `web-02.lab` run
Rudder 9.2.1. Version 9.2.2 is out, and the team wants to upgrade the whole
fleet today. The server has never been backed up in 9.2.1: if the upgrade goes
wrong, there is no way back.

The interface opens at `https://10.10.150.11/rudder`, with the account `admin`
and the password `Admin-Rudder-Lab`.

If you follow this lab in the training space (TUI), the session is already
open on `rudder.lab`. Otherwise, start the lab:
`dsoxlab run rudder-monter-de-version`. From this session, `ssh web-01.lab`
and `ssh web-02.lab` connect you to the agents. Your account has `sudo` rights
on all three machines. The `apt` source of each machine points to
`apt/9.2.1/`.

## What you must get

1. The folder `/root/sauvegarde-9.2.1/` holds a complete backup of the server
   in 9.2.1, made **before** its upgrade: the six files of the operations
   lesson (`annuaire.ldif`, `base.dump`, `depot-et-cles.tar.gz`, `etc.tar.gz`,
   `apache-rudder.conf` and `VERSION`).
2. On `rudder.lab`, `rudder-server`, `rudder-agent` and `rudder-relay` are in
   `9.2.2-debian13`, and `rudder server health` succeeds.
3. The server has run its agent since its upgrade.
4. On `web-01.lab` and `web-02.lab`, `rudder-agent` is in `9.2.2-debian13`, and
   Rudder accepts the reports they send.
5. The folder `/root/sauvegarde-9.2.2/` holds a new complete backup, made
   **after** the upgrade of the server.

## Landmarks

- A backup made after the upgrade does not bring you back to 9.2.1: Rudder
  restores a backup only on the version that produced it.
- When asked about `main.conf`, keep your file.
- `rudder server health` can answer OK while the reports of the agents are
  refused.
- An `apt install` on an agent whose source has not changed succeeds without
  upgrading anything. Only the installed version tells.
- A backup stops services and disables the agent: start them again afterwards.
- To start again from scratch, `dsoxlab reset rudder-monter-de-version` puts
  the fleet back in 9.2.1. The downgrade takes a few minutes.

## How you will know it works

On each machine, read the installed version:

```bash
dpkg-query -W rudder-agent
```

In the interface, the page of each node gives the date of its last run: it
must be later than its upgrade. The tests read the versions and the log
`/var/log/dpkg.log`, read both backups back, then run each agent.

```bash
dsoxlab check rudder-monter-de-version
```
