# Write a Rudder technique in YAML with rudderc

A technique groups several methods in one versioned file, with parameters and
tests. `rudderc` builds it and tries it on the machine it runs on, without a
server. In this course, you write a technique that limits the size of the
system journal: a configuration file for journald, then a restart of the
service, only when that file changes.

Related page: [Writing a technique in YAML](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/techniques-yaml/).

## 🔧 Before you start

If you follow this course in the training workspace (TUI), the lab is already
running. Otherwise, start it:

```bash
dsoxlab run rudder-ecrire-une-technique
```

You are connected to `poste-rudder.lab`, a disposable machine. It has the
Rudder agent (never attached to a server), `rudderc`, the Rudder method
library under `/opt/rudder-lib/tree`, and Git. Your account has `sudo` rights.
Your session has a `umask` of `022`: `rudderc test` rejects a file writable by
the group, which the machine's default `002` umask produces.

`rudderc test` **really** applies the technique to the machine that runs it.
That is why you try it here, and never on a server in use.

## 🧱 Exercise 1: create the skeleton

Check the `rudderc` version, then create a technique named `journal_taille`
in your home directory:

```bash
rudderc --version
cd ~
rudderc new journal_taille
```

```text
rudderc 9.2.2
       Wrote ./journal_taille/technique
```

Enter the directory, list its content, then run a build:

```bash
cd journal_taille
ls
rudderc build -l /opt/rudder-lib/tree
```

`ls` shows a `technique` file and two directories, `resources` and `tests`.
The build fails:

```text
ERROR No input 'technique.yml' file provided
```

**Your turn:** make the skeleton readable by `rudderc build`. Rename the file,
then replace the `my_technique` id with `journal_taille`.

Run the build again. It fails again, for another reason:

```text
- at '/items' [S#/properties/items/minItems]: minimum 1 items required, but got 0 items
```

A technique without a method is rejected. You add one in the next exercise.
Before that, turn the directory into a Git repository. The build writes
everything it produces into `target/`, which is rebuilt every time and does
not belong in Git:

```bash
git init
echo 'target/' > .gitignore
git status --short
```

```text
?? .gitignore
?? technique.yml
```

## 📄 Exercise 2: write the method that sets the file

journald reads the files in `/etc/systemd/journald.conf.d/`. This one limits
the journal to 50 MB:

```ini
[Journal]
SystemMaxUse=50M
```

The library holds 188 methods. `rudderc lib` writes their documentation; the
ones that manage a file start with `file_`:

```bash
rudderc lib -l /opt/rudder-lib/tree -f markdown --stdout | grep '^### file_'
```

**Your turn:** find in this list the method that enforces the **whole**
content of a file, then read its page (parameters and example):

```bash
rudderc lib -l /opt/rudder-lib/tree -f markdown --stdout | less
```

In `less`, type `/` then the method name.

**Answer:** `file_content`. It takes three parameters: `path`, `lines` and
`enforce`. With `enforce: 'true'`, the file holds only the given lines. Add the
method to `technique.yml`, in place of `items: []`:

```yaml
items:
  - name: The journal stays within its size
    method: file_content
    params:
      path: /etc/systemd/journald.conf.d/taille.conf
      lines: |-
        [Journal]
        SystemMaxUse=50M
      enforce: 'true'
```

Build again. The end of the output is:

```text
  Generating journal_taille v1.0 [Metadata]
       Wrote target/metadata.xml
      Copied resources
```

## 🔁 Exercise 3: run twice and read the result

A test case lives in `tests/`. It gives the parameter values and a check run
after the technique. Write `tests/essai.yml`:

```yaml
check:
  - sh: test -f /etc/systemd/journald.conf.d/taille.conf
```

`rudderc test` rejects a case without `check`. Run it, with `sudo`: the
technique changes the machine.

```bash
sudo rudderc test -l /opt/rudder-lib/tree essai
```

The output ends with the check it ran:

```text
     Writing test report for tests/essai.yml into 'target/essai.json'
     Running 'test -f /etc/systemd/journald.conf.d/taille.conf'
```

The report `target/essai.json` gives the result of each method, in the
`event_type` field:

