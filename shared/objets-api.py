#!/usr/bin/env python3
"""Pose ou retire des objets Rudder par l'API, pour les labs du module API.

Joué en root sur le serveur, par `ansible.builtin.script`, avec le jeton
système. Actions :

- `objets-api.py propriete MACHINE NOM VALEUR` : pose la propriété NOM=VALEUR
  sur la machine, sans toucher aux autres. Une VALEUR vide la retire ;
- `objets-api.py groupe-propriete GROUPE NOM VALEUR` : crée le groupe dynamique
  GROUPE dont le critère est la propriété NOM=VALEUR. Il peut être vide ;
- `objets-api.py retirer-comptes COMPTE [COMPTE...]` : retire les comptes API
  nommés, s'ils existent.

Dernière ligne de la sortie : `changed=<nombre d'objets touchés>`.
"""

from __future__ import annotations

import json
import ssl
import sys
import urllib.request

API = "https://localhost/rudder/api/latest"
JETON = "/var/rudder/run/api-token-header"


def _appel(methode: str, chemin: str, corps: dict | None = None) -> dict:
    with open(JETON, encoding="utf-8") as f:
        nom, _, valeur = f.read().strip().partition(":")
    requete = urllib.request.Request(f"{API}{chemin}", method=methode)
    requete.add_header(nom.strip(), valeur.strip())
    donnees = None
    if corps is not None:
        requete.add_header("Content-Type", "application/json")
        donnees = json.dumps(corps).encode("utf-8")
    contexte = ssl.create_default_context()
    contexte.check_hostname = False
    contexte.verify_mode = ssl.CERT_NONE
    with urllib.request.urlopen(requete, data=donnees, context=contexte, timeout=60) as reponse:
        resultat = json.load(reponse)
    if resultat.get("result") != "success":
        raise SystemExit(f"{methode} {chemin} : {resultat.get('errorDetails', resultat)}")
    return resultat["data"]


def _node(machine: str) -> dict:
    nodes = _appel("GET", "/nodes?include=minimal,properties")["nodes"]
    node = next((n for n in nodes if n["hostname"] == machine), None)
    if node is None:
        raise SystemExit(f"aucun node accepté ne s'appelle {machine}")
    return node


def propriete(machine: str, nom: str, valeur: str) -> int:
    node = _node(machine)
    actuelle = next((p.get("value") for p in node.get("properties", []) if p["name"] == nom), None)
    if (actuelle or "") == valeur:
        return 0
    _appel("POST", f"/nodes/{node['id']}", {"properties": [{"name": nom, "value": valeur}]})
    print(f"propriété {nom}={valeur!r} posée sur {machine}")
    return 1


def groupe_propriete(groupe: str, nom: str, valeur: str) -> int:
    if any(g["displayName"] == groupe for g in _appel("GET", "/groups")["groups"]):
        return 0
    cree = _appel("PUT", "/groups", {
        "displayName": groupe,
        "category": "GroupRoot",
        "dynamic": True,
        "enabled": True,
        "query": {"select": "node", "composition": "and", "where": [
            {"objectType": "serializedNodeProperty", "attribute": "name.value",
             "comparator": "eq", "value": f"{nom}={valeur}"},
        ]},
    })["groups"][0]["id"]
    # Sans ce recalcul, un groupe créé par l'API reste vide plusieurs minutes.
    _appel("GET", f"/groups/{cree}/reload")
    print(f"groupe créé : {groupe}, {nom}={valeur}")
    return 1


def retirer_comptes(comptes: list[str]) -> int:
    retires = 0
    for compte in _appel("GET", "/apiaccounts")["accounts"]:
        if compte["name"] in comptes:
            _appel("DELETE", f"/apiaccounts/{compte['id']}")
            print(f"compte API retiré : {compte['name']}")
            retires += 1
    return retires


def main() -> int:
    action, args = sys.argv[1], sys.argv[2:]
    if action == "propriete":
        touches = propriete(args[0], args[1], args[2])
    elif action == "groupe-propriete":
        touches = groupe_propriete(args[0], args[1], args[2])
    elif action == "retirer-comptes":
        touches = retirer_comptes(args)
    else:
        raise SystemExit(f"action inconnue : {action}")
    print(f"changed={touches}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
