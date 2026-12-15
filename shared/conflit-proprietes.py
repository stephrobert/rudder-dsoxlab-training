#!/usr/bin/env python3
"""Crée deux groupes qui donnent une même propriété à web-01.lab, puis une règle.

Usage : conflit-proprietes.py PAQUET. Joué en root sur le serveur, par
`ansible.builtin.script`, après regles-vierges.py, groupes-vierges.py et
directive-paquet.py PAQUET : il crée sans regarder l'existant.

- « Datacenter Nord » (web-01.lab et web-02.lab) : log_server=logs-nord.lab ;
- « Equipe paiement » (web-01.lab) : log_server=logs-paiement.lab ;
- la règle « Journaux du datacenter » applique la directive à Datacenter Nord.

La règle n'est créée qu'une fois le conflit constaté sur web-01.lab : dans cet
état, Rudder garde les anciennes politiques du node, et la règle n'y arrive pas.
"""

from __future__ import annotations

import json
import ssl
import sys
import time
import urllib.request

API = "https://localhost/rudder/api/latest"
JETON = "/var/rudder/run/api-token-header"
PROPRIETE = "log_server"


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
    return resultat


def _groupe(nom: str, machines: list[str], valeur: str) -> str:
    groupe = _appel("PUT", "/groups", {
        "displayName": nom,
        "category": "GroupRoot",
        "dynamic": True,
        "enabled": True,
        "properties": [{"name": PROPRIETE, "value": valeur}],
        "query": {"select": "node", "composition": "or", "where": [
            {"objectType": "node", "attribute": "nodeHostname", "comparator": "eq", "value": m}
            for m in machines
        ]},
    })["data"]["groups"][0]["id"]
    # Sans ce recalcul, un groupe créé par l'API reste vide plusieurs minutes.
    membres = _appel("GET", f"/groups/{groupe}/reload")["data"]["groups"][0]["nodeIds"]
    if len(membres) != len(machines):
        raise SystemExit(f"groupe {nom} : {len(membres)} machine(s), {len(machines)} attendue(s)")
    print(f"groupe créé : {nom}, {PROPRIETE}={valeur}")
    return groupe


def _en_conflit(node: str) -> bool:
    for propriete in _appel("GET", f"/nodes/{node}/inheritedProperties")["data"][0]["properties"]:
        if propriete["name"] == PROPRIETE:
            return bool(propriete.get("hierarchyStatus", {}).get("errorMessage"))
    return False


def main() -> int:
    paquet = sys.argv[1]
    nodes = {n["hostname"]: n["id"] for n in _appel("GET", "/nodes")["data"]["nodes"]}
    nord = _groupe("Datacenter Nord", ["web-01.lab", "web-02.lab"], "logs-nord.lab")
    _groupe("Equipe paiement", ["web-01.lab"], "logs-paiement.lab")

    for _ in range(30):
        if _en_conflit(nodes["web-01.lab"]):
            break
        time.sleep(2)
    else:
        raise SystemExit("web-01.lab n'est pas en conflit : le lab n'aurait rien à réparer")
    print("conflit constaté sur web-01.lab")

    directive = next(
        d["id"] for d in _appel("GET", "/directives")["data"]["directives"]
        if not d.get("system") and d["displayName"] == paquet
    )
    _appel("PUT", "/rules", {
        "displayName": "Journaux du datacenter",
        "directives": [directive],
        "enabled": True,
        "targets": [{"include": {"or": [f"group:{nord}"]}, "exclude": {"or": []}}],
    })
    print("règle créée : Journaux du datacenter")
    return 0


if __name__ == "__main__":
    sys.exit(main())
