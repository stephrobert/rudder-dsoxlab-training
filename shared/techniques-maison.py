#!/usr/bin/env python3
"""Dépose ou retire des techniques maison, pour les labs du module techniques.

Joué en root sur le serveur, par `ansible.builtin.script`, avec le jeton
système. Actions :

- `techniques-maison.py retirer ID [ID...]` : supprime les règles et les
  directives qui emploient la technique, puis chacune de ses versions
  (`?force=true`). Supprimer une seule version fait disparaître toute la
  technique de l'API en laissant les autres dossiers sur le disque : on les
  supprime donc toutes. Un dossier qui resterait quand même est retiré du
  dépôt Git du serveur, puis la bibliothèque est relue ;
- `techniques-maison.py deposer DOSSIER` : construit la technique de DOSSIER
  avec le rudderc du serveur, refait l'archive avec une entrée `technique.yml`
  (le serveur accepte l'entrée `technique` de rudderc sans rien écrire), la
  dépose, puis vérifie que la version est listée ;
- `techniques-maison.py regle REGLE GROUPE MACHINE ID VERSION DIRECTIVE
  NOM=VALEUR...` : crée le groupe dynamique GROUPE (nom d'hôte égal à MACHINE),
  la directive DIRECTIVE sur ID en VERSION avec ses paramètres nommés, et la
  règle REGLE qui les relie, active ;
- `techniques-maison.py compte NOM JOURS [ro|rw]` : retire le compte API NOM
  s'il existe, puis le recrée pour JOURS jours, en écriture par défaut, en
  lecture seule avec `ro`. La dernière ligne de la
  sortie porte son jeton : la tâche Ansible qui l'appelle doit être `no_log`.

Dernière ligne de la sortie, sauf pour `compte` : `changed=<nombre d'objets
touchés>`.
"""

from __future__ import annotations

import json
import os
import shutil
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile

API = "https://localhost/rudder/api/latest"
JETON = "/var/rudder/run/api-token-header"
DEPOT = "/var/rudder/configuration-repository"
MAISON = f"{DEPOT}/techniques/ncf_techniques"
RUDDERC = "/opt/rudder/bin/rudderc"


def _appel(methode: str, chemin: str, corps: dict | None = None, archive: str | None = None) -> dict:
    with open(JETON, encoding="utf-8") as f:
        nom, _, valeur = f.read().strip().partition(":")
    donnees = None
    requete = urllib.request.Request(f"{API}{chemin}", method=methode)
    if archive is not None:
        limite = "----limite-techniques-maison"
        with open(archive, "rb") as f:
            contenu = f.read()
        donnees = (
            f"--{limite}\r\nContent-Disposition: form-data; name=\"archive\"; "
            f"filename=\"{os.path.basename(archive)}\"\r\nContent-Type: application/zip\r\n\r\n"
        ).encode() + contenu + f"\r\n--{limite}--\r\n".encode()
        requete.add_header("Content-Type", f"multipart/form-data; boundary={limite}")
    elif corps is not None:
        requete.add_header("Content-Type", "application/json")
        donnees = json.dumps(corps).encode("utf-8")
    requete.add_header(nom.strip(), valeur.strip())
    contexte = ssl.create_default_context()
    contexte.check_hostname = False
    contexte.verify_mode = ssl.CERT_NONE
    try:
        with urllib.request.urlopen(requete, data=donnees, context=contexte, timeout=120) as reponse:
            resultat = json.load(reponse)
    except urllib.error.HTTPError as erreur:
        raise SystemExit(f"{methode} {chemin} : HTTP {erreur.code} {erreur.read().decode()[:300]}") from None
    if resultat.get("result") != "success":
        raise SystemExit(f"{methode} {chemin} : {resultat.get('errorDetails', resultat)}")
    return resultat["data"]


def _versions(technique: str) -> list[str]:
    return [t["version"] for t in _appel("GET", f"/techniques/{technique}")["techniques"]]


def _git(*args: str) -> None:
    subprocess.run(["git", "-c", "safe.directory=*", "-C", DEPOT, *args], check=True, capture_output=True)


def retirer(techniques: list[str]) -> int:
    touches = 0
    for technique in techniques:
        directives = [d for d in _appel("GET", "/directives")["directives"] if d["techniqueName"] == technique]
        ids = {d["id"] for d in directives}
        for regle in _appel("GET", "/rules")["rules"]:
            if not regle.get("system") and set(regle.get("directives", [])) & ids:
                _appel("DELETE", f"/rules/{regle['id']}")
                print(f"règle supprimée : {regle['displayName']}")
                touches += 1
        for directive in directives:
            _appel("DELETE", f"/directives/{directive['id']}")
            print(f"directive supprimée : {directive['displayName']}")
            touches += 1
        for version in _versions(technique):
            _appel("DELETE", f"/techniques/{technique}/{version}?force=true")
            print(f"technique supprimée : {technique} {version}")
            touches += 1
        dossier = f"{MAISON}/{technique}"
        if os.path.isdir(dossier):
            _git("rm", "-r", "-q", "--ignore-unmatch", f"techniques/ncf_techniques/{technique}")
            shutil.rmtree(dossier, ignore_errors=True)
            _git("commit", "-q", "--allow-empty", "-m", f"Retrait de la technique {technique}",
                 "--author", "lab <lab@rudder.lab>")
            _appel("POST", "/system/reload/techniques")
            print(f"dossiers restants retirés : {technique}")
            touches += 1
    return touches


