# Vérifier et tester une technique Rudder avec rudderc

`rudderc check` dit si une technique est bien écrite. `rudderc test` la joue
pour de vrai sur la machine, puis lance les vérifications d'un cas de test. Un
test vert ne prouve pourtant que ce qu'il vérifie. Dans ce cours, vous reprenez
la technique qui limite la taille du journal du système, et vous écrivez des cas
qui échouent quand elle est fausse et qui laissent la machine propre.

Page associée : [Vérifier et tester une technique Rudder avec rudderc](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/techniques-rudderc/).

## 🔧 Avant de commencer

Si vous suivez ce cours dans l'espace de formation (TUI), le lab est déjà
lancé. Sinon, lancez-le :

```bash
dsoxlab run rudder-verifier-et-tester-une-technique
```

Vous êtes connecté à `poste-rudder.lab`, la machine jetable. Elle a `rudderc`,
la bibliothèque de méthodes sous `/opt/rudder-lib/tree`, et Git. Votre compte a
les droits `sudo`, et votre session a un `umask` de `022`, que `rudderc test`
exige.

Deux dossiers servent au cours :

- `~/journal_taille` : un dépôt Git avec une technique juste. Elle écrit
  `/etc/systemd/journald.conf.d/taille.conf` depuis le paramètre `taille_max`,
  puis redémarre journald si le fichier a changé. Un cas de test,
  `tests/petit.yml`, l'accompagne.
- `~/journal_casse` : une copie de cette technique, abîmée.

## 🔎 Exercice 1 : ce que le test laisse derrière lui

Lisez le cas fourni, puis lancez-le :

```bash
cd ~/journal_taille
cat tests/petit.yml
sudo rudderc test -l /opt/rudder-lib/tree petit
```

```text
     Writing test report for tests/petit.yml into 'target/petit.json'
     Running 'grep -x SystemMaxUse=30M /etc/systemd/journald.conf.d/taille.conf'
```

Le test est vert : `rudderc` ne dit rien de plus et rend le code 0.

**À vous :** le test est fini. Prédisez ce qu'il a laissé sur la machine,
puis vérifiez-le.

**Réponse :** trois traces.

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

Le fichier est toujours là. journald tourne avec la limite de 30M. Le dossier
`target/` appartient à root, parce que `rudderc test` est lancé par `sudo`.
`rudderc test` ne simule rien : il a changé la machine, et il ne la remet pas
comme avant.

## 🩺 Exercice 2 : une technique que `check` refuse

`~/journal_casse/technique.yml` contient deux erreurs. Personne ne vous dit
lesquelles.

```bash
cd ~/journal_casse
rudderc check -l /opt/rudder-lib/tree
```

**À vous :** lisez le message, corrigez, relancez `check`, jusqu'à obtenir
`Checked technique.yml`.

**Réponse :** `check` s'arrête à la première erreur. La deuxième n'apparaît
qu'une fois la première corrigée.

```text
 1 | id: journal-taille
   | ^ Invalid technique id: journal-taille
```

Un identifiant ne prend ni tiret ni espace : `journal_taille`. Au passage
suivant :

```text
ERROR Unknown method 'file_contents'
```

Le nom exact est `file_content`, sans `s`. La liste des méthodes vient de
`rudderc lib`. Après les deux corrections :

```text
     Checked technique.yml
```

`check` vérifie la forme. Il accepte une technique qui ne fait pas ce qu'on
attend d'elle.

## 🎯 Exercice 3 : un cas ne suffit pas

Revenez dans `~/journal_taille`. Dans `technique.yml`, remplacez
`${taille_max}` par `30M` : la valeur est maintenant écrite en dur, et le
paramètre ne sert plus.

**À vous :** prédisez le résultat de `petit`, puis lancez-le.

**Réponse :** vert. `petit` demande 30M, et la technique écrit 30M quel que
soit le paramètre. Un seul cas ne voit pas la différence.

Écrivez un second cas, `tests/grand.yml`, en complétant les deux blancs :

```yaml
params:
  taille_max: ___
check:
  - sh: grep -x SystemMaxUse=___ /etc/systemd/journald.conf.d/taille.conf
```

Prenez `80M`. Lancez `grand` :

```text
ERROR Reporting file: /home/ansible/journal_taille/target/grand.json: Test 'grep -x SystemMaxUse=80M /etc/systemd/journald.conf.d/taille.conf' failed
```

Deux valeurs différentes attrapent une valeur écrite en dur. Remettez la
technique et relancez `grand` :

```bash
git restore technique.yml
sudo rudderc test -l /opt/rudder-lib/tree grand
sudo journalctl -u systemd-journald -g 'System Journal' -n 1
```

```text
... System Journal (/var/log/journal/...) is 27.4M, max 80M, 52.5M free.
```

