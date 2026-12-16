#!/usr/bin/env python3
"""Ramène le serveur Rudder à « aucun groupe ni propriété de l'utilisateur ».

Joué en root sur le serveur, par `ansible.builtin.script`, APRÈS
regles-vierges.py : Rudder refuse de supprimer un groupe qu'une règle vise.

- tout groupe non système est supprimé ;
- toute propriété posée à la main sur un node est retirée. Celles qu'un script
  d'inventaire fournit (`provider`) ne se retirent pas ici : c'est l'inventaire
  suivant de l'agent qui les efface ;
- la note écrite dans le champ Documentation d'un node est effacée.

Dernière ligne de la sortie : `changed=<nombre d'objets touchés>`.
"""

from __future__ import annotations

import json
import os
import ssl
import sys
import urllib.request

API = "https://localhost/rudder/api/latest"
JETON = "/var/rudder/run/api-token-header"
# Le même témoin que shared/serveur-present.yml.
COMPTES = "/opt/rudder/etc/webapp/rudder-users.xml"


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


def main() -> int:
    touches = 0
    if not os.path.exists(COMPTES):
        print("aucun serveur Rudder sur cette machine : rien à retirer")
        print("changed=0")
        return 0
    for groupe in _appel("GET", "/groups")["data"]["groups"]:
        if groupe.get("system"):
            continue
        _appel("DELETE", f"/groups/{groupe['id']}")
        print(f"groupe supprimé : {groupe['displayName']}")
        touches += 1
    for node in _appel("GET", "/nodes?include=properties")["data"]["nodes"]:
        noms = [p["name"] for p in node.get("properties", []) if not p.get("provider")]
        if noms:
            # Une valeur vide supprime la propriété.
            _appel("POST", f"/nodes/{node['id']}", {"properties": [{"name": n, "value": ""} for n in noms]})
            print(f"propriétés retirées de {node['id']} : {', '.join(noms)}")
            touches += len(noms)
        # L'API lit la note sous `description` et l'écrit sous `documentation`.
        if node.get("description"):
            _appel("POST", f"/nodes/{node['id']}", {"documentation": ""})
            print(f"note effacée de {node['id']}")
            touches += 1
    print(f"changed={touches}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
