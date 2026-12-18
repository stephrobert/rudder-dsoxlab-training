# Automatiser Rudder en Python avec requests

Un script qui crée un objet par l'API marche une fois. Relancé, il crée un
doublon ou échoue. Un script qu'on peut relancer à tout moment lit d'abord ce
qui existe, compare avec ce qu'il veut, et n'écrit que s'il y a un écart. Vous
allez monter un environnement Python, appeler l'API avec `requests`, gérer les
erreurs, puis écrire une fonction qui amène un groupe à l'état voulu et le
prouver dans le journal du serveur.

Page associée : [Automatiser Rudder en Python](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/api-python/).
Gardez-la ouverte : elle détaille chaque fonction du script.

## 🔧 Avant de commencer

Si vous suivez ce cours dans l'espace de formation (TUI), le lab est déjà
lancé. Sinon, lancez-le :

```bash
dsoxlab run rudder-automatiser-en-python
```

Vous êtes connecté à `web-01.lab`, avec le compte `ansible`. Le nom
`rudder.lab` s'y résout, et `python3`, `curl` et `openssl` sont installés.
L'interface web s'ouvre à l'adresse `https://10.10.150.11/rudder`, avec le
compte `admin` et le mot de passe `Admin-Rudder-Lab`.

Le cours se passe dans un dossier à part. Créez-le et placez-vous dedans :

```bash
mkdir ~/rudder-cours
cd ~/rudder-cours
```

## 🐍 Exercice 1 : créer l'environnement virtuel

Un environnement virtuel garde les bibliothèques du script à part de celles du
système. Créez-le :

```bash
python3 -m venv venv
```

**À vous :** la commande réussit-elle ? Lisez la sortie et `echo $?`.

**Réponse :** non. Le code de retour vaut 1, et le message dit pourquoi :

```text
The virtual environment was not created successfully because ensurepip is not
available.  On Debian/Ubuntu systems, you need to install the python3-venv
package using the following command.

    apt install python3.13-venv
```

Debian livre le module `venv` sans `pip`. Installez le paquet, puis relancez
la même commande : elle complète le dossier `venv` laissé par l'échec.

```bash
sudo apt install -y python3-venv
python3 -m venv venv
venv/bin/pip install requests==2.34.2
```

La dernière ligne de `pip` donne :

```text
Successfully installed certifi-2026.11.20 charset_normalizer-3.5.3 idna-3.22 requests-2.34.2 urllib3-2.8.1
```

`requests` tire quatre dépendances. La version est fixée : le script se
comportera de la même façon la nuit prochaine et dans six mois.

## 🔑 Exercice 2 : le jeton et le certificat

Dans l'interface, ouvrez **Users & access**, puis **API accounts**. Créez un
compte `cours-python` en `Full access`, avec une date de fin à une semaine.
Copiez le jeton.

Le script lira le jeton dans une variable d'environnement. Rangez-le sans
qu'il s'affiche ni passe dans l'historique :

```bash
read -rs RUDDER_TOKEN
export RUDDER_TOKEN
```

`read -rs` attend une ligne sans l'afficher. Collez le jeton, puis Entrée.

**À vous :** comment vérifier que la variable contient bien le jeton, sans
l'afficher ?

**Réponse :** affichez sa longueur :

```bash
echo ${#RUDDER_TOKEN}
```

Un jeton Rudder fait 32 caractères. Un autre nombre veut dire qu'un caractère
manque ou qu'un espace s'est collé avec.

Copiez le certificat du serveur, que `requests` utilisera pour le vérifier :

```bash
scp rudder.lab:/opt/rudder/etc/ssl/server.cert rudder.pem
```

Le lab précédent montre comment comparer son empreinte avec celle du serveur.

## 🚫 Exercice 3 : une erreur HTTP ne lève rien

Écrivez `groupes.py` :

```python
"""Lit la liste des groupes."""
import os

import requests

API = "https://rudder.lab/rudder/api/24"
ENTETES = {"X-API-Token": os.environ["RUDDER_TOKEN"]}

r = requests.get(f"{API}/groups", headers=ENTETES, verify="rudder.pem", timeout=10)
print("code HTTP :", r.status_code)
print("fin du script")
```

Lancez-le avec un faux jeton. La variable ne vaut que pour cette commande :

```bash
RUDDER_TOKEN=faux venv/bin/python groupes.py
echo $?
```

**À vous :** que vaut le code de retour ? Qu'en conclut un `cron` qui lance ce
script chaque nuit ?

