# Challenge: Deliver memcached_lab 1.1 through the pipeline

## The situation

The `~/techniques` repository holds two techniques, `memcached_lab` and
`motd_lab`, both at version 1.0. It is pushed to the forge of the disposable
machine (`apprenant/techniques`), with two branches: `main` and `livraison`.

The `.forgejo/workflows/techniques.yml` workflow runs on every push. It chains
three jobs for each technique:

- `verifier` runs `rudderc check`;
- `tester` runs `rudderc test` on the disposable machine;
- `deposer` builds the archive and sends it to the server, with the token of
  the `RUDDER_DEPOT` secret.

The server serves both techniques at 1.0. The "Memcached web-01" directive
uses `memcached_lab` 1.0 with `memoire` set to 64, in a rule that targets
web-01 only.

The workflow was written in a hurry, and it has three flaws:

- it deposits from every branch, `main` included;
- it deposits without looking at what the server already serves;
- its "Relire" step passes even when the deposit failed.

If you follow this lab in the training workspace (TUI), the session is already
open on `poste-rudder.lab`. Otherwise, start the lab:
`dsoxlab run rudder-developper-une-technique`.

## What you must get

1. `memcached_lab` gains a `connexions` parameter, which sets the `-c` option
   of `/etc/memcached.conf`. This version, 1.1 or the next number, is
   delivered by the pipeline from `livraison`. What the server serves is the
   content of the commit.
2. The test of `memcached_lab` checks the memory **and** the connections. It
   must fail if the technique stops using one of its parameters.
3. The "Memcached web-01" directive uses the new version with `memoire` at 128
   and `connexions` at 2048. After a run, memcached runs on web-01 with
   `-m 128` and `-c 2048`. web-02 still has no memcached.
4. The fixed workflow:
   - deposits nothing from a branch other than `livraison`;
   - never rewrites a version already served: if the server serves the same
     number with another content, the job fails without depositing anything;
   - fails when the server did not take the version, for example with a token
     that can only read.
5. `motd_lab` does not change on the server.
6. No token appears in a commit.

## Landmarks

- The provided techniques carry a fixed `id` on each parameter and each item.
  Without an `id`, `rudderc` draws new ones on every build, and two builds of
  the same file no longer match. Give one to what you add:
  `cat /proc/sys/kernel/random/uuid` prints one.
- Read what memcached loaded: `ssh web-01.lab ps -o args= -C memcached`.
- The forge answers on `http://localhost:3000/api/v1/`. The header of your
  token is in `~/.forge-entete`:
  `curl -sS -H @$HOME/.forge-entete http://localhost:3000/api/v1/repos/apprenant/techniques/actions/runs`.
- The log of a job: `…/repos/apprenant/techniques/actions/jobs/<id>/logs`.
  The job `id`s of a run are in `…/actions/runs/<id>/jobs`.
- The Rudder API: `curl --cacert ~/rudder.pem -H @$HOME/.rudder-jeton https://rudder.lab/rudder/api/latest/…`.
- A whole version downloads with
  `GET /archives/export?techniques=memcached_lab/1.1`. An empty archive means
  the server does not serve that version.

## How you will know it works

```bash
dsoxlab check rudder-developper-une-technique
```

The check takes two to three minutes. It reads the version of the directive,
then compares what the server serves with the last commit of `livraison` that
touches the technique. It runs the test of `memcached_lab`, then runs it again
on copies where a parameter is no longer used.

To try the workflow, it copies your repository to `apprenant/controle-lab`,
with its own secret. On that copy, it pushes a version on a trial branch then
on `main`, pushes the same number twice with two contents, then pushes with a
token that can only read. It removes the copy at the end. The numbers it uses
(`90.x`) stay on the server.
