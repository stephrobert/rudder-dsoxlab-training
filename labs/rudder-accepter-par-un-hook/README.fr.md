# Accepter une machine Rudder avec un hook

Une machine qui s'enregistre auprès de Rudder reste en attente jusqu'à ce que
quelqu'un l'accepte. Un hook est un script que Rudder lance quand l'inventaire
d'une machine en attente arrive. Vous allez lire l'exemple livré avec Rudder et
y trouver la faille, calculer l'empreinte du certificat d'un agent de deux
façons, chercher dans une liste « empreinte nom », et voir ce qu'un hook laisse
dans le journal du serveur.

Page associée : [Accepter une machine Rudder avec un hook](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/accepter-par-un-hook/).
Gardez-la ouverte : elle donne le hook complet.

## 🔧 Avant de commencer

Si vous suivez ce cours dans l'espace de formation (TUI), le lab est déjà
lancé. Sinon, lancez-le :

```bash
dsoxlab run rudder-accepter-par-un-hook
```

Vous êtes connecté à `rudder.lab`. `web-01.lab` et `web-02.lab` viennent d'être
réinstallées et attendent d'être acceptées. Depuis le serveur, `ssh web-01.lab`
et `ssh web-02.lab` ouvrent une session sur elles. L'interface web s'ouvre à
l'adresse `https://10.10.150.11/rudder`, avec le compte `admin` et le mot de
passe `Admin-Rudder-Lab`.

N'acceptez aucune machine pendant le cours : c'est le travail du challenge.

## ⏸️ Exercice 1 : lire le dossier des hooks

Les hooks d'acceptation vivent dans un dossier du serveur. Listez-le :

```bash
ls -l /opt/rudder/etc/hooks.d/node-inventory-received-pending/
```

La sortie montre trois fichiers : `auto-accept-nodes.example`, `hook-template`
et `readme.adoc`.

**À vous :** Rudder lance-t-il l'un de ces fichiers quand un inventaire arrive ?

**Réponse :** non. Leurs droits commencent par `-rw-r--r--` : aucun n'est
exécutable. Un hook doit appartenir à `root` et être exécutable, sinon Rudder
l'ignore, sans aucune trace.

## 🔍 Exercice 2 : trouver la faille de l'exemple

L'exemple livré accepte une machine qui porte la propriété `accept` avec la
valeur `auto-accept`. Il choisit cette propriété avec la ligne `jq`
`select(.name = "accept")`. Rejouez-la sur une liste de deux propriétés :

```bash
echo '[{"name":"site","value":"lyon"},{"name":"accept","value":"auto-accept"}]' | jq -c '.[] | select(.name = "accept")'
```

**À vous :** combien de propriétés la ligne garde-t-elle ? Corrigez-la pour
qu'elle ne garde que `accept`.

**Réponse :** elle garde les deux. En `jq`, `=` affecte une valeur, il ne
compare pas. Le filtre corrigé utilise `==` :

```bash
echo '[{"name":"site","value":"lyon"},{"name":"accept","value":"auto-accept"}]' | jq -c '.[] | select(.name == "accept")'
```

La sortie ne contient plus que `{"name":"accept","value":"auto-accept"}`. Même
corrigé, le critère reste faible : la propriété vient de la machine elle-même,
et n'importe quelle machine peut se déclarer `accept=auto-accept`.

## 🐚 Exercice 3 : `sh` n'est pas `bash`

L'exemple commence par `#!/bin/sh`. Sur Debian 13, `sh` est `dash`. Essayez un
test écrit avec `==` :

```bash
sh -c '[ "a" == "a" ] && echo oui'
```

**À vous :** que répond `dash`, et comment écrire le même test pour lui ?

**Réponse :** `sh: 1: [: a: unexpected operator`, et rien ne s'affiche. `dash`
connaît `=`, pas `==`. `sh -c '[ "a" = "a" ] && echo oui'` affiche `oui`.
Écrivez vos hooks en `#!/bin/bash` si vous utilisez la syntaxe de `bash`.

## 🔑 Exercice 4 : lire l'empreinte d'un agent de deux façons

L'empreinte du certificat de l'agent est ce que la machine prouve en signant
son inventaire. Elle se lit sur la machine, et par l'API.

Dans l'interface, ouvrez **Users & access**, puis **API accounts**. Créez un
compte `cours-hook`, en `Read only`, avec une date de fin à une semaine. Sur
`rudder.lab`, rangez son jeton comme dans la leçon sur l'API : créez le fichier
vide, puis collez la ligne `X-API-Token: <jeton>` avec `vi`.

```bash
install -m 600 /dev/null entete-cours
vi entete-cours
```

Copiez le certificat du serveur, puis lisez la liste des machines en attente,
avec tout leur détail :

```bash
install -m 644 /opt/rudder/etc/ssl/server.cert rudder.pem
curl --cacert rudder.pem -H @entete-cours -o attente.json 'https://rudder.lab/rudder/api/24/nodes/pending?include=full'
jq -r '.data.nodes[].hostname' attente.json
```

La sortie donne `web-01.lab` et `web-02.lab`. Extrayez le certificat de
`web-01.lab`, puis calculez son empreinte :

```bash
jq -r '.data.nodes[] | select(.hostname == "web-01.lab") | .managementTechnologyDetails.cfengineKeys[0]' attente.json > agent-web-01.pem
openssl x509 -in agent-web-01.pem -noout -fingerprint -sha256
```

**À vous :** quelle commande lance-t-on sur `web-01.lab` pour obtenir la même
empreinte ?