**Réponse :** le script affiche `code HTTP : 401`, puis `fin du script`, et sort
en 0. `requests` rend la réponse, quel que soit son code. Le `cron` croit que
tout s'est bien passé.

Ajoutez, juste après l'appel :

```python
r.raise_for_status()
```

Relancez avec le faux jeton. Le script s'arrête sur une trace qui finit par :

```text
requests.exceptions.HTTPError: 401 Client Error: Unauthorized for url: https://rudder.lab/rudder/api/24/groups
```

Le code de retour vaut 1, et `fin du script` ne s'affiche plus. Relancez sans
préfixe, avec votre vrai jeton : `code HTTP : 200`.

## ⚖️ Exercice 4 : comparer ce qui existe avec ce qu'on veut

Le serveur renvoie bien plus de champs qu'on n'en écrit : un identifiant, des
dates, des valeurs par défaut. On ne compare donc pas deux objets entiers. On
vérifie que chaque champ voulu se retrouve dans l'objet réel. Écrivez
`contient.py` :

```python
def contient(reel, voulu):
    if isinstance(voulu, dict):
        return isinstance(reel, dict) and all(k in reel and contient(reel[k], v) for k, v in voulu.items())
    if isinstance(voulu, list) and isinstance(reel, list):
        return all(any(contient(r, v) for r in reel) for v in voulu)
    return reel == voulu


reel = {"id": "r1", "displayName": "Regle du cours", "enabled": True, "directives": ["d1", "d2"]}
print(contient(reel, {"displayName": "Regle du cours", "directives": ["d1"]}))
print(contient(reel, {"displayName": "Regle du cours", "directives": ["d3"]}))
print(contient(reel, {"displayName": "Regle du cours", "enabled": False}))
```

**À vous :** prédisez les trois lignes avant de lancer
`venv/bin/python contient.py`.

**Réponse :** `True`, `False`, `False`. La première est vraie alors que la
règle porte aussi `d2` : `contient` vérifie que ce qu'on veut est présent, pas
qu'il n'y a rien d'autre. Une directive ajoutée à la main ne sera pas vue. Si
le « rien d'autre » compte, il faut le tester à part.

## 🔁 Exercice 5 : un groupe qu'on peut relancer

Écrivez `groupe.py`. Il lit les groupes, cherche celui qui porte le nom voulu,
puis le crée, le corrige ou le laisse. Deux endroits sont à compléter, marqués
`…` :

```python
"""Amène le groupe du cours à l'état voulu."""
import os
import sys

import requests

API = "https://rudder.lab/rudder/api/24"

session = requests.Session()
session.headers["X-API-Token"] = os.environ["RUDDER_TOKEN"]
session.verify = "rudder.pem"


def appel(methode, chemin, corps=None):
    r = session.request(methode, API + chemin, json=corps, timeout=10)
    if not r.ok:
        sys.exit(f"{methode} {chemin} : HTTP {r.status_code}")
    return r.json()["data"]


def contient(reel, voulu):
    if isinstance(voulu, dict):
        return isinstance(reel, dict) and all(k in reel and contient(reel[k], v) for k, v in voulu.items())
    if isinstance(voulu, list) and isinstance(reel, list):
        return all(any(contient(r, v) for r in reel) for v in voulu)
    return reel == voulu


def assure(sorte, voulu):
    trouves = [o for o in appel("GET", "/" + sorte)[sorte] if o["displayName"] == voulu["displayName"]]
    if not trouves:
        identifiant = appel("PUT", "/" + sorte, voulu)[sorte][0]["id"]
        print(sorte, ": créé", identifiant)
        return identifiant
    identifiant = trouves[0]["id"]
    if …:
        print(sorte, ": déjà conforme", identifiant)
    else:
        appel("…", f"/{sorte}/{identifiant}", voulu)
        print(sorte, ": corrigé", identifiant)
    return identifiant


assure("groups", {
    "displayName": "Groupe du cours",
    "dynamic": True,
    "query": {"select": "node", "composition": "and", "where": [
        {"objectType": "node", "attribute": "nodeHostname", "comparator": "eq", "value": "web-01.lab"}]},
})
```

**À vous :** quelle condition dit que l'objet trouvé est déjà conforme ? Et
quelle méthode HTTP modifie un objet existant, sans changer son identifiant ?

