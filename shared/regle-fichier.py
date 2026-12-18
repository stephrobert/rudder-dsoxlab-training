#!/usr/bin/env python3
"""Crée une directive File content en Enforce, dans une règle désactivée sur un groupe.

Usage : regle-fichier.py DIRECTIVE REGLE GROUPE CHEMIN CONTENU_EN_BASE64.
Joué en root sur le serveur, par `ansible.builtin.script`, après
regles-vierges.py et groupe-des-agents.py : il crée sans regarder l'existant.
Le mode Enforce est écrit sur la directive elle-même, il ne vient pas du
réglage global. La règle désactivée n'envoie rien aux agents. Si une règle porte
déjà ce nom, la directive s'y ajoute. Avec `-` à la place de REGLE (et de
GROUPE), seule la directive est créée, sans règle.
"""

from __future__ import annotations

import base64
import json
import ssl
import sys
import urllib.request

API = "https://localhost/rudder/api/latest"
JETON = "/var/rudder/run/api-token-header"
G = "GENERIC_FILE_CONTENT_"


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


def _section(nom: str, variables: dict[str, str], sous: list[dict] | None = None) -> dict:
    return {
        "section": {
            "name": nom,
            "vars": [{"var": {"name": k, "value": v}} for k, v in variables.items()],
            "sections": sous or [],
        }
    }


def _parametres(chemin: str, contenu: str) -> dict:
    return {"section": {"name": "sections", "sections": [_section("File to manage", {}, [
        _section("File", {
            G + "PATH": chemin, G + "CREATE_BOOLEAN": "true", G + "ENFORCE_CREATE_ONLY_BOOLEAN": "false"}),
        _section("File content", {G + "ENFORCE": "true", G + "PAYLOAD": contenu}),
        _section("Enforce content by section", {
            G + "SECTION_MANAGEMENT": "false", "GENERIC_FILE_SECTION_HEADER": "",
            "GENERIC_FILE_SECTION_CONTENT": "", "GENERIC_FILE_SECTION_FOOTER": ""}),
        _section("Line deletion regular expressions", {
            G + "DELETION_BOOLEAN": "false", G + "DELETION_REGEXP": "deleteme.*"}),
        _section("Line replacement regular expressions", {
            G + "MODIFICATION_BOOLEAN": "false", G + "MODIFICATION_REGEXP": "replaceme.*",
            G + "MODIFICATION_DESTINATION": ""}),
        _section("Zone limitation", {
            G + "ONLY_ZONE_BOOLEAN": "false", G + "ZONE_HEADER": "### Beginning of section managed by Rudder",
            G + "ZONE_FOOTER": "### End of section managed by Rudder", G + "MIGRATE_TO_ZONE_BOOLEAN": "false"}),
        _section("Permission adjustment", {
            G + "PERMISSION_ADJUSTMENT": "true", G + "OWNER": "root", G + "GROUP": "root", G + "PERM": "644"}),
        _section("Post-modification hook", {G + "POST_HOOK_RUN": "false", G + "POST_HOOK_COMMAND": ""}),
    ])]}}


def main() -> int:
    nom, nom_regle, nom_groupe, chemin, contenu = sys.argv[1:6]
    directive = _appel("PUT", "/directives", {
        "techniqueName": "checkGenericFileContent",
        "techniqueVersion": "8.0",
        "displayName": nom,
        "policyMode": "enforce",
        "parameters": _parametres(chemin, base64.b64decode(contenu).decode("utf-8")),
    })["directives"][0]["id"]
    if nom_regle == "-":
        print(f"directive créée, sans règle : {nom}")
        return 0
    groupe = next(g["id"] for g in _appel("GET", "/groups")["groups"] if g["displayName"] == nom_groupe)
    existante = next((r for r in _appel("GET", "/rules")["rules"] if r["displayName"] == nom_regle), None)
    if existante:
        _appel("POST", f"/rules/{existante['id']}", {"directives": [*existante["directives"], directive]})
        print(f"directive créée : {nom} ; ajoutée à la règle : {nom_regle}")
        return 0
    _appel("PUT", "/rules", {
        "displayName": nom_regle,
        "directives": [directive],
        "targets": [{"include": {"or": [f"group:{groupe}"]}, "exclude": {"or": []}}],
        "enabled": False,
    })
    print(f"directive créée : {nom} ; règle créée, désactivée : {nom_regle}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
