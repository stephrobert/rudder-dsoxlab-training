# Challenge: Install the Rudder server from the official repository

## The situation

The machine `rudder.lab` (Debian 13, address `10.10.150.11`) is going to be
the fleet's Rudder server. The two machines to manage, `web-01.lab` and
`web-02.lab`, are in the `10.10.150.0/24` network. They get their agent in
the next lab.

If you follow this lab in the training workspace (TUI), the session is
already open on `rudder.lab`. Otherwise, start the lab:
`dsoxlab run rudder-installer-le-serveur`. Your account has `sudo` rights.

If you followed this lab's course, the server may already be installed:
check what is in place, and complete it.

## What you must get

1. The `rudder-server` package in version **9.2.2** (`9.2.2-debian13`),
   installed from the **official Rudder repository**, whose signing key has
   been checked.
2. The server services run and start at boot. The interface and the API
   answer over HTTPS on port 443 of `10.10.150.11`.
3. An administration account **`admin`**, with password
   **`Admin-Rudder-Lab`**, that opens a session in the interface.
4. The agents' network **`10.10.150.0/24`** declared as an allowed network,
   written as a network.
5. That network **applied** by the server, not only recorded.

## Pointers

The Rudder installation creates no account: nobody can log in until you
create one.

The installation adds an allowed network entry by itself. Look at it
closely: does it really name a network?

An allowed network recorded in the interface is not applied yet. The server
applies it at its own agent run.

## How you will know it works

The tests read the APT source and the key, the version and origin of the
package, the state of the services, the HTTPS answers of the interface and
the API, open a session with the `admin` account, then read the allowed
networks through the API and in the Apache configuration.

```bash
dsoxlab check rudder-installer-le-serveur
```
