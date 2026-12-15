# Challenge: Open an account for a new colleague

## The situation

Léa is joining the support team. She must be able to log in to the backup
servers and read the system logs there. She has nothing to do on the web
servers.

Today there is only one backup server, `web-02.lab`. Others will follow: the
account must therefore come from Rudder, not from a command typed by hand.

The interface opens at `https://10.10.150.11/rudder`, with the `admin`
account and the `Admin-Rudder-Lab` password.

If you follow this lab in the training workspace (TUI), the session is
already open on `rudder.lab`. Otherwise, start the lab:
`dsoxlab run rudder-gerer-des-utilisateurs`. From that session,
`ssh web-01.lab` and `ssh web-02.lab` connect you to the agents. Your account
has `sudo` rights on all three machines.

## What you must obtain

1. On `web-02.lab`, the account `lea` exists. Its primary group is `support`.
2. Neither the account `lea` nor the Unix group `support` exists on
   `web-01.lab`.
3. `lea` is also a member of the group `adm`, which already exists on Debian
   and gives the right to read the logs.
4. `lea` logs in with her SSH key, and the password of the account is locked.
5. If someone deletes the account `lea` by hand, the next run creates it
   again.
6. If the account and the group `support` both disappear, a single run is
   enough to bring back both.
7. The rule is 100 % compliant.

## Landmarks

- The Rudder group `Serveurs de sauvegarde` (backup servers) already exists,
  and it contains the right machine. Do not change it.
- Léa's public key is in the file `~/cles/lea.pub`, on `rudder.lab`. Her
  private key is next to it, in `~/cles/lea`: use it to try the connection.
- The names of the directives and of the rule are up to you. Choose them
  carefully: point 6 depends on them.

## How you will know it works

The tests force runs, then look at the accounts on both agents and at the rule
in the API. They also delete the account `lea`, then the account and its
group, to see whether Rudder brings them back. Close any connection you opened
with the account `lea` before you run the command:

```bash
dsoxlab check rudder-gerer-des-utilisateurs
```
