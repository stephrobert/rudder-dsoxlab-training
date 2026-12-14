# Challenge: Enroll a Rudder agent and read its first run

## The situation

The Rudder server runs on `rudder.lab` (`10.10.150.11`). Its interface opens
at `https://10.10.150.11/rudder`, with the account `admin` and the password
`Admin-Rudder-Lab`. The network `10.10.150.0/24` is allowed.

The machine `web-01.lab` (`10.10.150.12`) must join the fleet. It has no
agent yet. The machine `web-02.lab` is the course machine: it is not part
of this challenge.

If you follow this lab in the training workspace (TUI), the session is
already open on `rudder.lab`. Otherwise, start the lab:
`dsoxlab run rudder-enregistrer-un-agent`. From this session,
`ssh web-01.lab` connects you to `web-01.lab`. Your account has `sudo`
rights on the three machines.

## What you must obtain

1. On `web-01.lab`, the `rudder-agent` package in version **9.2.2**
   (`9.2.2-debian13`), installed from the **official Rudder repository**,
   whose key has been checked.
2. The agent of `web-01.lab` designates `rudder.lab` as its server.
3. The server has **accepted** `web-01.lab`, after you checked that it is
   really this machine.
4. The server has received a report from `web-01.lab` sent **after the
   start of the lab**.
5. The rest of the fleet has not changed: `web-02.lab` is neither accepted
   nor pending, and the server's own agent still reports.

## Landmarks

The server accepts no machine on its own. A machine that has sent its
inventory waits for your decision.

Before accepting, compare what the interface shows with what the machine
says about itself.

If you enrolled `web-02.lab` during the course, finish the course cleanup
before running the tests.

## How you will know it works

The tests read the package, its origin and the designated server on
`web-01.lab`. Then they ask the server API for the state of each node and
the date of its last run.

```bash
dsoxlab check rudder-enregistrer-un-agent
```
