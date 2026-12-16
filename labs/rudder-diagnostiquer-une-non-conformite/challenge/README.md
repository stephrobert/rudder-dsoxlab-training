# Challenge: Bring a rule back to 100%

## The situation

A portal runs on `web-01.lab` and `web-02.lab`. In Rudder, the rule
`Outils du portail` (portal tools) prepares both servers: it writes two files
and installs the `pv` tool, which shows the progress of a copy.

The rule has just been put into service, and it is below 100%. About ten minutes
later, it will drop again, although nobody has touched Rudder. The two drops do
not have the same cause.

Find both causes and fix them.

## To begin

If you follow this lab in the training workspace (TUI), the session is already
open on `rudder.lab`. Otherwise, start the lab:
`dsoxlab run rudder-diagnostiquer-une-non-conformite`.

On `rudder.lab`, run this script. It puts the rule into service and sets up both
faults:

```bash
~/challenge.sh
```

Wait for the message `Le challenge est prêt.` (the challenge is ready): it takes
one to three minutes. Do not read the script, it gives the answers.

The interface opens at `https://10.10.150.11/rudder`, with the `admin`
account and the `Admin-Rudder-Lab` password. From `rudder.lab`,
`ssh web-01.lab` and `ssh web-02.lab` connect you to the agents. Your account
has `sudo` rights on all three machines.

## What you must obtain

1. `pv` is installed by Rudder on both servers, whatever its version.
2. Both machines send their reports to the server again.
3. The rule `Outils du portail` is at 100%.

## The limits

- Fix the objects that exist. Do not delete, detach or disable the rule, a
  directive or a machine.
- Do not create another directive to replace the one for the package.
- Do not switch anything to Audit: Rudder must keep fixing both servers.

## Landmarks

- You can look for the first cause right away. The second one shows up in the
  interface after about ten minutes.
- The interface tells you **where** the problem is. The run, on the machine,
  tells you **why**.
- An agent you have just repaired may still show an error for about five
  minutes, because it remembers its failures.

## How you will know it works

In the interface, the rule is turquoise, at 100%, with no grey part. On each agent,
the run ends with `Reports sent.` and shows no line in `error`:

```bash
sudo rudder agent run
```

The tests force a run on each agent, then read the directive, the installed
package and the reports received by the server:

```bash
dsoxlab check rudder-diagnostiquer-une-non-conformite
```
