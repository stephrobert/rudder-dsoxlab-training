# Livrer une technique Rudder par un pipeline CI

Une technique déposée à la main dépend de la personne qui la dépose : elle
peut oublier un test, réécrire une version déjà en service, ou croire qu'un
dépôt a réussi. Dans ce cours, vous confiez ce travail à un pipeline de la
forge : il vérifie la technique, la teste, et ne la dépose que depuis une
branche de publication, sans jamais réécrire une version que le serveur sert
déjà.

Page associée : [Livrer une technique Rudder par un pipeline CI](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/techniques-pipeline-ci/).

## 🔧 Avant de commencer

Si vous suivez ce cours dans l'espace de formation (TUI), le lab est déjà
lancé. Sinon, lancez-le :

```bash
dsoxlab run rudder-developper-une-technique
```

Vous êtes connecté à `poste-rudder.lab`, la machine jetable. Elle a `rudderc`,
la bibliothèque de méthodes sous `/opt/rudder-lib/tree`, Git, `jq`, et une
forge Forgejo qui répond sur `http://localhost:3000`. Un runner de la forge
tourne sur cette même machine, sous l'étiquette `poste` : c'est lui qui
exécute les jobs. Votre compte a les droits `sudo`.

Quatre fichiers vous servent de clés :

- `~/.forge-entete` porte l'en-tête de votre jeton sur la forge ;
- `~/.rudder-jeton` porte celui du compte API `poste-lab`, qui peut écrire
  sur le serveur Rudder, et `~/.rudder-poste` le même jeton, nu ;
- `~/.rudder-lecture` porte le jeton nu du compte `lecture-lab`, qui ne peut
  que lire.

Posez deux variables et deux fonctions dans votre session :

```bash
A=https://rudder.lab/rudder/api/latest
F=http://localhost:3000/api/v1
api() { curl -sS --cacert ~/rudder.pem -H @"$HOME/.rudder-jeton" "$@"; }
forge() { curl -sS -H @"$HOME/.forge-entete" "$@"; }
```

`api` parle au serveur Rudder, `forge` à la forge. Si vous ouvrez un nouveau
terminal, reposez-les.

Le cours se joue dans `~/journal_taille`, un dépôt Git qui n'a encore jamais
quitté la machine :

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

La technique écrit `/etc/systemd/journald.conf.d/taille.conf` depuis le
paramètre `taille_max`, puis redémarre journald si le fichier a changé. Le
certificat du serveur est dans le dépôt : les jobs en auront besoin. Le test
fourni est dans `tests/taille.yml` :

```yaml
params:
  taille_max: "40M"
check:
  - sh: "test -f /etc/systemd/journald.conf.d/taille.conf"
```

Votre empreinte de commit sera différente de `8a52ba1` : c'est le cas de
toutes celles de ce cours.

## 🏠 Exercice 1 : un dépôt sur la forge

La forge crée un dépôt par son API. `POST /user/repos` le crée sous votre
compte, `apprenant` :

```bash
forge -X POST -H 'Content-Type: application/json' $F/user/repos --data '{"name":"journal","private":true}' | jq -c '{full_name, private}'
```

```text
{"full_name":"apprenant/journal","private":true}
```

**À vous :** déclarez ce dépôt comme `origin` de `~/journal_taille`, puis
poussez `main`. L'adresse est `http://localhost:3000/apprenant/journal.git`.
Git connaît déjà votre jeton.

**Réponse :**

```bash
git remote add origin http://localhost:3000/apprenant/journal.git
git push -u origin main
```

```text
To http://localhost:3000/apprenant/journal.git
 * [new branch]      main -> main
branch 'main' set up to track 'origin/main'.
```

## 🚦 Exercice 2 : un premier pipeline

La forge lit les workflows dans `.forgejo/workflows/`. Créez le dossier, puis
le fichier `.forgejo/workflows/journal.yml` :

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

`verifier` lance `rudderc check`. `tester` ne part que si `verifier` a réussi
(`needs`), et lance `rudderc test`, qui applique la technique sur la machine
avec les valeurs du test. Il lui faut `sudo`, et une copie de la bibliothèque
où il peut écrire. Le compte du runner n'a le droit de lancer que
`/usr/local/bin/rudderc` en `sudo`, et rien d'autre.