def deposer(dossier: str) -> int:
    travail = tempfile.mkdtemp(prefix="technique-")
    try:
        shutil.copy(os.path.join(dossier, "technique.yml"), travail)
        construction = subprocess.run([RUDDERC, "build", "--export"], check=False, cwd=travail, capture_output=True, text=True)
        if construction.returncode != 0:
            raise SystemExit(f"rudderc build : {construction.stdout}{construction.stderr}")
        cible = os.path.join(travail, "target")
        source = next(os.path.join(cible, f) for f in os.listdir(cible) if f.endswith(".zip"))
        archive = os.path.join(travail, "depot.zip")
        technique = version = ""
        with zipfile.ZipFile(source) as entree, zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as sortie:
            for info in entree.infolist():
                nom = info.filename
                if nom.endswith("/technique"):
                    technique, version = nom.split("/")[-3:-1]
                    nom += ".yml"
                sortie.writestr(nom, entree.read(info.filename))
        _appel("POST", "/archives/import", archive=archive)
        for _ in range(10):
            if version in _versions(technique):
                print(f"technique déposée : {technique} {version}")
                return 1
            time.sleep(2)
        raise SystemExit(f"{technique} {version} n'est pas listée après le dépôt")
    finally:
        shutil.rmtree(travail, ignore_errors=True)


def regle(nom_regle: str, nom_groupe: str, machine: str, technique: str, version: str,
          nom_directive: str, valeurs: list[str]) -> int:
    groupe = _appel("PUT", "/groups", {
        "displayName": nom_groupe,
        "category": "GroupRoot",
        "dynamic": True,
        "enabled": True,
        "query": {"select": "node", "composition": "and", "where": [
            {"objectType": "node", "attribute": "nodeHostname", "comparator": "eq", "value": machine},
        ]},
    })["groups"][0]["id"]
    # Sans ce recalcul, un groupe créé par l'API reste vide plusieurs minutes.
    if not _appel("GET", f"/groups/{groupe}/reload")["groups"][0]["nodeIds"]:
        raise SystemExit(f"groupe {nom_groupe} : aucun node ne s'appelle {machine}")
    parametres = _appel("GET", f"/techniques/{technique}/{version}")["techniques"][0].get("parameters", [])
    ids = {p["name"]: p["id"].upper() for p in parametres}
    variables = []
    for paire in valeurs:
        nom, _, valeur = paire.partition("=")
        variables.append({"var": {"name": ids[nom], "value": valeur}})
    directive = _appel("PUT", "/directives", {
        "techniqueName": technique,
        "techniqueVersion": version,
        "displayName": nom_directive,
        "policyMode": "default",
        "parameters": {"section": {"name": "sections", "sections": [
            {"section": {"name": "Technique parameters", "vars": variables}}]}},
    })["directives"][0]["id"]
    _appel("PUT", "/rules", {
        "displayName": nom_regle,
        "directives": [directive],
        "targets": [{"include": {"or": [f"group:{groupe}"]}, "exclude": {"or": []}}],
        "enabled": True,
    })
    print(f"groupe, directive et règle créés : {nom_regle}, {technique} {version} sur {machine}")
    return 3


def compte(nom: str, jours: int, droits: str = "rw") -> None:
    for existant in _appel("GET", "/apiaccounts")["accounts"]:
        if existant["name"] == nom:
            _appel("DELETE", f"/apiaccounts/{existant['id']}")
    fin = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(time.time() + jours * 86400))
    cree = _appel("POST", "/apiaccounts", {
        "name": nom, "description": "Dépôt des techniques du lab", "status": "enabled",
        "generateToken": True, "authorizationType": droits, "expirationPolicy": "datetime",
        "expirationDate": fin, "tenants": "*",
    })["accounts"][0]
    print(cree["token"])


def main() -> int:
    action, args = sys.argv[1], sys.argv[2:]
    if action == "compte":
        compte(args[0], int(args[1]), *args[2:3])
        return 0
    if action == "retirer":
        touches = retirer(args)
    elif action == "deposer":
        touches = deposer(args[0])
    elif action == "regle":
        touches = regle(args[0], args[1], args[2], args[3], args[4], args[5], args[6:])
    else:
        raise SystemExit(f"action inconnue : {action}")
    print(f"changed={touches}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
