# Remettre une règle supprimée et sauvegarder le serveur Rudder

Une règle supprimée ne défait rien sur les machines : ce qu'elle a posé reste en
place, mais plus personne ne le surveille. Vous allez retrouver qui a supprimé
une règle, la remettre sans perdre le travail fait ensuite, puis protéger le
serveur par une sauvegarde chiffrée et copiée ailleurs.

Page associée : [Exploiter le serveur Rudder](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/exploiter-serveur/).
Gardez-la ouverte : elle donne chaque commande de la sauvegarde.

## 🔧 Avant de commencer

Si vous suivez ce cours dans l'espace de formation (TUI), le lab est déjà
lancé. Sinon, lancez-le :

```bash
dsoxlab run rudder-sauvegarder-restaurer
```

Vous êtes connecté à `rudder.lab`. L'interface web s'ouvre à l'adresse
`https://10.10.150.11/rudder`, avec le compte `admin` et le mot de passe
`Admin-Rudder-Lab`.

Dans l'interface, les règles `Message d'équipe` et `Bannière de connexion`
servent au challenge. N'y touchez pas pendant le cours. Le groupe
`Serveurs web` contient `web-01.lab` et `web-02.lab`.

## ⏸️ Exercice 1 : désactiver une règle et regarder la machine

Dans **Configurations**, puis **Directives**, créez une directive nommée
`essai exploitation` avec la technique **File content**. Remplissez l'onglet
**Parameters** :

| Champ | Valeur |
|---|---|
| Full path of the file to manage | `/etc/essai-exploitation.conf` |
| Replace content | à cocher |
| Content of the file | `version 1` |

Créez ensuite la règle `Essai exploitation`, qui applique cette directive au
groupe `Serveurs web`. Relevez son identifiant : c'est la suite de caractères
après `/rule/` dans l'adresse de sa page.

Connectez-vous à `web-02.lab`, recevez la règle et lisez le fichier :

```bash
ssh web-02.lab
sudo rudder agent update
sudo rudder agent run
cat /etc/essai-exploitation.conf
```

**Réponse :** `version 1`.

Une règle peut s'arrêter sans être supprimée. Sur la page de la règle
`Essai exploitation`, ouvrez le menu **Actions**, choisissez **Disable**, puis
confirmez avec le bouton **Disable** de la fenêtre. Sur `web-02.lab`, recevez
le changement, puis modifiez le fichier à la main :

```bash
sudo rudder agent update
echo modifie | sudo tee /etc/essai-exploitation.conf
```

**À vous :** un run va-t-il remettre `version 1` ? Lancez-le, puis relisez le
fichier.

**Réponse :** non, le fichier affiche `modifie`. Une règle désactivée ne tient
plus rien, comme une règle supprimée, et le run ne signale rien.

Si le fichier affiche de nouveau `version 1`, l'agent a reçu les politiques
d'avant la désactivation : le serveur les prépare encore. Attendez une minute,
puis recommencez `update`, la modification et le run.

## 🔍 Exercice 2 : lire ce qu'une modification a changé

Ouvrez **Configurations**, puis **Change logs**. Le journal liste aussi la
suppression de la règle `Consignes d'exploitation` par le compte
`script-nocturne`. Elle appartient au challenge : ne l'ouvrez pas pour la
restaurer pendant le cours. Sinon le challenge démarre à moitié fait, et le
contrôle de fin de cours ne donne pas 0.

**À vous :** trouvez la ligne de votre désactivation. Qui en est l'auteur, et
qu'est-ce qui a changé ?

**Réponse :** `admin`, sur la ligne « Rule Essai exploitation modified ».
Cliquez dessus : l'encadré **Activation status** montre l'ancienne valeur
`true` sur fond rouge et la nouvelle, `false`, sur fond vert. L'heure de la
ligne est celle du serveur, en UTC : l'en-tête de la page l'écrit (« dates in
server time (Etc/UTC) »).

Le dépôt Git du serveur garde le même changement. Revenez sur `rudder.lab`
avec `exit`. Le dépôt appartient au compte `rudder-webapp` : lancez Git sous ce
compte, et affichez le dernier commit avec la liste des fichiers touchés :

```bash
sudo -u rudder-webapp git -C /var/rudder/configuration-repository show --stat HEAD
```

**À vous :** quel fichier a changé, et de combien de lignes ?

**Réponse :** un seul, `rules/<identifiant>.xml`, avec l'identifiant relevé à
l'exercice 1 : une ligne ajoutée, une ligne retirée. Relancez la commande sans
`--stat` pour lire ces deux lignes : `<isEnabled>true</isEnabled>` est devenu
`<isEnabled>false</isEnabled>`.

## ↩️ Exercice 3 : remettre la règle dans l'état d'avant

