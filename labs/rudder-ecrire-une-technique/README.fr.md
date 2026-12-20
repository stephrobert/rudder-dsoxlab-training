# Écrire une technique Rudder en YAML avec rudderc

Une technique regroupe plusieurs méthodes dans un seul fichier versionné, avec
des paramètres et des tests. `rudderc` la construit et l'essaie sur la machine
où il tourne, sans serveur. Dans ce cours, vous écrivez une technique qui
limite la taille du journal du système : un fichier de configuration pour
journald, puis le redémarrage du service, seulement quand ce fichier change.

Page associée : [Écrire une technique en YAML](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/techniques-yaml/).

## 🔧 Avant de commencer

Si vous suivez ce cours dans l'espace de formation (TUI), le lab est déjà
lancé. Sinon, lancez-le :

```bash
dsoxlab run rudder-ecrire-une-technique
```

Vous êtes connecté à `poste-rudder.lab`, une machine jetable. Elle a l'agent
Rudder (jamais rattaché à un serveur), `rudderc`, la bibliothèque de méthodes
de Rudder sous `/opt/rudder-lib/tree`, et Git. Votre compte a les droits
`sudo`. Votre session a un `umask` de `022` : `rudderc test` refuse un fichier
modifiable par le groupe, ce que donne l'umask `002` par défaut de la machine.

`rudderc test` applique **vraiment** la technique à la machine qui le lance.
C'est pour cela qu'on l'essaie ici, et jamais sur un serveur en service.

## 🧱 Exercice 1 : créer le squelette

Vérifiez la version de `rudderc`, puis créez une technique nommée
`journal_taille` dans votre dossier personnel :

```bash
rudderc --version
cd ~
rudderc new journal_taille
```

```text
rudderc 9.2.2
       Wrote ./journal_taille/technique
```

Entrez dans le dossier, listez son contenu, puis lancez une construction :

```bash
cd journal_taille
ls
rudderc build -l /opt/rudder-lib/tree
```

`ls` montre un fichier `technique` et deux dossiers, `resources` et `tests`.
La construction échoue :

```text
ERROR No input 'technique.yml' file provided
```

**À vous :** rendez le squelette lisible par `rudderc build`. Renommez le
fichier, puis remplacez l'identifiant `my_technique` par `journal_taille`.

Relancez la construction. Elle échoue encore, pour une autre raison :

```text
- at '/items' [S#/properties/items/minItems]: minimum 1 items required, but got 0 items
```

Une technique sans méthode est refusée. Vous en ajoutez une à l'exercice
suivant. Avant cela, faites du dossier un dépôt Git. La construction écrit
tout ce qu'elle produit dans `target/`, qui se refabrique à chaque fois et n'a
rien à faire dans Git :

```bash
git init
echo 'target/' > .gitignore
git status --short
```

```text
?? .gitignore
?? technique.yml
```

## 📄 Exercice 2 : écrire la méthode qui pose le fichier

journald lit les fichiers de `/etc/systemd/journald.conf.d/`. Celui-ci limite
la taille du journal à 50 Mo :

```ini
[Journal]
SystemMaxUse=50M
```

La bibliothèque compte 188 méthodes. `rudderc lib` en écrit la documentation ;
celles qui gèrent un fichier commencent par `file_` :

```bash
rudderc lib -l /opt/rudder-lib/tree -f markdown --stdout | grep '^### file_'
```

**À vous :** trouvez dans cette liste la méthode qui impose **tout** le contenu
d'un fichier, puis lisez sa fiche (paramètres et exemple) :

```bash
rudderc lib -l /opt/rudder-lib/tree -f markdown --stdout | less
```

Dans `less`, tapez `/` puis le nom de la méthode.

**Réponse :** `file_content`. Elle prend trois paramètres : `path`, `lines` et
`enforce`. Avec `enforce: 'true'`, le fichier ne contient que les lignes
données. Ajoutez la méthode à `technique.yml`, à la place de `items: []` :

```yaml
items:
  - name: Le journal ne dépasse pas sa taille
    method: file_content
    params:
      path: /etc/systemd/journald.conf.d/taille.conf
      lines: |-
        [Journal]
        SystemMaxUse=50M
      enforce: 'true'
```

Reconstruisez. La fin de la sortie est :

```text
  Generating journal_taille v1.0 [Metadata]
       Wrote target/metadata.xml
      Copied resources
```

## 🔁 Exercice 3 : lancer deux fois et lire le résultat

Un cas de test vit dans `tests/`. Il donne les valeurs des paramètres et une
vérification jouée après la technique. Écrivez `tests/essai.yml` :

```yaml
check:
  - sh: test -f /etc/systemd/journald.conf.d/taille.conf
```

`rudderc test` refuse un cas sans `check`. Lancez-le, avec `sudo` : la
technique modifie la machine.

```bash
sudo rudderc test -l /opt/rudder-lib/tree essai
```

La sortie se termine par la vérification jouée :

```text
     Writing test report for tests/essai.yml into 'target/essai.json'
     Running 'test -f /etc/systemd/journald.conf.d/taille.conf'
```

