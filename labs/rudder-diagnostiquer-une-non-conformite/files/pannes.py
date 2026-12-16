#!/usr/bin/env python3
"""Les scripts du cours et du challenge. Joué en root sur rudder.lab.

Usage : pannes.py exercice-4 | exercice-5 | challenge

Si vous suivez ce lab, ne lisez pas la suite : elle donne les réponses.
"""

from __future__ import annotations

import json
import os
import re
import ssl
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

API = "https://localhost/rudder/api/latest"
JETON = "/var/rudder/run/api-token-header"
REPERES = "/var/lib/rudder-lab"
TRACE = f"{REPERES}/challenge-non-conformite"
COMPTE = Path(f"{REPERES}/compte-de-session").read_text(encoding="utf-8").strip()

MUETTE, AUTRE = "web-01.lab", "web-02.lab"
REGLE, DIRECTIVE = "Outils du portail", "outil portail"
PAQUET, FAUX = "pv", "pipeviewer"
# Rudder garde les rapports pour la première des deux règles par ordre alphabétique :
# le nom du double doit venir après celui de la règle du cours.
REGLE_COURS, DIRECTIVE_COURS, REGLE_DOUBLE = "Socle web", "accueil web", "Web accueil"


class Rate(Exception):
    """Une étape n'a pas abouti : le script le dit, sans dire laquelle."""


def appel(methode: str, chemin: str, corps: dict | None = None) -> dict:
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
        return json.load(reponse)["data"]


def objet(famille: str, nom: str) -> dict:
    trouve = next((o for o in appel("GET", f"/{famille}")[famille] if o["displayName"] == nom), None)
    if trouve is None:
        raise Rate
    return trouve


def sur(machine: str, commande: str) -> str:
    """Joue une commande en root sur un agent, avec la clé du compte de session."""
    res = subprocess.run(
        ["sudo", "-n", "-u", COMPTE, "-H", "ssh", "-n", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10",
         machine, f"sudo {commande}"],
        capture_output=True, text=True, errors="replace", check=False,
    )
    return re.sub(r"\x1b\[[0-9;]*m", "", res.stdout + res.stderr)


def exercice_4() -> None:
    sur(AUTRE, "rudder agent disable")
    print("Un agent vient de changer d'état.")


def exercice_5() -> None:
    directive = objet("directives", DIRECTIVE_COURS)["id"]
    cibles = objet("rules", REGLE_COURS)["targets"]
    if not any(r["displayName"] == REGLE_DOUBLE for r in appel("GET", "/rules")["rules"]):
        appel("PUT", "/rules", {
            "displayName": REGLE_DOUBLE, "directives": [directive], "targets": cibles, "enabled": True})
    print(f"La règle « {REGLE_DOUBLE} » est créée.")


def _nomme_le_paquet(section: dict, paquet: str) -> None:
    for var in section.get("vars", []):
        if var["var"]["name"] == "PACKAGE_LIST":
            var["var"]["value"] = paquet
    for sous in section.get("sections", []):
        _nomme_le_paquet(sous["section"], paquet)


def _erreur_recue(regle: str) -> set[str]:
    """Les machines pour lesquelles le serveur a reçu l'erreur du paquet."""
    vues = set()
    for directive in appel("GET", f"/compliance/rules/{regle}?level=10")["rules"][0].get("directives", []):
        for composant in directive.get("components", []):
            for node in composant.get("nodes", []):
                for valeur in node.get("values", []):
                    if any(r["status"] == "error" for r in valeur.get("reports", [])):
                        vues.add(node["name"])
    return vues


def challenge() -> None:
    if os.path.exists(TRACE):
        print("Le challenge est déjà prêt : rien n'a changé. Pour repartir du début, utilisez `dsoxlab reset`.")
        return
    print("Préparation du challenge : comptez une à trois minutes.", flush=True)
    regle, directive = objet("rules", REGLE), objet("directives", DIRECTIVE)
    serveur = sur(AUTRE, "cat /opt/rudder/etc/policy_server.dat").strip()
    # Un premier lancement interrompu a pu laisser l'agent sur la mauvaise adresse.
    if sur(MUETTE, "cat /opt/rudder/etc/policy_server.dat").strip() != serveur:
        sur(MUETTE, f"rudder agent policy-server {serveur}")
        sur(MUETTE, "rudder agent reset")
    _nomme_le_paquet(directive["parameters"]["section"], FAUX)
    appel("POST", f"/directives/{directive['id']}", {"parameters": directive["parameters"]})
    appel("POST", f"/rules/{regle['id']}", {"enabled": True})
    fin = time.time() + 480
    attendues = {MUETTE, AUTRE}
    while time.time() < fin:
        for machine in sorted(attendues - _erreur_recue(regle["id"])):
            sur(machine, "rudder agent update")
            sur(machine, "rudder agent run")
        if _erreur_recue(regle["id"]) == attendues:
            break
        time.sleep(5)
    else:
        raise Rate
    prefixe = serveur.rpartition(".")[0]
    sur(MUETTE, f"rudder agent policy-server {prefixe}.99")
    if sur(MUETTE, "cat /opt/rudder/etc/policy_server.dat").strip() != f"{prefixe}.99":
        raise Rate
    with open(TRACE, "w", encoding="utf-8") as f:
        json.dump({"regle": regle["id"], "directive": directive["id"],
                   "directives": sorted(regle["directives"]), "serveur": serveur}, f)
    print("Le challenge est prêt.")


def main() -> int:
    gestes = {"exercice-4": exercice_4, "exercice-5": exercice_5, "challenge": challenge}
    try:
        gestes[sys.argv[1]]()
    except (Rate, OSError, KeyError) as erreur:
        if sys.argv[1] == "exercice-5" and isinstance(erreur, Rate):
            print(f"Il manque la règle « {REGLE_COURS} » ou la directive « {DIRECTIVE_COURS} » de l'exercice 1.")
        else:
            print("La préparation n'a pas abouti. Relancez ce script ; si cela recommence, `dsoxlab reset`.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
