# Deliver a Rudder technique through a CI pipeline

A technique deposited by hand depends on the person who deposits it: they can
forget a test, rewrite a version already in service, or believe a deposit
succeeded. In this course, you hand that work to a pipeline of the forge: it
checks the technique, tests it, and deposits it only from a delivery branch,
never rewriting a version the server already serves.

Related page: [Livrer une technique Rudder par un pipeline CI](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/techniques-pipeline-ci/).

## 🔧 Before you start

If you follow this course in the training workspace (TUI), the lab is already
running. Otherwise, start it:

```bash
dsoxlab run rudder-developper-une-technique
```

You are connected to `poste-rudder.lab`, the disposable machine. It has
`rudderc`, the method library under `/opt/rudder-lib/tree`, Git, `jq`, and a
Forgejo forge that answers on `http://localhost:3000`. A forge runner runs on
this same machine, under the `poste` label: it executes the jobs. Your account
has `sudo` rights.

Four files act as your keys:

- `~/.forge-entete` holds the header of your forge token;
- `~/.rudder-jeton` holds the header of the `poste-lab` API account, which can
  write on the Rudder server, and `~/.rudder-poste` the same token, bare;
- `~/.rudder-lecture` holds the bare token of the `lecture-lab` account, which
  can only read.

Set two variables and two functions in your session:

```bash
A=https://rudder.lab/rudder/api/latest
F=http://localhost:3000/api/v1
api() { curl -sS --cacert ~/rudder.pem -H @"$HOME/.rudder-jeton" "$@"; }
forge() { curl -sS -H @"$HOME/.forge-entete" "$@"; }
```

`api` talks to the Rudder server, `forge` to the forge. If you open a new
terminal, set them again.

The course takes place in `~/journal_taille`, a Git repository that has never
left the machine:

```bash
cd ~/journal_taille
git log --oneline
ls -A
```

```text
8a52ba1 journal_taille en 1.0
.git
.gitignore
rudder.pem
technique.yml
tests
```

The technique writes `/etc/systemd/journald.conf.d/taille.conf` from the
`taille_max` parameter, then restarts journald if the file changed. The
server certificate is in the repository: the jobs will need it. The provided
test is in `tests/taille.yml`:

```yaml
params:
  taille_max: "40M"
check:
  - sh: "test -f /etc/systemd/journald.conf.d/taille.conf"
```

Your commit hash will differ from `8a52ba1`: so will every hash in this
course.

## 🏠 Exercise 1: a repository on the forge

The forge creates a repository through its API. `POST /user/repos` creates it
under your account, `apprenant`:

```bash
forge -X POST -H 'Content-Type: application/json' $F/user/repos --data '{"name":"journal","private":true}' | jq -c '{full_name, private}'
```

```text
{"full_name":"apprenant/journal","private":true}
```

**Your turn:** declare this repository as the `origin` of `~/journal_taille`,
then push `main`. The address is
`http://localhost:3000/apprenant/journal.git`. Git already knows your token.

**Answer:**

```bash
git remote add origin http://localhost:3000/apprenant/journal.git
git push -u origin main
```

```text
To http://localhost:3000/apprenant/journal.git
 * [new branch]      main -> main
branch 'main' set up to track 'origin/main'.
```

## 🚦 Exercise 2: a first pipeline

The forge reads workflows in `.forgejo/workflows/`. Create the folder, then
the file `.forgejo/workflows/journal.yml`:

```bash
mkdir -p .forgejo/workflows
nano .forgejo/workflows/journal.yml
```

```yaml
on: [push]

permissions: {}

jobs:
  verifier:
    runs-on: poste
    permissions:
      contents: read
    steps:
      - uses: https://data.forgejo.org/actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - run: rudderc check -l /opt/rudder-lib/tree

  tester:
    needs: verifier
    runs-on: poste
    permissions:
      contents: read
    steps:
      - uses: https://data.forgejo.org/actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - name: Tester sur le poste
        run: |
          cp -r /opt/rudder-lib/tree "$RUNNER_TEMP/lib"
          sudo /usr/local/bin/rudderc test -l "$RUNNER_TEMP/lib"
```

