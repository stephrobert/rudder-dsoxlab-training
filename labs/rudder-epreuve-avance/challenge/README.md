# Exam: advanced Rudder

## The situation

The database team wants Rudder to hold the maximum number of PostgreSQL
connections on its servers. Today, only `web-01.lab` is in the Rudder group
`Bases de données`. Each server of the group must be able to receive its own
value, without anyone touching the technique.

No built-in technique does this job: you write it, you test it, then you
deposit it on the server through the API.

Another problem came up last night. On both web servers, the purge of the
applications' temporary files no longer runs: the file
`/etc/cron.d/purge-applis` is gone, and Rudder does not put it back. Before the
rule that wrote it was deleted, someone exported its archive.

The server runs Rudder 9.2.2. Its web interface opens at
`https://10.10.150.11/rudder`, with the account `admin` and the password
`Admin-Rudder-Lab`.

If you follow this lab in the training space (TUI), the session is already
open on `poste-rudder.lab`, the disposable machine. Otherwise, start the lab:
`dsoxlab run rudder-epreuve-avance`. You will find there:

- `rudderc` and the method library in `/opt/rudder-lib/tree`;
- the server certificate in `~/rudder.pem`;
- the token of an API account with write access in `~/.rudder-jeton`, as an
  `X-API-Token: …` header;
- the archive of the deleted rule, exported through the API, in
  `~/sauvegardes/regle-supprimee.zip`.

The API answers at `https://rudder.lab/rudder/api/latest`. From this session,
`ssh web-01.lab` and `ssh web-02.lab` connect you to the agents. Your account
has `sudo` rights on the disposable machine and on the agents.

## What you must get

1. The server lists a technique with the identifier `pg_connexions` and a
   parameter named `connexions`. It installs the `postgresql` package, writes
   the parameter value in the file
   `/etc/postgresql/17/main/conf.d/connexions.conf`, on the line
   `max_connections = <value>`, and restarts the `postgresql` service when
   this file changes. PostgreSQL reads this file as the `postgres` user, so
   the file must be readable by that user.
2. A directive based on `pg_connexions` and a rule target the group
   `Bases de données`. Both are enabled.
3. After a run, PostgreSQL uses **120** connections on `web-01.lab`. Neither
   `web-02.lab` nor `rudder.lab` receive this setting. Careful: `rudder.lab`
   runs its own PostgreSQL.
4. The value comes from the node property `pg_connexions`, never from a
   number written in the directive. If this property changes, PostgreSQL uses
   the new value at the next run, with nothing else to do.
5. The rule deleted last night is back, **with its original identifier**,
   its directive and its group. The purge file is again on both agents, and
   Rudder repairs it when it is modified.
6. The folder `~/pg_connexions`, on the disposable machine, holds your
   `technique.yml` and at least one test case in `tests/`. `rudderc test`
   passes on your technique, and your test case **fails** if the technique
   writes another value than the one of its parameter.

Set nothing by hand on the agents: Rudder must do it. At the end, all objects
must exist together: the technique, its directive, its rule and the rule that
came back.

The exam is passed from 80 % of the grading checks. Some points are
eliminatory: points 1, 3 and 5. If one is missing, the exam fails, whatever
the score.

## Pointers

- PostgreSQL gives the value it uses, not the one of the file:

  ```bash
  sudo runuser -u postgres -- psql -tAc 'SHOW max_connections'
  ```

  A test case runs as root: it uses the same command, without `sudo`.
- A property that a directive uses must exist on every node the rule targets.
- A wide restore also brings back to their previous state the objects created
  since. Take the narrowest way, and read the object again afterwards.
- The grading undoes part of the work to see whether Rudder does it again: it
  changes the property of `web-01.lab`, then puts its value back, and it
  modifies the purge file. It takes several minutes.

## How you will know it works

On `web-01.lab`, start a run, then read the value PostgreSQL uses:

```bash
sudo rudder agent run
sudo runuser -u postgres -- psql -tAc 'SHOW max_connections'
```

Then start the grading:

```bash
dsoxlab check rudder-epreuve-avance
```
