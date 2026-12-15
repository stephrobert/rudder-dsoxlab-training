# Challenge: Install a cache on the right machine

## The situation

`web-02.lab` is going to be a cache. A colleague has already prepared the
`memcached` directive, which wants this package present, but has not linked it
to any rule. Both agents run the same system: you need a way to point at
`web-02.lab` without writing its name in the group.

More caches will come later. Giving them the same property should then be
enough for them to receive the package.

The interface is at `https://10.10.150.11/rudder`, with the account `admin`
and the password `Admin-Rudder-Lab`.

If you follow this lab in the training workspace (TUI), the session is already
open on `rudder.lab`. Otherwise, start the lab:
`dsoxlab run rudder-cibler-par-groupe`. From that session, `ssh web-01.lab`
and `ssh web-02.lab` connect you to the agents. Your account has `sudo` rights
on all three machines.

## What you must obtain

1. The property `usage`, with the value `cache`, on `web-02.lab`.
   `web-01.lab` does not have this property.
2. A **dynamic** group named `Caches`, whose criterion uses this property.
3. This group contains `web-02.lab`, and no other machine.
4. An enabled rule that applies the `memcached` directive to the group
   `Caches`. The package is installed on `web-02.lab` and its `memcached`
   service is active.
5. `memcached` is installed neither on `web-01.lab` nor on `rudder.lab`.

Install nothing by hand: Rudder must do it.

## Pointers

Do not change the `memcached` directive: it is correct. The name of the rule
is up to you.

## How you will know it works

The tests read the group, the property and the rule through the server API.
They force a run on the three machines, then look for the package there.

```bash
dsoxlab check rudder-cibler-par-groupe
```
