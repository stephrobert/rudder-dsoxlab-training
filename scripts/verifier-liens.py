#!/usr/bin/env python3
"""Vérifie que la leçon de chaque lab répond en ligne.

Lit sur l'entrée standard la sortie de :

    dsoxlab validate-structure --check-urls --json

Un lab peut être prêt avant sa leçon. EN_ATTENTE nomme ces labs : leur 404 est
affiché, mais ne fait pas échouer le contrôle. Toute autre erreur le fait
échouer, y compris sur un lab en attente. Retirer un lab de la liste dès que sa
leçon est publiée.
"""

from __future__ import annotations

import json
import sys

EN_ATTENTE = frozenset(
    {
        "rudder-auditer-sans-appliquer",
        "rudder-epreuve-bases",
        "rudder-sauvegarder-restaurer",
        "rudder-interroger-l-api",
        "rudder-automatiser-en-python",
        "rudder-accepter-par-un-hook",
        "rudder-monter-de-version",
        "rudder-ecrire-une-technique",
        "rudder-verifier-et-tester-une-technique",
        "rudder-deposer-une-technique",
        "rudder-developper-une-technique",
        "rudder-epreuve-avance",
    }
)


def trier(rapport: dict, en_attente: frozenset[str] = EN_ATTENTE) -> tuple[list[str], list[str]]:
    """Rend (erreurs, leçons attendues)."""
    if rapport.get("doc_urls_checked") is not True or not rapport.get("labs_checked"):
        return ["aucun lien n'a été vérifié : --check-urls manque, ou aucun lab n'a été lu"], []
    erreurs, attendues = [], []
    for probleme in rapport["issues"]:
        ligne = f"{probleme.get('lab')} : {probleme['message']} {probleme.get('params', {}).get('url', '')}".strip()
        absente = probleme["kind"] == "doc_url" and probleme.get("params", {}).get("code") == 404
        (attendues if absente and probleme.get("lab") in en_attente else erreurs).append(ligne)
    erreurs += [f"sans réponse : {url}" for url in rapport.get("doc_urls_unreachable", [])]
    return erreurs, attendues


def main() -> int:
    erreurs, attendues = trier(json.load(sys.stdin))
    for ligne in attendues:
        print(f"leçon pas encore en ligne, {ligne}")
    for ligne in erreurs:
        print(f"ERREUR {ligne}")
    print("Liens en erreur." if erreurs else "Toutes les leçons publiées répondent.")
    return 1 if erreurs else 0


if __name__ == "__main__":
    sys.exit(main())
