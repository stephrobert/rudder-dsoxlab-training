# Check and test a Rudder technique with rudderc

`rudderc check` tells you whether a technique is well written. `rudderc test`
really runs it on the machine, then runs the checks of a test case. A green
test only proves what it checks, though. In this course you take back the
technique that limits the size of the system journal, and you write cases
that fail when it is wrong and that leave the machine clean.

Related page: [Check and test a Rudder technique with rudderc](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/techniques-rudderc/).

## 🔧 Before you start

If you follow this course in the training space (TUI), the lab is already
started. Otherwise, start it:

```bash
dsoxlab run rudder-verifier-et-tester-une-technique
```

You are logged in to `poste-rudder.lab`, the disposable machine. It has
`rudderc`, the method library under `/opt/rudder-lib/tree`, and Git. Your
account has `sudo` rights, and your session has a `umask` of `022`, which
`rudderc test` requires.

Two folders are used by the course:

- `~/journal_taille`: a Git repository with a correct technique. It writes
  `/etc/systemd/journald.conf.d/taille.conf` from the `taille_max` parameter,
  then restarts journald if the file changed. One test case,
  `tests/petit.yml`, comes with it.
- `~/journal_casse`: a damaged copy of that technique.

## 🔎 Exercise 1: what the test leaves behind

Read the provided case, then run it:

```bash
cd ~/journal_taille
cat tests/petit.yml
sudo rudderc test -l /opt/rudder-lib/tree petit
```

```text
     Writing test report for tests/petit.yml into 'target/petit.json'
     Running 'grep -x SystemMaxUse=30M /etc/systemd/journald.conf.d/taille.conf'
```

The test is green: `rudderc` says nothing more and returns code 0.

**Your turn:** the test is over. Predict what it left on the machine, then
check.

**Answer:** three traces.

```bash
sudo ls -l /etc/systemd/journald.conf.d/
sudo journalctl -u systemd-journald -g 'System Journal' -n 1
ls -l
```

```text
-rw------- 1 root root 27 ... taille.conf
... System Journal (/var/log/journal/...) is 27.4M, max 30M, 2.5M free.
drwxr-xr-x 2 root    root    4096 ... target
```

The file is still there. journald runs with the 30M limit. The `target/`
folder belongs to root, because `rudderc test` runs through `sudo`.
`rudderc test` simulates nothing: it changed the machine, and it does not put
it back.

## 🩺 Exercise 2: a technique that `check` rejects

`~/journal_casse/technique.yml` holds two errors. Nobody tells you which.

```bash
cd ~/journal_casse
rudderc check -l /opt/rudder-lib/tree
```

**Your turn:** read the message, fix it, run `check` again, until you get
`Checked technique.yml`.

**Answer:** `check` stops at the first error. The second one only shows once
the first is fixed.

```text
 1 | id: journal-taille
   | ^ Invalid technique id: journal-taille
```

An id takes no dash and no space: `journal_taille`. On the next run:

```text
ERROR Unknown method 'file_contents'
```

The exact name is `file_content`, without `s`. The list of methods comes from
`rudderc lib`. After both fixes:

```text
     Checked technique.yml
```

`check` checks the form. It accepts a technique that does not do what is
expected of it.

## 🎯 Exercise 3: one case is not enough

Go back to `~/journal_taille`. In `technique.yml`, replace `${taille_max}`
with `30M`: the value is now hard-coded, and the parameter is no longer used.

**Your turn:** predict the result of `petit`, then run it.

**Answer:** green. `petit` asks for 30M, and the technique writes 30M whatever
the parameter. A single case cannot see the difference.

Write a second case, `tests/grand.yml`, by filling the two blanks:

```yaml
params:
  taille_max: ___
check:
  - sh: grep -x SystemMaxUse=___ /etc/systemd/journald.conf.d/taille.conf
```

Use `80M`. Run `grand`:

```text
ERROR Reporting file: /home/ansible/journal_taille/target/grand.json: Test 'grep -x SystemMaxUse=80M /etc/systemd/journald.conf.d/taille.conf' failed
```

Two different values catch a hard-coded value. Put the technique back and run
`grand` again:

```bash
git restore technique.yml
sudo rudderc test -l /opt/rudder-lib/tree grand
sudo journalctl -u systemd-journald -g 'System Journal' -n 1
```

```text
... System Journal (/var/log/journal/...) is 27.4M, max 80M, 52.5M free.
```

