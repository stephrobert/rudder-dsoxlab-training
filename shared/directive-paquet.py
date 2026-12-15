#!/usr/bin/env python3
"""Crée une directive Packages qui veut un paquet présent, rattachée à aucune règle.

Usage : directive-paquet.py PAQUET. Joué en root sur le serveur, par
`ansible.builtin.script`, après regles-vierges.py : il crée sans regarder
l'existant. La directive porte le nom du paquet.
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


def main() -> int:
    paquet = sys.argv[1]
    corps = {
        "techniqueName": "packageManagement",
        "techniqueVersion": "1.3",
        "displayName": paquet,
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
    with open(JETON, encoding="utf-8") as f:
        nom, _, valeur = f.read().strip().partition(":")
    requete = urllib.request.Request(
        f"{API}/directives", method="PUT", data=json.dumps(corps).encode("utf-8"),
        headers={nom.strip(): valeur.strip(), "Content-Type": "application/json"},
    )
    contexte = ssl.create_default_context()
    contexte.check_hostname = False
    contexte.verify_mode = ssl.CERT_NONE
    with urllib.request.urlopen(requete, context=contexte, timeout=60) as reponse:
        resultat = json.load(reponse)
    if resultat.get("result") != "success":
        raise SystemExit(f"création de la directive {paquet} : {resultat.get('errorDetails', resultat)}")
    print(f"directive créée : {paquet}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