**Réponse :** la même commande `openssl`, sur le certificat de l'agent :

```bash
ssh web-01.lab sudo openssl x509 -in /opt/rudder/etc/ssl/agent.cert -noout -fingerprint -sha256
```

Les deux lignes sont identiques. C'est cette comparaison que le hook fait à
chaque inventaire.

## 📝 Exercice 5 : comparer une ligne entière

Le hook cherche l'empreinte dans une liste avec `grep -qxF` : texte exact,
ligne entière. Écrivez une liste d'essai qui garde le préfixe de `openssl` :

```bash
printf 'sha256 Fingerprint=AA:BB\n' > essai-liste
grep -qxF 'AA:BB' essai-liste
echo $?
```

**À vous :** que vaut le code de sortie, et pourquoi ?

**Réponse :** `1` : la ligne de la liste est `sha256 Fingerprint=AA:BB`, pas
`AA:BB`. Écrivez la liste sans le préfixe. Dans le hook, la ligne de `openssl`
perd son préfixe avec `${LIGNE#*=}`, qui retire tout jusqu'au premier `=` :

```bash
LIGNE='sha256 Fingerprint=AA:BB'
echo "${LIGNE#*=}"
```

La sortie est `AA:BB`.

## 📋 Exercice 6 : chercher dans une liste à deux colonnes

Une liste de machines attendues porte souvent deux colonnes : l'empreinte,
une espace, puis le nom. Écrivez une liste d'essai de deux lignes :

```bash
printf 'AA:11 db-01.lab\nBB:22 db-02.lab\n' > equipe.txt
```

`awk` découpe chaque ligne sur les espaces : `$1` est la première colonne,
`$2` la deuxième. Affichez la première colonne :

```bash
awk '{print $1}' equipe.txt
```

La sortie donne `AA:11` puis `BB:22`.

**À vous :** complétez la commande `awk '{print …}' equipe.txt` pour
n'afficher que les noms.

**Réponse :** `awk '{print $2}' equipe.txt` affiche `db-01.lab` puis
`db-02.lab`.

Une machine `db-09.lab` se présente avec l'empreinte `BB:22`. Cherchez cette
empreinte dans la première colonne seulement :

```bash
awk '$1 == "BB:22"' equipe.txt
```

La sortie est `BB:22 db-02.lab` : l'empreinte est connue, mais sous un autre
nom. Un hook qui ne regarde que la première colonne accepterait `db-09.lab`.

**À vous :** écrivez une commande `grep -xF` qui cherche la ligne entière
« empreinte nom » de `db-09.lab`, puis lisez son code de sortie avec
`echo $?`. Refaites-la pour `db-02.lab`.

**Réponse :** pour `db-09.lab`, `grep` n'affiche rien et le code vaut `1` :

```bash
grep -xF 'BB:22 db-09.lab' equipe.txt
echo $?
```

Pour `db-02.lab`, `grep -xF 'BB:22 db-02.lab' equipe.txt` affiche
`BB:22 db-02.lab`, et le code vaut `0`. Avec `-x`, l'empreinte et le nom
doivent être ensemble sur la même ligne.

## 📜 Exercice 7 : voir la trace d'un hook qui refuse

Un hook qui finit en `0` ne laisse rien dans le journal du serveur. Un hook qui
finit en `32` y écrit un avertissement. Posez un hook d'essai qui refuse
toujours :

```bash
sudo install -m 755 /dev/null /opt/rudder/etc/hooks.d/node-inventory-received-pending/05-essai
sudo vi /opt/rudder/etc/hooks.d/node-inventory-received-pending/05-essai
```

Écrivez-y ces trois lignes :

```bash
#!/bin/bash
echo "essai : $RUDDER_NODE_HOSTNAME"
exit 32
```

Faites renvoyer son inventaire à `web-01.lab`, puis cherchez la trace :

```bash
ssh web-01.lab sudo rudder agent inventory
sudo grep -A1 'Exit code=32' /var/log/rudder/webapp/webapp.log | tail -2
```

**À vous :** que contiennent les deux lignes trouvées ?

**Réponse :** deux avertissements `WARN`. Le premier donne le code et le hook :
`Exit code=32 for hook:` suivi du chemin de `05-essai`. Le second recopie la
sortie du hook : `-> stdout : essai : web-01.lab`. Si `grep` ne trouve rien,
attendez quelques secondes que le serveur traite l'inventaire, puis
relancez-le. Retirez ensuite le hook d'essai :

```bash
sudo rm /opt/rudder/etc/hooks.d/node-inventory-received-pending/05-essai
```

## 🧹 Nettoyage

Dans l'interface, supprimez le compte `cours-hook`. Sur `rudder.lab`, retirez
les fichiers du cours :

```bash
rm entete-cours attente.json agent-web-01.pem essai-liste equipe.txt
```

Gardez `rudder.pem` : il peut servir au challenge. Vérifiez que le dossier des hooks
ne contient plus que les trois fichiers livrés :

```bash
ls /opt/rudder/etc/hooks.d/node-inventory-received-pending/
```

Depuis votre poste, vérifiez que le challenge n'est pas commencé :

```bash
dsoxlab check rudder-accepter-par-un-hook
```

Le score est de 0.

## 🎯 Le challenge

Une seule des deux machines est attendue. Votre hook doit l'accepter, et
laisser l'autre en attente. L'énoncé détaille ce qui est attendu :

```bash
dsoxlab challenge rudder-accepter-par-un-hook
```