La forge donne à chaque job un jeton d'accès au dépôt. Deux réglages en
limitent l'usage. `persist-credentials: false` empêche le checkout de laisser
ce jeton dans la configuration git du dépôt cloné : les étapes suivantes ne
peuvent pas s'en servir pour pousser. `permissions: {}` retire tout droit au
niveau du workflow, et chaque job ne redemande que `contents: read`, la
lecture du dépôt. Une limite à connaître : Forgejo 17 accepte la clé
`permissions:` mais ne l'applique pas encore. Le jeton d'un job garde le
droit d'écrire, par exemple de créer une étiquette. `persist-credentials:
false` est donc le réglage qui protège vraiment ici.

Commitez et poussez :

```bash
git add .forgejo
git commit -m 'Pipeline : vérifier et tester'
git push
```

Le pipeline tourne en une dizaine de secondes. La liste des runs se lit par
l'API :

```bash
forge $F/repos/apprenant/journal/actions/runs | jq -c '.workflow_runs[] | {id, index_in_repo, prettyref, status}'
```

```text
{"id":121,"index_in_repo":1,"prettyref":"main","status":"success"}
```

`index_in_repo` est le numéro du run dans ce dépôt, `prettyref` la branche
poussée. `id` sert à lire les jobs du run. Vos `id` seront différents :
reprenez les vôtres.

```bash
forge $F/repos/apprenant/journal/actions/runs/121/jobs | jq -c '.[] | {id, name, status}'
```

```text
{"id":674,"name":"verifier","status":"success"}
{"id":675,"name":"tester","status":"success"}
```

Le journal d'un job se lit avec son `id`. L'option `-o` de `curl` l'écrit
dans un fichier, que `less` affiche :

```bash
forge $F/repos/apprenant/journal/actions/jobs/675/logs -o /tmp/tester.log
less /tmp/tester.log
```

Le journal commence par une centaine de lignes produites par le checkout du
dépôt. Ce que vos étapes ont écrit se trouve entre la ligne `remove-matcher`
et la ligne `Run Post` : dans `less`, tapez `/remove-matcher` pour y sauter.
Voici ce passage, sans l'horodatage du début de ligne :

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

## 🧪 Exercice 3 : un test qui ne teste rien

Le job `tester` est vert. Reste à savoir ce que ce vert prouve. Jouez le
test vous-même, sur une copie de la bibliothèque :

```bash
cp -r /opt/rudder-lib/tree /tmp/lib
sudo rudderc test -l /tmp/lib; echo "code : $?"
```

La sortie finit par `code : 0`. Abîmez maintenant la technique : remplacez
`${taille_max}` par une valeur fixe.

```bash
sed -i 's/${taille_max}/7/' technique.yml
grep -n SystemMaxUse technique.yml
```

```text
16:        SystemMaxUse=7
```

**À vous :** la technique n'emploie plus son paramètre. Prédisez le code de
sortie du test, puis relancez-le.

**Réponse :** 0. Le test passe toujours.

```text
     Running 'test -f /etc/systemd/journald.conf.d/taille.conf'
code : 0
```

Il vérifie que le fichier existe, pas ce qu'il contient. Une technique qui
écrit n'importe quelle taille le passe. Remettez la technique en état :

```bash
git checkout technique.yml
```

**À vous :** réécrivez le `check` de `tests/taille.yml` pour qu'il lise la
ligne `SystemMaxUse=40M` dans le fichier. Ce fichier n'est lisible que par
root, mais le test tourne en root. Puis jouez le test sur la technique juste,
abîmez-la de nouveau, et rejouez-le.

**Réponse :**

```yaml
params:
  taille_max: "40M"
check:
  - sh: "grep -qx 'SystemMaxUse=40M' /etc/systemd/journald.conf.d/taille.conf"
```

`grep -x` exige la ligne entière. Sur la technique juste, la sortie finit par
`code : 0`. Sur la technique abîmée :

```text
     Running 'grep -qx 'SystemMaxUse=40M' /etc/systemd/journald.conf.d/taille.conf'