Le rapport `target/essai.json` donne le résultat de chaque méthode, dans le
champ `event_type` :

```bash
grep -o '"event_type": *"result_[a-z]*"' target/essai.json
```

```text
"event_type": "result_repaired"
```

`repaired` : le fichier n'existait pas, la méthode l'a écrit. Le dossier et le
fichier ne sont lisibles que par root :

```bash
sudo cat /etc/systemd/journald.conf.d/taille.conf
```

**À vous :** relancez le même test. Que donnera `event_type` ?

**Réponse :** `result_success`. Le fichier est déjà conforme, la méthode n'y
touche pas. Une méthode décrit un état : elle n'agit que si la machine s'en
écarte.

Enregistrez cette étape :

```bash
git add .gitignore technique.yml tests/essai.yml
git commit -m "Le fichier de taille"
```

## 🩺 Exercice 4 : le service emploie-t-il le fichier ?

**À vous :** le fichier est en place. Prédisez : journald limite-t-il déjà son
journal à 50 Mo ?

Vérifiez. journald écrit sa limite dans son propre journal à chaque démarrage :

```bash
sudo journalctl -u systemd-journald -g 'System Journal' -n 1
```

```text
... systemd-journald[342]: System Journal (/var/log/journal/3251f91dfbb04b8999b2fa8e6422423e) is 8M, max 282.5M, 274.5M free.
```

**Réponse :** non. La limite affichée est la valeur par défaut, calculée
d'après la taille du disque, donc différente chez vous. journald lit sa
configuration au démarrage, et il tournait avant que le fichier existe. Le
fichier et le service sont deux états distincts : la technique ne tient pour
l'instant que le premier.

## 🔄 Exercice 5 : relancer seulement si le fichier a changé

Ajoutez une deuxième méthode, `service_restart`, sur le service
`systemd-journald`. Elle ne doit partir que si `file_content` vient de
réparer le fichier. Une condition s'écrit ainsi :

```yaml
  - name: journald relit sa configuration
    method: service_restart
    condition: file_lines_present_<chemin>_repaired
    params:
      name: systemd-journald
```

La fiche de `file_content` donne ces noms de condition, dans « Outcome
conditions ». Dans `<chemin>`, chaque caractère qui n'est ni une lettre ni un
chiffre devient `_`.

**À vous :** complétez la condition pour le chemin
`/etc/systemd/journald.conf.d/taille.conf`, puis relancez le test et lisez les
résultats.

**Réponse :** `file_lines_present__etc_systemd_journald_conf_d_taille_conf_repaired`
(le premier `/` donne le deuxième `_`). Les résultats sont :

```text
"event_type": "result_success"
"event_type": "result_na"
```

Le fichier est conforme, donc la relance répond `result_na` : non applicable.
Relisez la limite de journald : elle n'a pas bougé.

**À vous :** `result_na` ne dit pas que le service est à jour. Il dit que le
fichier n'a pas changé à ce passage. journald était déjà en retard, et aucun
passage suivant ne le rattrapera. Trouvez comment l'en sortir.

**Réponse :** deux façons. Redémarrer le service une fois à la main, ou changer
le fichier, ce qui déclenche la relance. Ici, à la main :

```bash
sudo systemctl restart systemd-journald
sudo journalctl -u systemd-journald -g 'System Journal' -n 1
```

```text
... System Journal (/var/log/journal/3251f91dfbb04b8999b2fa8e6422423e) is 16M, max 50M, 33.9M free.
```

Enregistrez : `git commit -am "Relance si le fichier change"`.

## 🎛️ Exercice 6 : une valeur par site

Chaque site veut sa propre taille. Déclarez un paramètre au-dessus de
`items:` :

```yaml
params:
  - name: taille_max
    description: Taille maximale du journal, par exemple 50M
```

**À vous :** dans `lines`, remplacez `50M` par la valeur du paramètre. La
syntaxe est celle d'une variable : un dollar et des accolades autour du nom.

**Réponse :** `SystemMaxUse=${taille_max}`.

Écrivez un cas par site. Voici le premier, `tests/petit.yml` :

```yaml
params:
  taille_max: 30M
check:
  - sh: grep -x SystemMaxUse=30M /etc/systemd/journald.conf.d/taille.conf
```

Écrivez vous-même `tests/grand.yml`, pour `80M`. Lancez `petit`, lisez les
résultats et la limite de journald, puis faites de même avec `grand` :

```text
"event_type": "result_repaired"
"event_type": "result_repaired"
... System Journal (...) is 16M, max 30M, 13.9M free.
```

Le fichier a changé, donc la relance est partie. Avec `grand`, la limite passe
à `max 80M`. Un deuxième `grand` de suite rend `result_success` puis
`result_na`.

**À vous :** relancez maintenant l'ancien cas `essai`, qui ne donne aucune
valeur à `taille_max`. Prédisez : le test passe-t-il ? Que contient le
fichier ?

**Réponse :** le test passe, et le fichier contient la variable telle quelle :