`verifier` runs `rudderc check`. `tester` starts only if `verifier` succeeded
(`needs`), and runs `rudderc test`, which applies the technique on the
machine with the values of the test. It needs `sudo`, and a copy of the
library it can write to. The runner account may run only
`/usr/local/bin/rudderc` with `sudo`, nothing else.

The forge gives each job a token to access the repository. Two settings limit
what it can be used for. `persist-credentials: false` stops the checkout from
leaving this token in the git configuration of the cloned repository: later
steps cannot use it to push. `permissions: {}` removes every right at the
workflow level, and each job asks back only for `contents: read`, read access
to the repository. One limit to know: Forgejo 17 accepts the `permissions:`
key but does not enforce it yet. A job token can still write, for example
create a label. Here, `persist-credentials: false` is the setting that
actually protects you.

Commit and push:

```bash
git add .forgejo
git commit -m 'Pipeline : vérifier et tester'
git push
```

The pipeline runs in about ten seconds. The list of runs is read through the
API:

```bash
forge $F/repos/apprenant/journal/actions/runs | jq -c '.workflow_runs[] | {id, index_in_repo, prettyref, status}'
```

```text
{"id":121,"index_in_repo":1,"prettyref":"main","status":"success"}
```

`index_in_repo` is the number of the run in this repository, `prettyref` the
pushed branch. `id` is what you use to read the jobs of the run. Your `id`s
will differ: use yours.

```bash
forge $F/repos/apprenant/journal/actions/runs/121/jobs | jq -c '.[] | {id, name, status}'
```

```text
{"id":674,"name":"verifier","status":"success"}
{"id":675,"name":"tester","status":"success"}
```

The log of a job is read with its `id`. The `-o` option of `curl` writes it
to a file, which `less` displays:

```bash
forge $F/repos/apprenant/journal/actions/jobs/675/logs -o /tmp/tester.log
less /tmp/tester.log
```

The log starts with about a hundred lines written by the repository
checkout. What your steps wrote sits between the `remove-matcher` line and
the `Run Post` line: in `less`, type `/remove-matcher` to jump there. Here is
that part, without the timestamp at the start of each line:

```text
::remove-matcher owner=checkout-git::
        Read 188 methods
   Compiling Taille du journal v1.0 [Linux]
       Wrote target/technique.cf
   Compiling Taille du journal v1.0 [Windows]
       Wrote target/technique.ps1
  Generating Taille du journal v1.0 [Metadata]
       Wrote target/metadata.xml
     Running 1 test(s)
     Testing tests/taille.yml
     Running technique test with parameters from 'tests/taille.yml'
     Writing test report for tests/taille.yml into 'target/taille.json'
     Running 'test -f /etc/systemd/journald.conf.d/taille.conf'
Run Post https://data.forgejo.org/actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1
```

## 🧪 Exercise 3: a test that tests nothing

The `tester` job is green. What remains is knowing what that green proves.
Run the test yourself, on a copy of the library:

```bash
cp -r /opt/rudder-lib/tree /tmp/lib
sudo rudderc test -l /tmp/lib; echo "code : $?"
```

The output ends with `code : 0`. Now break the technique: replace
`${taille_max}` with a fixed value.

```bash
sed -i 's/${taille_max}/7/' technique.yml
grep -n SystemMaxUse technique.yml
```

```text
16:        SystemMaxUse=7
```

**Your turn:** the technique no longer uses its parameter. Predict the exit
code of the test, then run it again.

**Answer:** 0. The test still passes.

```text
     Running 'test -f /etc/systemd/journald.conf.d/taille.conf'
code : 0
```

It checks that the file exists, not what it holds. A technique that writes
any size passes it. Put the technique back:

```bash
git checkout technique.yml
```

**Your turn:** rewrite the `check` of `tests/taille.yml` so it reads the
`SystemMaxUse=40M` line in the file. Only root can read that file, but the
test runs as root. Then run the test on the correct technique, break it
again, and run the test again.

**Answer:**

```yaml
params:
  taille_max: "40M"
check:
  - sh: "grep -qx 'SystemMaxUse=40M' /etc/systemd/journald.conf.d/taille.conf"
```

`grep -x` requires the whole line. On the correct technique, the output ends
with `code : 0`. On the broken technique:

