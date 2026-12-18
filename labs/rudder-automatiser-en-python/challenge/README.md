# Challenge: A Python script you can run again at any time

## The situation

`web-02.lab` becomes a cache server. It must receive the file
`/etc/cache.conf`, which holds the single line `taille=512`. The team no longer
wants to create these objects by hand: it wants a Python script it can run
again whenever it likes, every night for example. The script must finish the
job whatever state it finds the server in, and write nothing when everything
is already in place.

The team also wants a report that says, for each machine, whether it has
applied its policy.

The interface opens at `https://10.10.150.11/rudder`, with the account `admin`
and the password `Admin-Rudder-Lab`. Use it to create the API account, and to
read a directive if you need to.

If you follow this lab in the training space (TUI), the session is already
open on `web-01.lab`. Otherwise, start the lab:
`dsoxlab run rudder-automatiser-en-python`. The name `rudder.lab` resolves
there, and the server presents a certificate for that name. If you followed the
course, `python3-venv` is installed. Otherwise, install it as in exercise 1 of
the course.

## What you must get

Everything lives in the folder `/home/ansible/cache-python` of `web-01.lab`,
with a virtual environment `venv` that holds `requests`, and the server
certificate in `rudder.pem`. Both scripts run from this folder, with
`venv/bin/python`, and the token in the variable `RUDDER_TOKEN`.

1. `cache.py` brings three objects to the wanted state:
   - a dynamic group `Serveurs de cache`, which holds `web-02.lab` only;
   - a directive `Configuration cache`, of the `File content` technique, which
     writes `taille=512` in `/etc/cache.conf`;
   - a rule `Cache des serveurs`, enabled, which links this directive to this
     group, and to nothing else.
2. Run again when everything is in place, `cache.py` succeeds and sends **no
   write** to the server.
3. If someone changes the content of the directive, `cache.py` sets it back,
   without changing the id of the directive.
4. If someone deletes the rule, `cache.py` creates it again and keeps the
   existing group and directive.
5. If someone adds another directive to the rule, `cache.py` removes it: the
   rule holds this directive, and nothing else. The rule keeps its id.
6. With a wrong token, `cache.py` stops with a return code other than 0, and
   creates nothing.
7. After a run, `/etc/cache.conf` is on `web-02.lab`, and not on `web-01.lab`.
8. `rapport.py` prints one line per machine, with its name and its state:
   `up to date`, `nothing to report`, `policy not applied yet` or `in error`.
   It also names the rules that apply to each machine.
9. No token is written in the scripts, or in the shell history.

## Landmarks

- Create in the interface an API account with write access, for example
  `cache-python`. Its name is not checked.
- The tests run your scripts with their own token, in `RUDDER_TOKEN`. A script
  that reads the token elsewhere fails.
- A `File content` directive created with only the path and the content is
  accepted by the API, but the agent does not write the file. Start from the
  full set of its parameters, read from a directive created in the interface.
- With `level=2`, `/nodes/compliance` also gives the rules of each machine.
- To start again from scratch, `dsoxlab reset rudder-automatiser-en-python`
  puts the fleet back in its starting state.

## How you will know it works

Run `cache.py` twice. On `rudder.lab`, the log
`/var/log/rudder/apache2/access.log` must show no new `PUT`, `POST` or
`DELETE` line after the second time. Read it with `sudo`: after its rotation,
it belongs to `root:adm`, mode `0640`. Then, on `web-02.lab`:

```bash
ssh web-02.lab
sudo rudder agent update
sudo rudder agent run
cat /etc/cache.conf
```

The tests create their own API account, run your two scripts, change the
directive, add a directive to the rule, delete the rule, try a wrong token,
then run each agent. Leave the
workstation session (`exit`) before the check: the shell writes its history
only on exit.

```bash
dsoxlab check rudder-automatiser-en-python
```