ERROR Reporting file: /home/ansible/journal_taille/target/taille.json: Test 'grep -qx 'SystemMaxUse=40M' /etc/systemd/journald.conf.d/taille.conf' failed
stdout:
stderr:
code : 1
```

Remettez la technique en état, rejouez le test pour que le fichier de la
machine reprenne 40M, puis livrez le test :

```bash
git checkout technique.yml
sudo rudderc test -l /tmp/lib; echo "code : $?"
git commit -am 'Le test lit la valeur écrite'
git push
```

Un test se juge sur une technique fausse : s'il passe encore, il ne protège
de rien.

## 🔑 Exercice 4 : un secret, et un dépôt depuis publication

Pour déposer, le pipeline a besoin d'un jeton. Il ne doit jamais apparaître
dans le dépôt : la forge le garde dans un **secret**, que le workflow lit par
`${{ secrets.NOM }}` et que les journaux masquent.

`~/.rudder-poste` contient le jeton nu. `jq -R` en fait le corps JSON
`{"data": "<jeton>"}`, et `--data @-` envoie ce que reçoit `curl` sur
son entrée :

```bash
jq -Rc '{data: .}' ~/.rudder-poste | forge -X PUT -H 'Content-Type: application/json' $F/repos/apprenant/journal/actions/secrets/JETON_RUDDER --data @- -w '%{http_code}\n'
```

```text
201
```

201 veut dire « créé ». La forge ne rend jamais la valeur d'un secret,
seulement son nom :

```bash
forge $F/repos/apprenant/journal/actions/secrets | jq -c '[.[].name]'
```

```text
["JETON_RUDDER"]
```

Ajoutez un troisième job à la fin de `.forgejo/workflows/journal.yml` :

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

Vous reconnaissez la construction et l'archive refaite du lab précédent. Le
jeton passe par un fichier de `$RUNNER_TEMP`, lisible par le seul runner et
effacé à la sortie (`trap`), plutôt que par la ligne de commande, que
d'autres comptes peuvent lire.

**À vous :** tel quel, ce job dépose depuis n'importe quelle branche.
Réservez-le à la branche `publication` par une condition `if:` au niveau du
job. Sur un push, `github.ref` vaut `refs/heads/<branche>`.

**Réponse :** une ligne sous `needs: tester` :

```yaml
    if: github.ref == 'refs/heads/publication'
```

Commitez et poussez sur `main` :

```bash
git commit -am 'Pipeline : déposer depuis publication'
git push
```

**À vous :** prédisez l'état du job `deposer` de ce run, et ce que le serveur
connaît de `journal_taille`. Puis lisez les jobs du dernier run et la liste
des versions.

**Réponse :** `deposer` est sauté, et le serveur ne connaît rien.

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

Créez la branche `publication` et poussez-la :

```bash
git switch -c publication
git push -u origin publication
```

Un nouveau run part, sur `publication` cette fois :

```text
{"id":124,"index_in_repo":4,"prettyref":"publication","status":"success"}
{"id":123,"index_in_repo":3,"prettyref":"main","status":"success"}
...
```

Dans ses jobs, `deposer` vaut `success`. Son journal :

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

`main` reçoit le travail, `publication` ce qui part en production. Livrer,
c'est avancer `publication` jusqu'à un commit de `main` déjà vert.

## 🔢 Exercice 5 : le même numéro, un autre contenu

Revenez sur `main` et changez le nom de la technique, sans toucher à sa
version :

```bash
git switch main
sed -i 's/^name: Taille du journal$/name: Taille du journal système/' technique.yml
git commit -am 'Nouveau nom, même version'
git push
```

Livrez : avancez `publication` sur `main`, puis poussez.

```bash
git switch publication
git merge --ff-only main
git push
```

`--ff-only` refuse la fusion si `publication` a des commits que `main` n'a pas :
la branche de publication ne fait qu'avancer.

**À vous :** la version 1.0 est déjà sur le serveur. Prédisez ce que le
serveur sert sous ce numéro une fois le run fini.

**Réponse :** le nouveau contenu. Le job `deposer` est vert, et le serveur a
remplacé la 1.0 :

```bash
api $A/techniques/journal_taille | jq -c '[.data.techniques[].version]'
api $A/techniques/journal_taille/1.0 | jq -r '.data.techniques[0].name'
```

```text
["1.0"]
Taille du journal système
```

Les machines qui emploient la 1.0 reçoivent au prochain run un contenu que
personne n'a livré sous un numéro neuf, et rien ne permet plus de dire ce
qu'elles appliquaient la veille.

Le job doit comparer avant de déposer. Le serveur rend une version entière
par `GET /archives/export?techniques=journal_taille/1.0`. Une archive vide
veut dire que la version est absente. Sinon, le job construit les deux côtés
et les compare. Sur `main`, ajoutez cette étape juste avant « Construire et
déposer ». Une ligne reste à écrire :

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
          # À compléter : comparer les deux constructions
          echo "journal_taille $v déjà sur le serveur, même contenu : rien à déposer"
      - name: Construire et déposer
```

