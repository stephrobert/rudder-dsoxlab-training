#!/usr/bin/env python3
"""Pose la propriété role=VALEUR sur une machine et crée le groupe qui la vise.

Usage : groupe-par-role.py NOM_DU_GROUPE VALEUR MACHINE. Joué en root sur le
serveur, par `ansible.builtin.script`, après groupes-vierges.py : il crée sans
regarder l'existant.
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


def main() -> int:
    nom, valeur, machine = sys.argv[1:4]
    node = next(n["id"] for n in _appel("GET", "/nodes")["nodes"] if n["hostname"] == machine)
    _appel("POST", f"/nodes/{node}", {"properties": [{"name": "role", "value": valeur}]})
    groupe = _appel("PUT", "/groups", {
        "displayName": nom,
        "category": "GroupRoot",
        "dynamic": True,
        "enabled": True,
        "query": {"select": "node", "composition": "and", "where": [
            {"objectType": "serializedNodeProperty", "attribute": "name.value",
             "comparator": "eq", "value": f"role={valeur}"},
        ]},
    })["groups"][0]["id"]
    # Sans ce recalcul, un groupe créé par l'API reste vide plusieurs minutes.
    membres = _appel("GET", f"/groups/{groupe}/reload")["groups"][0]["nodeIds"]
    if membres != [node]:
        raise SystemExit(f"groupe {nom} : membres {membres}, attendu [{node}]")
    print(f"groupe créé : {nom}, role={valeur}, {machine}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
