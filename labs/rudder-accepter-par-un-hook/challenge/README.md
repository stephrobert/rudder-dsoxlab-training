# Challenge: Accept the expected machine, and only it

## The situation

`web-01.lab` and `web-02.lab` have just been reinstalled. Each one sent its
inventory, and both wait to be accepted. The team expects `web-02.lab`. Nobody
knows where `web-01.lab` comes from.

The team keeps the list of expected machines in
`/etc/rudder-hook/machines-attendues`, on `rudder.lab`. Each line holds the
fingerprint of an agent certificate, a space, then the name of the machine. The
team wants the machines of this list accepted without a click, and all others
left pending. A name alone can be copied, a fingerprint alone may have been
written under another name: both are needed, on the same line.

If you follow this lab in the training space (TUI), the session is already open
on `rudder.lab`. Otherwise, start the lab:
`dsoxlab run rudder-accepter-par-un-hook`. From the server, `ssh web-01.lab`
and `ssh web-02.lab` open a session on the agents. `curl`, `jq` and `openssl`
are installed.

The interface opens at `https://10.10.150.11/rudder`, with the account `admin`
and the password `Admin-Rudder-Lab`. It is only for creating the API account.
Do not accept any machine by hand.

## What you must get

1. A hook in `/opt/rudder/etc/hooks.d/node-inventory-received-pending/`
   accepts `web-02.lab`, because the fingerprint of its agent and its name are
   on the same line of the list.
2. `web-01.lab` stays pending, including when it sends its inventory again.
3. If `web-02.lab` is removed from the server, it is accepted again at its next
   inventory, without a click.
4. The hook uses an API account of its own, `hook-acceptation`, with an end
   date. It never reads the system token `/var/rudder/run/api-token-header`.
5. The hook reads the list again at each inventory: a line added by the team
   counts from the next inventory. Do not move the list, and do not copy it
   into the hook.

## Landmarks

- A hook must be owned by `root` and executable. Otherwise, Rudder ignores it
  without a trace.
- Rudder starts the hook with the variables `RUDDER_NODE_ID` and
  `RUDDER_NODE_HOSTNAME`. The fingerprint is computed from the certificate that
  `GET /nodes/pending?include=full` returns.
- End in `32` when you refuse: `webapp.log` keeps a trace of it. A hook that
  accepts on error accepts anyone the day the API goes down.
- Wait about fifteen seconds between two actions on nodes: the server restarts
  a service after each node removed or accepted.
- If you start over, `dsoxlab reset rudder-accepter-par-un-hook` puts both
  machines back in pending.

## How you will know it works

On `web-02.lab`, send the inventory again, then read the list of accepted nodes
on the server:

```bash
ssh web-02.lab sudo rudder agent inventory
```

A few seconds later, the list of accepted nodes in the interface holds
`web-02.lab`, and `web-01.lab` still waits to be accepted.

The tests read the state of both machines through the API, make `web-01.lab`
send its inventory again, remove `web-02.lab` from the server and wait for
your hook to accept it again. Then they add two lines to the list, one after
the other, and put it back as it was: the name of `web-01.lab` with another
fingerprint, which must leave it pending, then its real line, which must get
it accepted. `web-01.lab` is then removed from the server and comes back
pending.

```bash
dsoxlab check rudder-accepter-par-un-hook
```
