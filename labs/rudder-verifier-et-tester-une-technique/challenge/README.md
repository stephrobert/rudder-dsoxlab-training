# Challenge: A colleague's technique does not keep its promise

## The situation

A colleague started a technique for the fleet's web servers. It must set the
name lighttpd announces in the `Server` header of its responses, instead of
its version. The name comes from a parameter, so that it changes from one site
to another. They left saying "it's done, the test is green". It is not done.

If you follow this lab in the training space (TUI), the session is already
open on `poste-rudder.lab`. Otherwise, start the lab:
`dsoxlab run rudder-verifier-et-tester-une-technique`. Your account has `sudo`
rights.

lighttpd runs on the disposable machine, with its original configuration. The
Git repository `~/annonce` holds the colleague's technique, `technique.yml`,
and its test, `tests/annonce.yml`.

## What you must get

The promise of the technique: **applied with a value of `nom_serveur`, it
makes lighttpd announce that value in the `Server` header**.

In `~/annonce`, **committed**:

1. a technique `technique.yml` that keeps the id `nom_annonce` and the
   parameter `nom_serveur`, builds with `rudderc build`, and keeps its
   promise;
2. a test case `tests/annonce.yml` that passes on your technique, and fails on
   a technique that does not keep the promise;
3. that same case leaves the machine as it found it: after it, no file added
   in `/etc/lighttpd/conf-enabled/`, and lighttpd announces its original name
   again.

## Pointers

- To read the name lighttpd announces:
  `curl -s -o /dev/null -w '%header{server}' http://localhost/`.
- The test command is `sudo rudderc test -l /opt/rudder-lib/tree annonce`,
  run in `~/annonce`. It really applies the technique to the machine.
- Uncommitted work does not count.

## How you will know it works

```bash
dsoxlab check rudder-verifier-et-tester-une-technique
```

The tests clone your repository into a fresh folder. They reset lighttpd
before each try. They run your technique with a name they choose and ask
lighttpd what it announces. They run your case on your technique, then on two
broken techniques they keep to themselves. Finally, they look at what your
case left on the machine.