```bash
grep -o '"event_type": *"result_[a-z]*"' target/essai.json
```

```text
"event_type": "result_repaired"
```

`repaired`: the file did not exist, the method wrote it. The directory and the
file are readable by root only:

```bash
sudo cat /etc/systemd/journald.conf.d/taille.conf
```

**Your turn:** run the same test again. What will `event_type` give?

**Answer:** `result_success`. The file is already compliant, the method leaves
it alone. A method describes a state: it acts only when the machine drifts
from it.

Record this step:

```bash
git add .gitignore technique.yml tests/essai.yml
git commit -m "Le fichier de taille"
```

## 🩺 Exercise 4: does the service use the file?

**Your turn:** the file is in place. Predict: does journald already limit its
journal to 50 MB?

Check. journald writes its limit into its own journal each time it starts:

```bash
sudo journalctl -u systemd-journald -g 'System Journal' -n 1
```

```text
... systemd-journald[342]: System Journal (/var/log/journal/3251f91dfbb04b8999b2fa8e6422423e) is 8M, max 282.5M, 274.5M free.
```

**Answer:** no. The limit shown is the default value, computed from the disk
size, so it differs on your machine. journald reads its configuration when it
starts, and it was running before the file existed. The file and the service
are two separate states: so far, the technique only holds the first one.

## 🔄 Exercise 5: restart only when the file changed

Add a second method, `service_restart`, on the `systemd-journald` service. It
must run only when `file_content` has just repaired the file. A condition is
written like this:

```yaml
  - name: journald reads its configuration again
    method: service_restart
    condition: file_lines_present_<path>_repaired
    params:
      name: systemd-journald
```

The `file_content` page gives these condition names, under "Outcome
conditions". In `<path>`, every character that is neither a letter nor a digit
becomes `_`.

**Your turn:** complete the condition for the path
`/etc/systemd/journald.conf.d/taille.conf`, then run the test again and read
the results.

**Answer:** `file_lines_present__etc_systemd_journald_conf_d_taille_conf_repaired`
(the first `/` gives the second `_`). The results are:

```text
"event_type": "result_success"
"event_type": "result_na"
```

The file is compliant, so the restart answers `result_na`: not applicable.
Read journald's limit again: it has not moved.

**Your turn:** `result_na` does not say the service is up to date. It says the
file did not change during this pass. journald was already behind, and no
later pass will catch it up. Find how to get it out of there.

**Answer:** two ways. Restart the service once by hand, or change the file,
which triggers the restart. Here, by hand:

```bash
sudo systemctl restart systemd-journald
sudo journalctl -u systemd-journald -g 'System Journal' -n 1
```

```text
... System Journal (/var/log/journal/3251f91dfbb04b8999b2fa8e6422423e) is 16M, max 50M, 33.9M free.
```

Record it: `git commit -am "Relance si le fichier change"`.

## 🎛️ Exercise 6: one value per site

Each site wants its own size. Declare a parameter above `items:`:

```yaml
params:
  - name: taille_max
    description: Maximum journal size, for example 50M
```

**Your turn:** in `lines`, replace `50M` with the parameter value. The syntax
is that of a variable: a dollar sign and braces around the name.

**Answer:** `SystemMaxUse=${taille_max}`.

Write one case per site. Here is the first one, `tests/petit.yml`:

```yaml
params:
  taille_max: 30M
check:
  - sh: grep -x SystemMaxUse=30M /etc/systemd/journald.conf.d/taille.conf
```

Write `tests/grand.yml` yourself, for `80M`. Run `petit`, read the results and
journald's limit, then do the same with `grand`:

```text
"event_type": "result_repaired"
"event_type": "result_repaired"
... System Journal (...) is 16M, max 30M, 13.9M free.
```

The file changed, so the restart ran. With `grand`, the limit becomes
`max 80M`. A second `grand` in a row gives `result_success` then `result_na`.

**Your turn:** now run the old `essai` case again, which gives no value to
`taille_max`. Predict: does the test pass? What does the file contain?

**Answer:** the test passes, and the file contains the variable as is:

```text
[Journal]
SystemMaxUse=${rudder_test_init.test_case[params][taille_max]}
```