```text
     Running 'grep -qx 'SystemMaxUse=40M' /etc/systemd/journald.conf.d/taille.conf'
ERROR Reporting file: /home/ansible/journal_taille/target/taille.json: Test 'grep -qx 'SystemMaxUse=40M' /etc/systemd/journald.conf.d/taille.conf' failed
stdout:
stderr:
code : 1
```

Put the technique back, run the test so the machine's file returns to 40M,
then deliver the test:

```bash
git checkout technique.yml
sudo rudderc test -l /tmp/lib; echo "code : $?"
git commit -am 'Le test lit la valeur écrite'
git push
```

A test is judged on a wrong technique: if it still passes, it protects from
nothing.

## 🔑 Exercise 4: a secret, and a deposit from publication

To deposit, the pipeline needs a token. It must never appear in the
repository: the forge keeps it in a **secret**, which the workflow reads with
`${{ secrets.NAME }}` and which the logs mask.

`~/.rudder-poste` holds the bare token. `jq -R` turns it into the JSON body
`{"data": "<token>"}`, and `--data @-` sends what `curl` receives on its
input:

```bash
jq -Rc '{data: .}' ~/.rudder-poste | forge -X PUT -H 'Content-Type: application/json' $F/repos/apprenant/journal/actions/secrets/JETON_RUDDER --data @- -w '%{http_code}\n'
```

```text
201
```

201 means "created". The forge never returns the value of a secret, only its
name:

```bash
forge $F/repos/apprenant/journal/actions/secrets | jq -c '[.[].name]'
```

```text
["JETON_RUDDER"]
```

Add a third job at the end of `.forgejo/workflows/journal.yml`:

```yaml
  deposer:
    needs: tester
    runs-on: poste
    permissions:
      contents: read
    env:
      API: https://rudder.lab/rudder/api/latest
    steps:
      - uses: https://data.forgejo.org/actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - name: Construire et déposer
        env:
          RUDDER_TOKEN: ${{ secrets.JETON_RUDDER }}
        run: |
          v=$(grep '^version:' technique.yml | grep -oE '[0-9]+\.[0-9]+')
          rudderc build --export -l /opt/rudder-lib/tree
          python3 -m zipfile -e target/journal_taille-$v.zip target/z
          mv target/z/archive/techniques/ncf_techniques/journal_taille/$v/technique target/z/archive/techniques/ncf_techniques/journal_taille/$v/technique.yml
          (cd target/z && python3 -m zipfile -c ../archive.zip archive)
          f="$RUNNER_TEMP/jeton"
          trap 'rm -f "$f"' EXIT
          umask 077
          printf 'X-API-Token: %s\n' "$RUDDER_TOKEN" > "$f"
          curl -sS --cacert rudder.pem -H @"$f" -X POST "$API/archives/import" --form archive=@target/archive.zip
          echo
      - name: Relire
        env:
          RUDDER_TOKEN: ${{ secrets.JETON_RUDDER }}
        run: |
          f="$RUNNER_TEMP/jeton"
          trap 'rm -f "$f"' EXIT
          umask 077
          printf 'X-API-Token: %s\n' "$RUDDER_TOKEN" > "$f"
          curl -sS --cacert rudder.pem -H @"$f" "$API/techniques/journal_taille" | jq -e '.data.techniques[0] | {id, version}'
```

You recognize the build and the rebuilt archive of the previous lab. The
token goes through a file in `$RUNNER_TEMP`, readable by the runner only and
removed on exit (`trap`), rather than through the command line, which other
accounts can read.

**Your turn:** as it stands, this job deposits from any branch. Keep it to
the `publication` branch with an `if:` condition at job level. On a push,
`github.ref` is `refs/heads/<branch>`.

**Answer:** one line under `needs: tester`:

```yaml
    if: github.ref == 'refs/heads/publication'
```

Commit and push to `main`:

```bash
git commit -am 'Pipeline : déposer depuis publication'
git push
```

**Your turn:** predict the state of the `deposer` job of this run, and what
the server knows of `journal_taille`. Then read the jobs of the last run and
the list of versions.

**Answer:** `deposer` is skipped, and the server knows nothing.

