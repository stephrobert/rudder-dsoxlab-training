# Challenge: Apply a first rule

## The situation

The web team wants a Redis cache on its two servers, `web-01.lab` and
`web-02.lab`. It is also preparing an FTP server with `vsftpd`, but does not
want to deploy it yet: the directive must exist, ready to use, without
touching any machine.

The web interface is at `https://10.10.150.11/rudder`, with the `admin`
account and the `Admin-Rudder-Lab` password.

If you follow this lab in the training workspace (TUI), the session is
already open on `rudder.lab`. Otherwise, start the lab:
`dsoxlab run rudder-premiere-regle`. From this session, `ssh web-01.lab` and
`ssh web-02.lab` connect you to the agents. Your account has `sudo` rights on
the three machines.

## What you must get

1. A directive based on the **Packages** technique that wants the
   `redis-server` package present.
2. An **enabled** rule that applies this directive to `web-01.lab` and
   `web-02.lab`, through a group.
3. `redis-server` installed, and its `redis-server` service active, on both
   agents.
4. This rule 100% compliant in Rudder.
5. A second **Packages** directive that wants the `vsftpd` package present,
   attached to **no** rule. `vsftpd` must not be installed on either agent.

Do not install anything by hand: Rudder must do it.

## Landmarks

The course shows the whole chain with `tinyproxy`. If you left the course
rule or directive in place, finish the course cleanup first.

## How you will know it works

The tests read the directives, rules and compliance from the server API. They
force a run on both agents and on the server, then check `dpkg-query` and
`systemctl` on the agents.

```bash
dsoxlab check rudder-premiere-regle
```