L'étape écrit `deposer=oui` dans `$GITHUB_OUTPUT` quand la version manque.
Sinon, elle construit la version du serveur dans `$RUNNER_TEMP/serveur` et
celle du dépôt dans `$RUNNER_TEMP/depot`.

**À vous :** écrivez la ligne qui manque. Elle compare les deux dossiers, et
doit sortir en erreur s'ils diffèrent, pour arrêter le job. Puis posez sur
l'étape « Construire et déposer » une condition `if:` : elle ne tourne que si
l'étape `comparer` a écrit `deposer=oui`. Une sortie d'étape se lit par
`steps.<id>.outputs.<nom>`.

**Réponse :**

```yaml
          diff -r "$RUNNER_TEMP/serveur" "$RUNNER_TEMP/depot"
```

```yaml
      - name: Construire et déposer
        if: steps.comparer.outputs.deposer == 'oui'
```

Si la version existe et que `diff -r` trouve une différence, il sort en
erreur, et le job s'arrête sans rien déposer. Comparer des constructions
plutôt que des fichiers YAML évite de voir une différence dans une simple
mise en forme. Cela ne marche
que parce que chaque paramètre et chaque élément de la technique porte un
`id` fixe : sans lui, `rudderc` en tire de nouveaux à chaque construction.

Dans le même commit, changez encore le nom, toujours sans changer la
version :

```bash
sed -i 's/^name: Taille du journal système$/name: Journal plafonné/' technique.yml
git commit -am 'Comparer avec le serveur avant de déposer ; encore un nom'
git push
git switch publication
git merge --ff-only main
git push
```

Le run de `publication` est rouge, et `deposer` est en `failure`. Son journal
dit pourquoi :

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

Le serveur a gardé sa 1.0 :

```text
Taille du journal système
```

**À vous :** livrez ce changement sous la version 1.1 : changez la ligne
`version` sur `main`, commitez, poussez, puis avancez `publication`.

**Réponse :**

```bash
git switch main
sed -i 's/^version: "1.0"/version: "1.1"/' technique.yml
git commit -am 'Version 1.1'
git push
git switch publication
git merge --ff-only main
git push
```

Le run est vert. Le journal de `deposer` commence par :

```text
journal_taille 1.1 absente du serveur : à déposer
```

et le serveur sert les deux versions, chacune avec son contenu :

```bash
api $A/techniques/journal_taille | jq -c '[.data.techniques[] | {version, name}]'
```

```text
[{"version":"1.0","name":"Taille du journal système"},{"version":"1.1","name":"Journal plafonné"}]
```

Relisez la fin du journal de ce dernier `deposer` :

```text
{"action":"import","result":"success","data":{"success":true}}
{
  "id": "journal_taille",
  "version": "1.0"
}
```

L'étape « Relire » affiche la 1.0 alors que le job vient de déposer la 1.1.
L'exercice suivant montre pourquoi c'est un problème.

## 🔒 Exercice 6 : un jeton qui ne peut que lire

Un jeton change de droits, expire, ou le compte est désactivé : le dépôt est
refusé. Il reste à voir si le pipeline le dit. Pour le simuler, remplacez le
secret par le jeton du compte `lecture-lab` :

```bash
jq -Rc '{data: .}' ~/.rudder-lecture | forge -X PUT -H 'Content-Type: application/json' $F/repos/apprenant/journal/actions/secrets/JETON_RUDDER --data @- -w '%{http_code}\n'
```

