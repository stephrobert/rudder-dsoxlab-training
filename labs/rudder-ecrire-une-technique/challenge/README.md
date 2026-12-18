# Challenge: One SSH ban duration per site

## The situation

The SSH servers of the fleet receive password guesses all day long. fail2ban
reads the logs, spots the addresses that fail too often and bans them for a
given duration. The team wants Rudder to enforce it, with a duration specific
to each site: one hour here, one day there. You write the technique on the
disposable machine and try it with `rudderc`. Uploading it to the server comes
later.

To learn more about fail2ban: [Fail2ban](https://www.stephane-robert.info/docs/securiser/reseaux/fail2ban/).

If you follow this lab in the training workspace (TUI), the session is already
open on `poste-rudder.lab`. Otherwise, start the lab:
`dsoxlab run rudder-ecrire-une-technique`. Your account has `sudo` rights.

The Git repository `~/bannissement` is ready. It holds a `.gitignore` that
leaves out `target/`, and two test cases: `tests/une-heure.yml` (3600 seconds)
and `tests/un-jour.yml` (86400 seconds). It has no technique yet.

## What you must achieve

A `technique.yml` technique, **committed** in `~/bannissement`, that:

1. has the id `bannissement_ssh` and a parameter `duree_bannissement`, the
   duration in seconds, and builds with `rudderc build`;
2. installs the `fail2ban` package;
3. holds the file `/etc/fail2ban/jail.d/bannissement.local`, which contains
   only these two lines:

   ```ini
   [sshd]
   bantime = <the value of duree_bannissement>
   ```

4. makes fail2ban reload its configuration when this file changes, and only
   then;
5. puts the file and the duration back if someone changes them by hand.

## Pointers

- fail2ban tells the duration it uses:
  `sudo fail2ban-client get sshd bantime`.
- fail2ban rejects a file where `bantime` appears twice in `[sshd]`.
- The test command is
  `sudo rudderc test -l /opt/rudder-lib/tree <case>`, run in
  `~/bannissement`. It really applies the technique to the machine.
- The provided cases only check the final duration. Also read the result of
  each method in `target/<case>.json`.
- Uncommitted work does not count.

## How you will know it works

Run the two provided cases one after the other, then one of them a second
time. After each pass, read the duration fail2ban uses. On the last pass, no
method may be in `result_repaired`.

```bash
dsoxlab check rudder-ecrire-une-technique
```

The tests clone your repository into a fresh directory. They run the
technique there with durations they choose, then run it again after changing
the file by hand.
