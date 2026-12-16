#!/usr/bin/env python3
"""Crée une directive Packages qui veut un paquet présent.

Usage : directive-paquet.py PAQUET [NOM REGLE]. Joué en root sur le serveur, par
`ansible.builtin.script`, après regles-vierges.py : il crée sans regarder
l'existant. Sans NOM ni REGLE, la directive porte le nom du paquet et n'est
rattachée à aucune règle. Avec eux, elle s'ajoute à la règle, qui doit exister.
"""

from __future__ import annotations

import json
import ssl
import sys
import urllib.request

API = "https://localhost/rudder/api/latest"
JETON = "/var/rudder/run/api-token-header"


def _section(nom: str, variables: dict[str, str], sous: list[dict] | None = None) -> dict:
    return {
        "section": {
            "name": nom,
            "vars": [{"var": {"name": k, "value": v}} for k, v in variables.items()],
            "sections": sous or [],
        }
    }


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
    paquet = sys.argv[1]
    nom, nom_regle = sys.argv[2:4] if len(sys.argv) > 2 else (paquet, None)
    corps = {
        "techniqueName": "packageManagement",
        "techniqueVersion": "1.3",
        "displayName": nom,
        "parameters": {"section": {"name": "sections", "sections": [
            _section("Package", {"PACKAGE_LIST": paquet, "PACKAGE_STATE": "present"}, [
                _section("Package version", {"PACKAGE_VERSION": "any", "PACKAGE_VERSION_SPECIFIC": ""}),
                _section("Package architecture", {
                    "PACKAGE_ARCHITECTURE": "default", "PACKAGE_ARCHITECTURE_SPECIFIC": ""}),
                _section("Package manager", {
                    "PACKAGE_MANAGER": "default", "PACKAGE_MANAGER_ALLOW_UNTRUSTED": "false",
                    "PACKAGE_MANAGER_OPTIONS": ""}),
                _section("Post-modification script", {"PACKAGE_POST_HOOK_COMMAND": ""}),
            ]),
        ]}},
    }
    directive = _appel("PUT", "/directives", corps)["directives"][0]["id"]
    print(f"directive créée : {nom}")
    if nom_regle:
        regle = next(r for r in _appel("GET", "/rules")["rules"] if r["displayName"] == nom_regle)
        _appel("POST", f"/rules/{regle['id']}", {"directives": [*regle["directives"], directive]})
        print(f"ajoutée à la règle : {nom_regle}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