```text
204
```

204 veut dire « remplacé ». Livrez une version 1.2, comme à l'exercice
précédent.

**À vous :** prédisez la couleur du run, puis lisez-le, avec le journal de
`deposer` et la liste des versions.

**Réponse :** le run est vert. Le journal montre pourtant le refus :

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

Deux défauts se cumulent. `curl -sS` sort en 0 tant que le serveur répond,
même par un refus. Et « Relire » demande la liste de toutes les versions et
prend la première, qui existe depuis la 1.0 : elle passe quoi qu'il arrive à
la 1.2.

Sur `main`, l'étape « Relire » doit demander la version qui vient d'être
déposée, `GET /techniques/journal_taille/$v`, et échouer si la réponse ne la
contient pas. Voici la correction, à un filtre `jq` près :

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

**À vous :** écrivez `FILTRE`. Il parcourt `.data.techniques`, garde celle
dont `version` vaut `$v`, et en affiche `id` et `version`. `select()` ne garde
un élément que si sa condition est vraie, et `jq -e` sort en erreur quand
rien ne reste.

**Réponse :**

```text
.data.techniques[] | select(.version == $v) | {id, version}
```

Remplacez `FILTRE` par cette réponse, puis livrez la correction :

```bash
git commit -am 'Relire la version déposée'
git push
git switch publication
git merge --ff-only main
git push
```

Le secret est toujours celui qui ne peut que lire. Le run est maintenant
rouge, et le journal de `deposer` finit sur :

```text
  "errorDetails" : "Authorization error: User 'lecture-lab' is not allowed to access POST api/latest/archives/import"
}
[runner]: RUN exit status 4
```

Remettez le jeton qui peut écrire, puis relancez la livraison par un commit
vide :

```bash
jq -Rc '{data: .}' ~/.rudder-poste | forge -X PUT -H 'Content-Type: application/json' $F/repos/apprenant/journal/actions/secrets/JETON_RUDDER --data @- -w '%{http_code}\n'
git commit --allow-empty -m 'Relancer la livraison'
git push
```

Le run est vert, et cette fois « Relire » montre la bonne version :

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

Un pipeline vert ne vaut que par ce qu'il vérifie à la fin.

## 🧹 Nettoyage

Supprimez le dépôt de la forge, puis chaque version de la technique :

```bash
forge -X DELETE $F/repos/apprenant/journal -w '%{http_code}\n'
api -X DELETE $A/techniques/journal_taille/1.0 | jq -c '.result'
api -X DELETE $A/techniques/journal_taille/1.1 | jq -c '.result'
api -X DELETE $A/techniques/journal_taille/1.2 | jq -c '.result'
api $A/techniques/journal_taille | jq -c '[.data.techniques[].version]'
```

La première commande rend `204`, les trois suivantes `"success"`, la
dernière `[]`.

Le test a écrit `taille.conf` sur cette machine. Retirez-le et redémarrez
journald :

```bash
sudo rm -f /etc/systemd/journald.conf.d/taille.conf
sudo systemctl restart systemd-journald
```

Enfin, retirez la copie de la bibliothèque et le dossier `target` :

```bash
rm -rf /tmp/lib /tmp/tester.log target
```

`target` refuse de partir :

```text
rm: cannot remove 'target/metadata.xml': Permission denied
rm: cannot remove 'target/technique.ps1': Permission denied
rm: cannot remove 'target/technique.cf': Permission denied
rm: cannot remove 'target/taille.json': Permission denied
```

`sudo rudderc test` l'a écrit en root. Retirez-le avec `sudo` :

```bash
sudo rm -rf /tmp/lib target
```

Depuis votre poste, vérifiez que le challenge n'est pas commencé :

```bash
dsoxlab check rudder-developper-une-technique
```

Le score est de 0.

## 🎯 Le challenge

Le dépôt `~/techniques` porte deux techniques et un workflow écrit trop vite.
Vous y ajoutez un paramètre à `memcached_lab`, vous corrigez le workflow, et
vous livrez la nouvelle version par le pipeline. L'énoncé détaille ce qui est
attendu :

```bash
dsoxlab challenge rudder-developper-une-technique
```