journald ignores this line and falls back to its default limit. The
`test -f` check only looked at whether the file exists: it proves nothing. A
useful check reads the value, like the ones in `petit` and `grand`. Remove
`essai.yml` (`git rm tests/essai.yml`), then commit.

## 🔐 Exercise 7: a file another account can read

journald runs as root: it reads its file whatever its permissions. Many
services run under their own account, PostgreSQL as `postgres` or nginx as
`www-data`. A configuration file only root can read is closed to them, and the
service does not start.

**Your turn:** without `sudo`, print the file. Predict the result.

```bash
cat /etc/systemd/journald.conf.d/taille.conf
```

**Answer:**

```text
cat: /etc/systemd/journald.conf.d/taille.conf: Permission denied
```

`file_content` creates the file as `600` and the directory as `700`, whatever
your `umask`. `stat` shows it:

```bash
sudo stat -c '%a %U:%G %n' /etc/systemd/journald.conf.d /etc/systemd/journald.conf.d/taille.conf
```

```text
700 root:root /etc/systemd/journald.conf.d
600 root:root /etc/systemd/journald.conf.d/taille.conf
```

The `permissions` method enforces the mode, the owner and the group of a file
or a directory. Read its page in `rudderc lib`, then add it at the end of
`items:`:

```yaml
  - name: Le fichier est lisible par tous
    method: permissions
    params:
      path: /etc/systemd/journald.conf.d/taille.conf
      mode: '644'
      owner: root
      group: root
```

Run `grand` and read the results:

```text
"event_type": "result_success"
"event_type": "result_na"
"event_type": "result_repaired"
```

**Your turn:** the file is now `644`. Predict: does `cat` without `sudo`
print it?

**Answer:** no, still `Permission denied`. To read a file, you must also be
able to enter its directory, and `journald.conf.d` is `700`.

**Your turn:** add a second `permissions` method, on the directory, with
`755`. Run `grand`, then `cat` without `sudo`.

**Answer:** the new method repairs the directory, and `cat` prints the file:

```text
"event_type": "result_success"
"event_type": "result_na"
"event_type": "result_success"
"event_type": "result_repaired"
```

The tests still have to prove it. The `nobody` account has no special rights:
if it can read the file, everyone can. Add this check to `tests/petit.yml` and
`tests/grand.yml`, under `check:`:

```yaml
  - sh: runuser -u nobody -- cat /etc/systemd/journald.conf.d/taille.conf
```

Run `petit`, then `grand`. Both pass. Commit:
`git commit -am "Des droits lisibles"`.

**Your turn:** a check is only worth something if it can fail. Remove the
directory method from `technique.yml`, close the directory by hand, then run
`grand` again:

```bash
sudo chmod 700 /etc/systemd/journald.conf.d
sudo rudderc test -l /opt/rudder-lib/tree grand
```

**Answer:** the test fails, and `rudderc` gives the output of the command:

```text
ERROR ... Test 'runuser -u nobody -- cat /etc/systemd/journald.conf.d/taille.conf' failed
stdout:
stderr: cat: /etc/systemd/journald.conf.d/taille.conf: Permission denied
```

Put the method back with `git restore technique.yml`, then run `grand` again:
it repairs the directory, and the test passes.

## ✍️ Exercise 8: your turn

Add to the technique a method of your choice, found with `rudderc lib`. For
example, that the `systemd-journald` service is running. Write the check that
proves it in your test cases, run `petit` and `grand`, then commit.
`git log --oneline` must show one step per commit.

## 🧹 Cleanup

Remove the setting, restart journald and delete the course directory:

```bash
sudo rm -r /etc/systemd/journald.conf.d
sudo systemctl restart systemd-journald
cd ~
rm -rf journal_taille
```

From your workstation, check that the challenge has not started:

```bash
dsoxlab check rudder-ecrire-une-technique
```

The score is 0.

## 🎯 The challenge

The SSH servers of the fleet must ban failing addresses for longer, with a
duration specific to each site. You write it as a technique, with fail2ban.
The brief details what is expected:

```bash
dsoxlab challenge rudder-ecrire-une-technique
```
