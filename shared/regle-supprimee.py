#!/usr/bin/env python3
"""Prépare une suppression de règle à retrouver, pour rudder-sauvegarder-restaurer.

Usage, joué en root sur le serveur par `ansible.builtin.script` :

- `regle-supprimee.py activer REGLE [REGLE...]` : active les règles nommées ;
- `regle-supprimee.py supprimer REGLE COMPTE` : crée le compte API COMPTE,
  supprime la règle avec son jeton, puis retire le compte. Le journal des
  événements et le dépôt Git gardent COMPTE comme auteur : c'est ce que
  l'apprenant doit retrouver. Le jeton ne sort jamais de ce processus ;
- `regle-supprimee.py decrire REGLE DESCRIPTION` : change la description
  d'une règle, une modification faite après la suppression ;
- `regle-supprimee.py retirer-compte COMPTE` : retire le compte s'il existe,
  pour le cleanup d'un setup interrompu.

Dernière ligne de la sortie : `changed=<nombre d'objets touchés>`.
"""

from __future__ import annotations

import json
import ssl
import sys
import urllib.request

API = "https://localhost/rudder/api/latest"
JETON = "/var/rudder/run/api-token-header"


def _appel(methode: str, chemin: str, corps: dict | None = None, jeton: str | None = None) -> dict:
    if jeton is None:
        with open(JETON, encoding="utf-8") as f:
            nom, _, valeur = f.read().strip().partition(":")
    else:
        nom, valeur = "X-API-Token", jeton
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


def _regle(nom: str) -> dict:
    regle = next((r for r in _appel("GET", "/rules")["rules"] if r["displayName"] == nom), None)
    if regle is None:
        raise SystemExit(f"aucune règle ne s'appelle {nom!r}")
    return regle


def _comptes(nom: str) -> list[str]:
    return [c["id"] for c in _appel("GET", "/apiaccounts")["accounts"] if c["name"] == nom]


def activer(noms: list[str]) -> int:
    for nom in noms:
        _appel("POST", f"/rules/{_regle(nom)['id']}", {"enabled": True})
        print(f"règle activée : {nom}")
    return len(noms)


def supprimer(nom: str, compte: str) -> int:
    regle = _regle(nom)
    for ancien in _comptes(compte):
        _appel("DELETE", f"/apiaccounts/{ancien}")
    cree = _appel("POST", "/apiaccounts", {
        "name": compte,
        "description": "Script de nettoyage lancé chaque nuit",
        "status": "enabled",
        "generateToken": True,
        "tokenState": "generatedv2",
        "authorizationType": "rw",
        "expirationPolicy": "never",
        "tenants": "*",
    })["accounts"][0]
    try:
        _appel("DELETE", f"/rules/{regle['id']}", jeton=cree["token"])
    finally:
        _appel("DELETE", f"/apiaccounts/{cree['id']}")
    print(f"règle supprimée par {compte} : {nom} ({regle['id']})")
    return 2


def decrire(nom: str, description: str) -> int:
    _appel("POST", f"/rules/{_regle(nom)['id']}", {"shortDescription": description})
    print(f"description changée : {nom}")
    return 1


def retirer_compte(compte: str) -> int:
    ids = _comptes(compte)
    for ancien in ids:
        _appel("DELETE", f"/apiaccounts/{ancien}")
    return len(ids)


def main() -> int:
    action, args = sys.argv[1], sys.argv[2:]
    if action == "activer":
        touches = activer(args)
    elif action == "supprimer":
        touches = supprimer(args[0], args[1])
    elif action == "decrire":
        touches = decrire(args[0], args[1])
    elif action == "retirer-compte":
        touches = retirer_compte(args[0])
    else:
        raise SystemExit(f"action inconnue : {action}")
    print(f"changed={touches}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