## 📡 Exercise 4: the case that asks the service

In `technique.yml`, delete the last item, `journald relit sa configuration`,
with its four lines. The technique writes the file and no longer restarts
journald. Run `petit`: it is green.

**Your turn:** which limit does journald use now?

**Answer:** still 80M. The file says 30M, but nobody restarted journald:

```text
... System Journal (/var/log/journal/...) is 27.4M, max 80M, 52.5M free.
```

`petit` and `grand` read the file. They do not see that the service does not
follow.

**Your turn:** write `tests/service.yml`, with `taille_max: 45M`. Its check
must ask journald for the limit it uses. You read that limit in exercise 1.

**Answer:**

```yaml
params:
  taille_max: 45M
check:
  - sh: "journalctl -u systemd-journald -g 'System Journal' -n 1 | grep -q 'max 45M,'"
```

The command is in double quotes. Without them, YAML misreads a command that
contains `: ` or starts with a single quote. The comma after `45M` keeps
`450M` from passing for `45M`.

Run `service`. It fails, for the right reason: journald did not follow.

**Your turn:** put the restart back with `git restore technique.yml`, then
predict the result of `service`.

**Answer:** still red. The previous run already wrote 45M in the file. The
file is not repaired, so the restart does not run, and journald stays at 80M.
The trace of one run skews the next one. To get out of it, change the file,
for example with `grand`, then run `service` again:

```bash
sudo rudderc test -l /opt/rudder-lib/tree grand
sudo rudderc test -l /opt/rudder-lib/tree service
sudo journalctl -u systemd-journald -g 'System Journal' -n 1
```

```text
... System Journal (/var/log/journal/...) is 27.4M, max 45M, 17.5M free.
```

## 🕳️ Exercise 5: a technique that does nothing

Replace the whole content of `technique.yml` with a technique that touches
neither the file nor journald:

```yaml
id: journal_taille
name: Taille du journal
version: "1.0"
params:
  - name: taille_max
items:
  - name: systemd est installé
    method: package_present
    params:
      name: systemd
```

**Your turn:** predict the result of `service`, then run it.

**Answer:** green. journald still runs with the 45M limit set in exercise 4.
The case asks the right place, but it reads what an earlier run left behind.
A test that passes on an empty technique proves nothing.

## 🧹 Exercise 6: make the test fail for the right reason

**Your turn:** change `tests/service.yml` so that it fails on the empty
technique and passes on the real one. Find the two things to put back in
order, and when. `rudderc test` accepts two more sections: `setup`, run
before the technique, and `cleanup`, run after the check, even when it fails.

**Answer:** the file **and** the service. Removing the file is not enough:
journald keeps in memory the limit it read. It must be restarted too. And it
must happen before the test, to start from a clean machine, and after, to
leave it clean:

```yaml
params:
  taille_max: 45M
setup:
  - sh: rm -f /etc/systemd/journald.conf.d/taille.conf
  - sh: systemctl restart systemd-journald
check:
  - sh: "journalctl -u systemd-journald -g 'System Journal' -n 1 | grep -q 'max 45M,'"
cleanup:
  - sh: rm -f /etc/systemd/journald.conf.d/taille.conf
  - sh: systemctl restart systemd-journald
```

Run `service` on the empty technique: red. Put the real technique back
(`git restore technique.yml`) and run it again: green. Ask the service
whether the test left the machine as it was:

```bash
sudo ls -l /etc/systemd/journald.conf.d/
sudo journalctl -u systemd-journald -g 'System Journal' -n 1
```

```text
total 0
... System Journal (/var/log/journal/...) is 27.4M, max 987.6M, 960.1M free.
```

The folder is empty, and journald is back to its default limit. It is
computed from the disk size, so it differs on your machine.

## 🧹 Cleanup

Remove the journald setting if it is still there, restart the service, then
delete the course folders. `target/` belongs to root, hence the `sudo`:

```bash
sudo rm -rf /etc/systemd/journald.conf.d
sudo systemctl restart systemd-journald
cd ~
sudo rm -rf journal_taille journal_casse
```

From your workstation, check that the challenge is not started:

```bash
dsoxlab check rudder-verifier-et-tester-une-technique
```

The score is 0.

## 🎯 The challenge

A colleague left a technique that should make lighttpd announce a name. They
handed it over saying "it's done, the test is green". It is not done. The
brief details what is expected:

```bash
dsoxlab challenge rudder-verifier-et-tester-une-technique
```
