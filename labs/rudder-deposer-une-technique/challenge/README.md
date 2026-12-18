# Challenge: Deliver version 1.1 of the kernel setting

## The situation

The `noyau_lab` technique sets `vm.swappiness` on web-02. Its version 1.0 is
deposited on the server. The "Noyau web-02" directive uses it, in the rule of
the same name, which targets web-02 only: the kernel of web-02 runs with a
swappiness of 10.

A colleague wrote version 1.1, which also turns on IPv4 forwarding
(`net.ipv4.ip_forward`). It is committed in the `~/noyau_lab` repository, and
it has never left the disposable machine.

If you follow this lab in the training space (TUI), the session is already
open on `poste-rudder.lab`. Otherwise, start the lab:
`dsoxlab run rudder-deposer-une-technique`. Your account has `sudo` rights.

The `depot-lab` API account can write. Its token is stored in
`~/.rudder-jeton`, on one line `X-API-Token: …`. The server certificate is in
`~/rudder.pem`.

## What you must get

1. the server lists `noyau_lab` in version 1.1;
2. the "Noyau web-02" directive uses 1.1, with `swappiness` at `10` and
   `routage` at `1`;
3. after a run, the kernel of web-02 reads 10 for `vm.swappiness` and 1 for
   `net.ipv4.ip_forward`;
4. web-01 has not moved: 60 and 0;
5. a drift made by hand on web-02 is repaired at the next run.

Keep the "Noyau web-02" directive: do not replace it with another one.

## Pointers

- From the disposable machine, the API answers at
  `curl --cacert ~/rudder.pem -H @$HOME/.rudder-jeton https://rudder.lab/rudder/api/latest/…`.
- Read the kernel of a machine:
  `ssh web-02.lab /usr/sbin/sysctl -n vm.swappiness net.ipv4.ip_forward`.
  Without `sudo`, `sysctl` is not in the `PATH`, hence the full path.
- Start a run right now: `ssh web-02.lab sudo rudder agent run`.

## How you will know it works

```bash
dsoxlab check rudder-deposer-une-technique
```

The tests read the technique and the directive through the server API. They
then start a run on web-02 and read its kernel, then a run on web-01. Last,
they put web-02 back to 60 and 0, file included, and check whether the next
run restores the values of 1.1.
