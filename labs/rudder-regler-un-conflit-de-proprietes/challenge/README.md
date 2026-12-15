# Challenge: The rule that does not arrive

## The situation

The rule `Journaux du datacenter` installs `rsyslog`, the service that handles
logs, on the machines of the `Datacenter Nord` group. `web-01.lab` and
`web-02.lab` both belong to it. Yet `rsyslog` is installed on `web-02.lab`, and
not on `web-01.lab`.

Your colleagues have already run the agent several times on `web-01.lab`: its
run shows no error. The rule is enabled, and the directive is right.

Use the opportunity for a second request: `web-01.lab` has just been installed
in rack B12, and the machine itself must declare it.

The interface opens at `https://10.10.150.11/rudder`, with the account `admin`
and the password `Admin-Rudder-Lab`.

If you follow this lab in the training workspace (TUI), the session is already
open on `rudder.lab`. Otherwise, start the lab:
`dsoxlab run rudder-regler-un-conflit-de-proprietes`. From this session,
`ssh web-01.lab` and `ssh web-02.lab` connect you to the agents. Your account
has `sudo` rights on the three machines.

## What you must obtain

1. The property `rack`, with the value `B12`, on `web-01.lab`. It comes from
   the inventory of the machine: do not set it in the interface.
2. A **dynamic** group named `Baie B12`, whose criterion uses this property. It
   contains `web-01.lab`, and no other machine.
3. A **dynamic** group named `Paiement Nord`, which refers to the groups
   `Equipe paiement` and `Datacenter Nord`.
4. `web-01.lab` belongs to the payment team and must send its logs there: the
   machine inherits the property `log_server` with the value
   `logs-paiement.lab`.
5. The rule `Journaux du datacenter` is applied on `web-01.lab`: `rsyslog` is
   installed there and its service is active.

Install nothing by hand: Rudder must do it.

## Guidelines

Other machines depend on the groups `Datacenter Nord` and `Equipe paiement`:
change neither their criteria nor their properties. The `log_server` property
must not be set anywhere else, neither on a machine nor on another group. Do
not change the rule either.

## How you will know it works

The tests read the properties, the groups and the rule from the API of the
server. They force a run on `web-01.lab`, then look for `rsyslog` there.

```bash
dsoxlab check rudder-regler-un-conflit-de-proprietes
```