```text
{"id":678,"name":"verifier","status":"success"}
{"id":679,"name":"tester","status":"success"}
{"id":680,"name":"deposer","status":"skipped"}
```

```bash
api $A/techniques/journal_taille | jq -c '[.data.techniques[].version]'
```

```text
[]
```

Create the `publication` branch and push it:

```bash
git switch -c publication
git push -u origin publication
```

A new run starts, on `publication` this time:

```text
{"id":124,"index_in_repo":4,"prettyref":"publication","status":"success"}
{"id":123,"index_in_repo":3,"prettyref":"main","status":"success"}
...
```

In its jobs, `deposer` is `success`. Its log:

```text
::remove-matcher owner=checkout-git::
        Read 188 methods
       Wrote technique.ids.yml
   Compiling Taille du journal v1.0 [Linux]
...
     Writing target/journal_taille-1.0.zip
{"action":"import","result":"success","data":{"success":true}}
{
  "id": "journal_taille",
  "version": "1.0"
}
Run Post https://data.forgejo.org/actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1
```

```bash
api $A/techniques/journal_taille | jq -c '[.data.techniques[].version]'
```

```text
["1.0"]
```

`main` receives the work, `publication` what goes to production. Delivering
means moving `publication` forward to a `main` commit that is already green.

## 🔢 Exercise 5: same number, other content

Go back to `main` and change the name of the technique, without touching its
version:

```bash
git switch main
sed -i 's/^name: Taille du journal$/name: Taille du journal système/' technique.yml
git commit -am 'Nouveau nom, même version'
git push
```

Deliver: move `publication` forward to `main`, then push.

```bash
git switch publication
git merge --ff-only main
git push
```

`--ff-only` refuses the merge if `publication` has commits that `main` does
not: the delivery branch only moves forward.

**Your turn:** version 1.0 is already on the server. Predict what the server
serves under that number once the run is done.

**Answer:** the new content. The `deposer` job is green, and the server
replaced 1.0:

```bash
api $A/techniques/journal_taille | jq -c '[.data.techniques[].version]'
api $A/techniques/journal_taille/1.0 | jq -r '.data.techniques[0].name'
```

```text
["1.0"]
Taille du journal système
```

The machines that use 1.0 receive on their next run a content that nobody
delivered under a new number, and nothing tells any more what they applied
the day before.

The job must compare before depositing. The server returns a whole version
with `GET /archives/export?techniques=journal_taille/1.0`. An empty archive
means the version is absent. Otherwise, the job builds both sides and
compares them. On `main`, add this step just before "Construire et
déposer". One line is left to write:

```yaml
      - name: Comparer avec le serveur
        id: comparer
        env:
          RUDDER_TOKEN: ${{ secrets.JETON_RUDDER }}
        run: |
          v=$(grep '^version:' technique.yml | grep -oE '[0-9]+\.[0-9]+')
          f="$RUNNER_TEMP/jeton"
          trap 'rm -f "$f"' EXIT
          umask 077
          printf 'X-API-Token: %s\n' "$RUDDER_TOKEN" > "$f"
          curl -fsS --cacert rudder.pem -H @"$f" -o "$RUNNER_TEMP/serveur.zip" "$API/archives/export?techniques=journal_taille/$v"
          if [ ! -s "$RUNNER_TEMP/serveur.zip" ]; then
            echo "journal_taille $v absente du serveur : à déposer"
            echo "deposer=oui" >> "$GITHUB_OUTPUT"
            exit 0
          fi
          python3 -m zipfile -e "$RUNNER_TEMP/serveur.zip" "$RUNNER_TEMP/s"
          rudderc -d "$RUNNER_TEMP/s/archive/techniques/ncf_techniques/journal_taille/$v" build -o "$RUNNER_TEMP/serveur" -l /opt/rudder-lib/tree
          rudderc build -o "$RUNNER_TEMP/depot" -l /opt/rudder-lib/tree
          # To complete: compare the two builds
          echo "journal_taille $v déjà sur le serveur, même contenu : rien à déposer"
      - name: Construire et déposer
```

The step writes `deposer=oui` to `$GITHUB_OUTPUT` when the version is
missing. Otherwise, it builds the server's version in `$RUNNER_TEMP/serveur`
and the repository's in `$RUNNER_TEMP/depot`.