```text
[Journal]
SystemMaxUse=${rudder_test_init.test_case[params][taille_max]}
```

journald ignore cette ligne et revient à sa limite par défaut. La
vérification `test -f` ne regardait que l'existence du fichier : elle ne
prouve rien. Une vérification utile lit la valeur, comme celles de `petit` et
`grand`. Retirez `essai.yml` (`git rm tests/essai.yml`), puis enregistrez.

## 🔐 Exercice 7 : un fichier lisible par un autre compte

journald tourne en root : il lit son fichier quels que soient ses droits.
Beaucoup de services tournent sous leur propre compte, PostgreSQL sous
`postgres` ou nginx sous `www-data`. Un fichier de configuration lisible par
root seul leur est fermé, et le service ne démarre pas.

**À vous :** sans `sudo`, affichez le fichier. Prédisez le résultat.

```bash
cat /etc/systemd/journald.conf.d/taille.conf
```

**Réponse :**

```text
cat: /etc/systemd/journald.conf.d/taille.conf: Permission denied
```

`file_content` crée le fichier en `600` et le dossier en `700`, quel que soit
votre `umask`. `stat` le montre :

```bash
sudo stat -c '%a %U:%G %n' /etc/systemd/journald.conf.d /etc/systemd/journald.conf.d/taille.conf
```

```text
700 root:root /etc/systemd/journald.conf.d
600 root:root /etc/systemd/journald.conf.d/taille.conf
```

La méthode `permissions` impose le mode, le propriétaire et le groupe d'un
fichier ou d'un dossier. Lisez sa fiche dans `rudderc lib`, puis ajoutez-la à
la fin de `items:` :

```yaml
  - name: Le fichier est lisible par tous
    method: permissions
    params:
      path: /etc/systemd/journald.conf.d/taille.conf
      mode: '644'
      owner: root
      group: root
```

Lancez `grand` et lisez les résultats :

```text
"event_type": "result_success"
"event_type": "result_na"
"event_type": "result_repaired"
```

**À vous :** le fichier est maintenant en `644`. Prédisez : `cat` sans `sudo`
l'affiche-t-il ?

**Réponse :** non, toujours `Permission denied`. Pour lire un fichier, il faut
aussi pouvoir entrer dans son dossier, et `journald.conf.d` est en `700`.

**À vous :** ajoutez une seconde méthode `permissions`, sur le dossier, en
`755`. Lancez `grand`, puis `cat` sans `sudo`.

**Réponse :** la nouvelle méthode répare le dossier, et `cat` affiche le
fichier :

```text
"event_type": "result_success"
"event_type": "result_na"
"event_type": "result_success"
"event_type": "result_repaired"
```

Il reste à le prouver dans les tests. Le compte `nobody` n'a aucun droit
particulier : s'il lit le fichier, tout le monde le peut. Ajoutez cette
vérification à `tests/petit.yml` et à `tests/grand.yml`, sous `check:` :

```yaml
  - sh: runuser -u nobody -- cat /etc/systemd/journald.conf.d/taille.conf
```

Lancez `petit`, puis `grand`. Les deux passent. Enregistrez :
`git commit -am "Des droits lisibles"`.

**À vous :** une vérification n'a de valeur que si elle sait échouer. Retirez
de `technique.yml` la méthode du dossier, fermez le dossier à la main, puis
relancez `grand` :

```bash
sudo chmod 700 /etc/systemd/journald.conf.d
sudo rudderc test -l /opt/rudder-lib/tree grand
```

**Réponse :** le test échoue, et `rudderc` donne la sortie de la commande :

```text
ERROR ... Test 'runuser -u nobody -- cat /etc/systemd/journald.conf.d/taille.conf' failed
stdout:
stderr: cat: /etc/systemd/journald.conf.d/taille.conf: Permission denied
```

Remettez la méthode avec `git restore technique.yml`, puis relancez `grand` :
elle répare le dossier, et le test passe.

## ✍️ Exercice 8 : à vous

Ajoutez à la technique une méthode de votre choix, trouvée avec `rudderc lib`.
Par exemple, que le service `systemd-journald` tourne. Écrivez la vérification
qui le prouve dans vos cas de test, lancez `petit` et `grand`, puis commitez.
`git log --oneline` doit montrer une étape par commit.

## 🧹 Nettoyage

Retirez le réglage, relancez journald et supprimez le dossier du cours :

```bash
sudo rm -r /etc/systemd/journald.conf.d
sudo systemctl restart systemd-journald
cd ~
rm -rf journal_taille
```

Depuis votre poste, vérifiez que le challenge n'est pas commencé :

```bash
dsoxlab check rudder-ecrire-une-technique
```

Le score est de 0.

## 🎯 Le challenge

Les serveurs SSH du parc doivent bannir plus longtemps les adresses qui
échouent à se connecter, avec une durée propre à chaque site. Vous l'écrivez
en technique, avec fail2ban. L'énoncé détaille ce qui est attendu :

```bash
dsoxlab challenge rudder-ecrire-une-technique
```