Dans **Change logs**, cliquez sur la ligne « Rule Essai exploitation
modified », pas sur celle de `Consignes d'exploitation`. L'encadré
« Restore previous state of item » propose l'état `Before`, c'est-à-dire la
règle avant votre modification. Cliquez sur **Restore**, puis sur **Confirm**.

**À vous :** comment vérifier que la machine est de nouveau tenue ?

**Réponse :** sur `web-02.lab`, recevez les politiques et lancez un run, puis
relisez le fichier. Il affiche de nouveau `version 1` : la règle est active, et
le run a réparé le fichier. S'il affiche encore `modifie`, attendez une minute
et recommencez `update` puis le run.

La restauration n'a touché que cette règle : le reste de la configuration est
resté tel quel.

Revenez sur `rudder.lab` avec `exit`.

## 🔒 Exercice 4 : créer des fichiers que seul root lit

Une sauvegarde contient la clé privée du serveur et des mots de passe en clair.
Elle doit être protégée dès la création de chaque fichier. Ouvrez une session
`root` et créez un dossier d'essai :

```bash
sudo -i
mkdir /root/essai
cd /root/essai
```

Créez un premier fichier et lisez ses droits :

```bash
touch sans-umask
ls -l sans-umask
```

**À vous :** un autre compte peut-il lire ce fichier ?

**Réponse :** oui, les droits commencent par `-rw-r--r--` : le groupe et les
autres comptes ont le droit de lecture.

Réglez maintenant le masque de création, puis créez un second fichier :

```bash
umask 077
touch avec-umask
ls -l avec-umask
```

Les droits commencent par `-rw-------` : seul `root` lit ce fichier. Le masque
vaut pour toute la session : tout ce que vous créez ensuite est protégé.

## 📦 Exercice 5 : archiver une partie du serveur, et la relire

Dans la même session `root`, archivez le dossier des réglages de Rudder :

```bash
tar -C /opt/rudder -zcf etc.tar.gz etc/
ls -l etc.tar.gz
```

**À vous :** comment vérifier que l'archive contient bien les mots de passe du
serveur, sans l'extraire ?

**Réponse :** en listant son contenu :

```bash
tar -tzf etc.tar.gz
```

La liste contient `etc/rudder-passwords.conf`. Une archive qui existe n'est pas
forcément une archive bonne : relisez toujours ce que vous avez sauvegardé.

## 🔐 Exercice 6 : chiffrer, copier, ouvrir ailleurs

Chiffrez l'archive avec un mot de passe :

```bash
gpg --symmetric etc.tar.gz
```

Saisissez `Essai-Lab` dans les deux champs (passez de l'un à l'autre avec
`Tab`). Le fichier `etc.tar.gz.gpg` est créé.

`root` n'a pas de clé SSH. Passez le fichier au compte `ansible`, puis copiez-le
depuis ce compte :

```bash
cp etc.tar.gz.gpg /home/ansible/
chown ansible:ansible /home/ansible/etc.tar.gz.gpg
exit
scp ~/etc.tar.gz.gpg web-02.lab:
```

Sur `web-02.lab`, essayez d'abord un mauvais mot de passe :

```bash
ssh web-02.lab
gpg --decrypt --output essai.tar.gz etc.tar.gz.gpg
```

**À vous :** que répond `gpg` si vous saisissez `mauvais` ?

**Réponse :** `decryption failed: Bad session key`, et aucun fichier n'est
créé. Relancez la commande avec `Essai-Lab`, puis listez l'archive comme à
l'exercice 5. La liste est la même que sur le serveur. C'est la seule preuve
qu'une copie sert : elle s'ouvre sur une autre machine.

## 🧹 Nettoyage

Dans l'interface, supprimez d'abord la règle `Essai exploitation`, puis la
directive `essai exploitation`. Sans règle, plus rien ne recrée le fichier
d'essai.

Sur `web-02.lab`, où vous êtes, recevez ce changement et retirez vos fichiers :

```bash
sudo rudder agent update
rm etc.tar.gz.gpg essai.tar.gz
sudo rm /etc/essai-exploitation.conf
exit
```

Faites de même sur `web-01.lab` :

```bash
ssh web-01.lab
sudo rudder agent update
sudo rm /etc/essai-exploitation.conf
exit
```

Sur `rudder.lab`, retirez le dossier d'essai et la copie :

```bash
sudo rm -r /root/essai
rm ~/etc.tar.gz.gpg
```

Depuis votre poste, vérifiez que le challenge n'est pas commencé :

```bash
dsoxlab check rudder-sauvegarder-restaurer
```

Le score est de 0.

## 🎯 Le challenge

Une règle a disparu cette nuit, et le serveur n'a jamais été sauvegardé.
L'énoncé détaille ce qui est attendu :

```bash
dsoxlab challenge rudder-sauvegarder-restaurer
```