**Your turn:** write the missing line. It compares the two folders, and must
exit with an error if they differ, to stop the job. Then put an `if:`
condition on the "Construire et déposer" step: it runs only if the `comparer`
step wrote `deposer=oui`. A step output is read with
`steps.<id>.outputs.<name>`.

**Answer:**

```yaml
          diff -r "$RUNNER_TEMP/serveur" "$RUNNER_TEMP/depot"
```

```yaml
      - name: Construire et déposer
        if: steps.comparer.outputs.deposer == 'oui'
```

If the version exists and `diff -r` finds a difference, it exits with an
error, and the job stops without depositing anything. Comparing builds
rather than YAML files avoids seeing a difference in mere formatting. This
works only because each
parameter and each item of the technique carries a fixed `id`: without it,
`rudderc` draws new ones on every build.

In the same commit, change the name again, still without changing the
version:

```bash
sed -i 's/^name: Taille du journal système$/name: Journal plafonné/' technique.yml
git commit -am 'Comparer avec le serveur avant de déposer ; encore un nom'
git push
git switch publication
git merge --ff-only main
git push
```

The `publication` run is red, and `deposer` is `failure`. Its log says why:

```text
diff -r /var/lib/forgejo-runner/.cache/act/c8b3690d23f66b71/tmp/serveur/metadata.xml /var/lib/forgejo-runner/.cache/act/c8b3690d23f66b71/tmp/depot/metadata.xml
1,2c1,2
< <TECHNIQUE name="Taille du journal système">
<   <DESCRIPTION>Taille du journal système</DESCRIPTION>
---
> <TECHNIQUE name="Journal plafonné">
>   <DESCRIPTION>Journal plafonné</DESCRIPTION>
diff -r .../serveur/technique.cf .../depot/technique.cf
1c1
< # @name Taille du journal système
---
> # @name Journal plafonné
[runner]: RUN exit status 1
```

The server kept its 1.0:

```text
Taille du journal système
```

**Your turn:** deliver this change under version 1.1: change the `version`
line on `main`, commit, push, then move `publication` forward.

**Answer:**

```bash
git switch main
sed -i 's/^version: "1.0"/version: "1.1"/' technique.yml
git commit -am 'Version 1.1'
git push
git switch publication
git merge --ff-only main
git push
```

The run is green. The log of `deposer` starts with:

```text
journal_taille 1.1 absente du serveur : à déposer
```

and the server serves both versions, each with its content:

```bash
api $A/techniques/journal_taille | jq -c '[.data.techniques[] | {version, name}]'
```

```text
[{"version":"1.0","name":"Taille du journal système"},{"version":"1.1","name":"Journal plafonné"}]
```

Read the end of the log of this last `deposer` again:

```text
{"action":"import","result":"success","data":{"success":true}}
{
  "id": "journal_taille",
  "version": "1.0"
}
```

The "Relire" step shows 1.0 when the job just deposited 1.1. The next
exercise shows why that is a problem.

## 🔒 Exercise 6: a token that can only read

A token changes rights, expires, or the account is disabled: the deposit is
refused. What remains is to see whether the pipeline says so. To simulate it,
replace the secret with the token of the `lecture-lab` account:

```bash
jq -Rc '{data: .}' ~/.rudder-lecture | forge -X PUT -H 'Content-Type: application/json' $F/repos/apprenant/journal/actions/secrets/JETON_RUDDER --data @- -w '%{http_code}\n'
```

```text
204
```

204 means "replaced". Deliver a version 1.2, as in the previous exercise.

**Your turn:** predict the color of the run, then read it, with the log of
`deposer` and the list of versions.

**Answer:** the run is green. Yet the log shows the refusal:

```text
journal_taille 1.2 absente du serveur : à déposer
...
     Writing target/journal_taille-1.2.zip
{
  "action" : "import",
  "result" : "error",
  "errorDetails" : "Authorization error: User 'lecture-lab' is not allowed to access POST api/latest/archives/import"
}
{
  "id": "journal_taille",
  "version": "1.0"
}
```

```text
["1.0","1.1"]
```