**Réponse :** la condition est `contient(trouves[0], voulu)`, la fonction de
l'exercice 4. La méthode est `POST` sur l'identifiant de l'objet : `PUT` sur
`/groups` en créerait un second. Les deux lignes complétées sont donc
`if contient(trouves[0], voulu):` et
`appel("POST", f"/{sorte}/{identifiant}", voulu)`.

Lancez-le deux fois :

```bash
venv/bin/python groupe.py
venv/bin/python groupe.py
```

La première fois affiche `groups : créé` suivi de l'identifiant. La seconde
affiche `groups : déjà conforme` avec le même identifiant. `sys.exit` avec un
message sort en 1 : avec un faux jeton, le script affiche `GET /groups : HTTP 401`
et s'arrête avant d'écrire quoi que ce soit.

« Déjà conforme » est ce que le script dit. Le serveur, lui, note chaque appel
dans son journal. Ouvrez un second terminal sur `rudder.lab` (`ssh rudder.lab`)
et comptez les écritures reçues par l'API :

```bash
sudo grep -c 'POST /rudder/api' /var/log/rudder/apache2/access.log
```

Le journal appartient à `root`. Avant sa première rotation, il est en `0644`
(`root:root`). Après, il passe en `0640` (`root:adm`) et la lecture sans `sudo`
est refusée. Avec `sudo`, la commande marche dans les deux cas. Notez le
nombre.

Simulez maintenant un écart. Dans `groupe.py`, remplacez `"dynamic": True` par
`"dynamic": False`, et lancez le script deux fois.

**À vous :** que dit chaque passage, et de combien le compteur augmente-t-il
après chacun ?

**Réponse :** le premier passage affiche `groups : corrigé`, et le compteur
gagne 1. La dernière ligne `POST` du journal montre l'appel, avec le client
`python-requests/2.34.2` :

```text
"POST /rudder/api/24/groups/<identifiant> HTTP/1.1" 200 1248 "-" "python-requests/2.34.2"
```

Le second passage affiche `groups : déjà conforme`, et le compteur ne bouge
pas. Remettez `"dynamic": True` et relancez une fois, pour revenir au groupe
dynamique.

## 📊 Exercice 6 : lire l'état de chaque machine

Écrivez `etats.py` :

```python
"""Conformité de chaque machine, avec ses règles."""
import os

import requests

API = "https://rudder.lab/rudder/api/24"
ENTETES = {"X-API-Token": os.environ["RUDDER_TOKEN"]}

r = requests.get(f"{API}/nodes/compliance", params={"level": 2}, headers=ENTETES, verify="rudder.pem", timeout=10)
r.raise_for_status()
for n in r.json()["data"]["nodes"]:
    print(n["name"], …)
```

**À vous :** complétez le `print`. Après le nom, il doit afficher la
conformité (champ `compliance`), son détail (champ `complianceDetails`), puis
le nombre de règles suivi du mot `règle(s)`. Le champ `rules` est absent quand
aucune règle ne touche la machine.

**Réponse :**

```python
    print(n["name"], n["compliance"], n["complianceDetails"], len(n.get("rules", [])), "règle(s)")
```

`n.get("rules", [])` rend une liste vide quand le champ manque, là où
`n["rules"]` lèverait une erreur.

Lancez-le : `venv/bin/python etats.py`. Chaque machine affiche `0.0 {} 0 règle(s)`.

**À vous :** une conformité de `0.0`, est-ce une machine en échec ?

**Réponse :** non. `complianceDetails` est vide et aucune règle ne touche la
machine : il n'y a rien à mesurer. Le nombre seul ne suffit pas. Un rapport doit
lire les détails pour distinguer « rien à rapporter » d'une machine en erreur,
ou d'une machine qui n'a pas encore joué sa politique.

## 🧹 Nettoyage

Dans l'interface, supprimez le groupe `Groupe du cours` (menu **Node
management**, puis **Groups**) et le compte API `cours-python`. Sur
`web-01.lab`, oubliez le jeton et retirez le dossier du cours :

```bash
unset RUDDER_TOKEN
cd
rm -r ~/rudder-cours
```

Le paquet `python3-venv` reste installé : il sert au challenge. Depuis votre
poste, vérifiez que le challenge n'est pas commencé :

```bash
dsoxlab check rudder-automatiser-en-python
```

Le score est de 0.

## 🎯 Le challenge

Un serveur de cache doit recevoir son fichier de configuration, par un script
qu'on peut relancer chaque nuit. L'énoncé détaille ce qui est attendu :

```bash
dsoxlab challenge rudder-automatiser-en-python
```
