#!/usr/bin/env python3
"""Ramène le serveur Rudder à « aucune règle ni directive de l'utilisateur ».

Joué en root sur le serveur, par `ansible.builtin.script`, depuis le setup et le
cleanup des labs qui créent des règles. Il passe par l'API, comme l'apprenant :

- toute directive non système est supprimée ;
- toute règle non système est supprimée, sauf « Global configuration for all
  nodes », que Rudder crée à l'installation et ne recrée jamais : elle est
  gardée, vidée de ses directives et réactivée, comme sur un serveur neuf ;
- les modes Audit et Enforce reviennent à leur valeur d'origine : Enforce pour
  tout le serveur, modifiable node par node, et aucun node réglé à part. Un node
  resté en Audit empêcherait le lab suivant d'appliquer quoi que ce soit.

Dernière ligne de la sortie : `changed=<nombre d'objets touchés>`, que la tâche
Ansible lit pour dire si elle a changé quelque chose.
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
REGLE_GLOBALE = "Global configuration for all nodes"
# La surcharge d'abord : interdite, elle rend le mode d'un node sans effet.
MODES = {"global_policy_mode_overridable": True, "global_policy_mode": "enforce"}


def _entete() -> tuple[str, str]:
    with open(JETON, encoding="utf-8") as f:
        nom, _, valeur = f.read().strip().partition(":")
    return nom.strip(), valeur.strip()


def _appel(methode: str, chemin: str, corps: dict | None = None) -> dict:
    nom, valeur = _entete()
    requete = urllib.request.Request(f"{API}{chemin}", method=methode)
    requete.add_header(nom, valeur)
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


def _modes_par_defaut() -> int:
    touches = 0
    reglages = _appel("GET", "/settings")["data"]["settings"]
    for nom, valeur in MODES.items():
        if reglages.get(nom) != valeur:
            _appel("POST", f"/settings/{nom}", {"value": valeur})
            print(f"réglage remis : {nom} = {valeur}")
            touches += 1
    for node in _appel("GET", "/nodes?include=minimal,policyMode")["data"]["nodes"]:
        if node.get("policyMode", "default") != "default" and node["id"] != "root":
            _appel("POST", f"/nodes/{node['id']}", {"policyMode": "default"})
            print(f"mode du node remis : {node['hostname']}")
            touches += 1
    return touches


def main() -> int:
    touches = 0
    if not os.path.exists(COMPTES):
        print("aucun serveur Rudder sur cette machine : rien à retirer")
        print("changed=0")
        return 0
    for regle in _appel("GET", "/rules")["data"]["rules"]:
        if regle.get("system"):
            continue
        if regle["displayName"] == REGLE_GLOBALE:
            if regle.get("directives") or not regle.get("enabled", True):
                _appel("POST", f"/rules/{regle['id']}", {"directives": [], "enabled": True})
                print(f"règle vidée : {regle['displayName']}")
                touches += 1
            continue
        _appel("DELETE", f"/rules/{regle['id']}")
        print(f"règle supprimée : {regle['displayName']}")
        touches += 1
    for directive in _appel("GET", "/directives")["data"]["directives"]:
        if directive.get("system"):
            continue
        _appel("DELETE", f"/directives/{directive['id']}")
        print(f"directive supprimée : {directive['displayName']}")
        touches += 1
    touches += _modes_par_defaut()
    print(f"changed={touches}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