Two flaws add up. `curl -sS` exits with 0 as long as the server answers, even
with a refusal. And "Relire" asks for the list of all versions and takes the
first one, which exists since 1.0: it passes whatever happens to 1.2.

On `main`, the "Relire" step must ask for the version just deposited,
`GET /techniques/journal_taille/$v`, and fail if the answer does not contain
it. Here is the fix, but for one `jq` filter:

```diff
         run: |
+          v=$(grep '^version:' technique.yml | grep -oE '[0-9]+\.[0-9]+')
           f="$RUNNER_TEMP/jeton"
           trap 'rm -f "$f"' EXIT
           umask 077
           printf 'X-API-Token: %s\n' "$RUDDER_TOKEN" > "$f"
-          curl -sS --cacert rudder.pem -H @"$f" "$API/techniques/journal_taille" | jq -e '.data.techniques[0] | {id, version}'
+          curl -sS --cacert rudder.pem -H @"$f" "$API/techniques/journal_taille/$v" | jq -e --arg v "$v" 'FILTRE'
```

**Your turn:** write `FILTRE`. It walks `.data.techniques`, keeps the one
whose `version` is `$v`, and shows its `id` and `version`. `select()` keeps an
item only if its condition is true, and `jq -e` exits with an error when
nothing is left.

**Answer:**

```text
.data.techniques[] | select(.version == $v) | {id, version}
```

Replace `FILTRE` with this answer, then deliver the fix:

```bash
git commit -am 'Relire la version déposée'
git push
git switch publication
git merge --ff-only main
git push
```

The secret is still the read-only one. The run is now red, and the log of
`deposer` ends with:

```text
  "errorDetails" : "Authorization error: User 'lecture-lab' is not allowed to access POST api/latest/archives/import"
}
[runner]: RUN exit status 4
```

Put back the token that can write, then start the delivery again with an
empty commit:

```bash
jq -Rc '{data: .}' ~/.rudder-poste | forge -X PUT -H 'Content-Type: application/json' $F/repos/apprenant/journal/actions/secrets/JETON_RUDDER --data @- -w '%{http_code}\n'
git commit --allow-empty -m 'Relancer la livraison'
git push
```

The run is green, and this time "Relire" shows the right version:

```text
{"action":"import","result":"success","data":{"success":true}}
{
  "id": "journal_taille",
  "version": "1.2"
}
```

```text
["1.0","1.1","1.2"]
```

A green pipeline is worth only what it checks at the end.

## 🧹 Cleanup

Delete the repository from the forge, then each version of the technique:

```bash
forge -X DELETE $F/repos/apprenant/journal -w '%{http_code}\n'
api -X DELETE $A/techniques/journal_taille/1.0 | jq -c '.result'
api -X DELETE $A/techniques/journal_taille/1.1 | jq -c '.result'
api -X DELETE $A/techniques/journal_taille/1.2 | jq -c '.result'
api $A/techniques/journal_taille | jq -c '[.data.techniques[].version]'
```

The first command returns `204`, the next three `"success"`, the last one
`[]`.

The test wrote `taille.conf` on this machine. Remove it and restart journald:

```bash
sudo rm -f /etc/systemd/journald.conf.d/taille.conf
sudo systemctl restart systemd-journald
```

Finally, remove the library copy and the `target` folder:

```bash
rm -rf /tmp/lib /tmp/tester.log target
```

`target` refuses to go:

```text
rm: cannot remove 'target/metadata.xml': Permission denied
rm: cannot remove 'target/technique.ps1': Permission denied
rm: cannot remove 'target/technique.cf': Permission denied
rm: cannot remove 'target/taille.json': Permission denied
```

`sudo rudderc test` wrote it as root. Remove it with `sudo`:

```bash
sudo rm -rf /tmp/lib target
```

From your workstation, check that the challenge is not started:

```bash
dsoxlab check rudder-developper-une-technique
```

The score is 0.

## 🎯 The challenge

The `~/techniques` repository holds two techniques and a workflow written in
a hurry. You add a parameter to `memcached_lab`, fix the workflow, and deliver
the new version through the pipeline. The statement details what is expected:

```bash
dsoxlab challenge rudder-developper-une-technique
```
