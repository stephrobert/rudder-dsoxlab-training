#!/usr/bin/env python3
"""Pose des propriétés sur des agents et crée le groupe qui les rassemble.

Usage : groupe-des-agents.py NOM_DU_GROUPE MACHINE:nom=valeur,nom=valeur [...].
Joué en root sur le serveur, par `ansible.builtin.script`, après
groupes-vierges.py : il crée sans regarder l'existant. Le groupe vise les
machines par leur nom, pas par leurs propriétés : en retirer une ne change pas
le groupe.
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
    nom, machines = sys.argv[1], sys.argv[2:]
    nodes = {n["hostname"]: n["id"] for n in _appel("GET", "/nodes")["nodes"]}
    attendus = []
    for machine in machines:
        hote, _, reste = machine.partition(":")
        couples = [c.partition("=") for c in reste.split(",")]
        proprietes = [{"name": cle, "value": valeur} for cle, _, valeur in couples]
        _appel("POST", f"/nodes/{nodes[hote]}", {"properties": proprietes})
        attendus.append(nodes[hote])
        print(f"propriétés posées sur {hote} : {reste}")
    groupe = _appel("PUT", "/groups", {
        "displayName": nom,
        "category": "GroupRoot",
        "dynamic": True,
        "enabled": True,
        "query": {"select": "node", "composition": "or", "where": [
            {"objectType": "node", "attribute": "nodeHostname", "comparator": "eq",
             "value": machine.partition(":")[0]} for machine in machines
        ]},
    })["groups"][0]["id"]
    # Sans ce recalcul, un groupe créé par l'API reste vide plusieurs minutes.
    membres = _appel("GET", f"/groups/{groupe}/reload")["groups"][0]["nodeIds"]
    if sorted(membres) != sorted(attendus):
        raise SystemExit(f"groupe {nom} : membres {membres}, attendu {attendus}")
    print(f"groupe créé : {nom}, {len(membres)} machines")
    return 0


if __name__ == "__main__":
    sys.exit(main())