## 📡 Exercice 4 : le cas qui interroge le service

Dans `technique.yml`, supprimez le dernier item, `journald relit sa
configuration`, avec ses quatre lignes. La technique écrit le fichier et ne
redémarre plus journald. Lancez `petit` : il est vert.

**À vous :** quelle limite journald emploie-t-il maintenant ?

**Réponse :** toujours 80M. Le fichier dit 30M, mais personne n'a redémarré
journald :

```text
... System Journal (/var/log/journal/...) is 27.4M, max 80M, 52.5M free.
```

`petit` et `grand` lisent le fichier. Ils ne voient pas que le service ne suit
pas.

**À vous :** écrivez `tests/service.yml`, avec `taille_max: 45M`. Sa
vérification doit demander à journald la limite qu'il emploie. Vous avez lu
cette limite à l'exercice 1.

**Réponse :**

```yaml
params:
  taille_max: 45M
check:
  - sh: "journalctl -u systemd-journald -g 'System Journal' -n 1 | grep -q 'max 45M,'"
```

La commande est entre guillemets. Sans eux, YAML se trompe sur une commande
qui contient `: ` ou qui commence par une apostrophe. La virgule après `45M`
évite de prendre `450M` pour `45M`.

Lancez `service`. Il échoue, pour la bonne raison : journald n'a pas suivi.

**À vous :** remettez la relance avec `git restore technique.yml`, puis
prédisez le résultat de `service`.

**Réponse :** toujours rouge. Le passage précédent a déjà écrit 45M dans le
fichier. Le fichier n'est pas réparé, donc la relance ne part pas, et journald
reste à 80M. La trace d'un passage fausse le suivant. Pour vous en sortir,
changez le fichier, par exemple avec `grand`, puis relancez `service` :

```bash
sudo rudderc test -l /opt/rudder-lib/tree grand
sudo rudderc test -l /opt/rudder-lib/tree service
sudo journalctl -u systemd-journald -g 'System Journal' -n 1
```

```text
... System Journal (/var/log/journal/...) is 27.4M, max 45M, 17.5M free.
```

## 🕳️ Exercice 5 : une technique qui ne fait rien

Remplacez tout le contenu de `technique.yml` par une technique qui ne touche
ni au fichier ni à journald :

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

**À vous :** prédisez le résultat de `service`, puis lancez-le.

**Réponse :** vert. journald tourne encore avec la limite de 45M posée à
l'exercice 4. Le cas interroge le bon endroit, mais il lit ce qu'un passage
précédent a laissé. Un test qui passe sur une technique vide ne prouve rien.

## 🧹 Exercice 6 : faire échouer le test pour la bonne raison

**À vous :** modifiez `tests/service.yml` pour qu'il échoue sur la technique
vide, et passe sur la vraie. Trouvez les deux choses à remettre en état, et
quand. `rudderc test` accepte deux sections de plus : `setup`, jouée avant la
technique, et `cleanup`, jouée après la vérification, même si elle échoue.

**Réponse :** le fichier **et** le service. Retirer le fichier ne suffit pas :
journald garde en mémoire la limite qu'il a lue. Il faut aussi le redémarrer.
Et il faut le faire avant le test, pour partir d'une machine propre, et après,
pour la laisser propre :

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

Lancez `service` sur la technique vide : rouge. Remettez la vraie technique
(`git restore technique.yml`) et relancez : vert. Vérifiez auprès du service
que le test a rendu la machine comme avant :

```bash
sudo ls -l /etc/systemd/journald.conf.d/
sudo journalctl -u systemd-journald -g 'System Journal' -n 1
```

```text
total 0
... System Journal (/var/log/journal/...) is 27.4M, max 987.6M, 960.1M free.
```

Le dossier est vide, et journald est revenu à sa limite par défaut. Elle est
calculée d'après la taille du disque, donc différente chez vous.

## 🧹 Nettoyage

Retirez le réglage de journald s'il reste, redémarrez le service, puis
supprimez les dossiers du cours. `target/` appartient à root, d'où le `sudo` :

```bash
sudo rm -rf /etc/systemd/journald.conf.d
sudo systemctl restart systemd-journald
cd ~
sudo rm -rf journal_taille journal_casse
```

Depuis votre poste, vérifiez que le challenge n'est pas commencé :

```bash
dsoxlab check rudder-verifier-et-tester-une-technique
```

Le score est de 0.

## 🎯 Le challenge

Un collègue a laissé une technique qui doit faire annoncer un nom par
lighttpd. Il l'a rendue en disant « c'est fait, le test est vert ». Ce n'est
pas fait. L'énoncé détaille ce qui est attendu :

```bash
dsoxlab challenge rudder-verifier-et-tester-une-technique
```
