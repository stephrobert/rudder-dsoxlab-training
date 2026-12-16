#!/usr/bin/env python3
"""Un verdict ne se commite pas avec ce qu'il mesure.

POURQUOI CE GARDE-FOU EXISTE

Un controle de peremption compare des dates de commit : un lab est a rejouer
quand un commit POSTERIEUR a son verdict touche ses fichiers. Si le verdict et
la modification partent dans le meme commit, rien n'est posterieur a rien, et
un verdict perime passe pour valable.

CE QUE CE CONTROLE IMPOSE

L'ordre, et qu'il soit VISIBLE dans l'historique :

    1. le correctif du commun, dans son commit ;
    2. la campagne de validation ;
    3. le releve, dans un commit qui ne change rien d'autre.

Un verdict n'est lisible que s'il est ecrit par un commit qui ne modifie pas ce
qu'il mesure. Autrement, « ce verdict est-il encore valable ? » n'a plus de
reponse mecanique, et il faut croire l'auteur sur parole.

CE QU'IL NE PEUT PAS FAIRE

Il ne verifie pas que la campagne a REELLEMENT tourne entre les deux commits :
rien dans un depot git ne le prouve. Il rend seulement la question posable.
"""

from __future__ import annotations

import subprocess
import sys

# Ce qu'un verdict MESURE, et qui ne doit donc pas bouger dans le commit qui
# l'inscrit : tout ce que le cycle JOUE. L'enonce et les indices n'en font pas
# partie, sinon une coquille d'orthographe demanderait une campagne.
MESURE = (
    "shared/",  # les taches communes a tous les labs
    "scripts/",  # l'outillage qui produit le verdict
    "conftest.py",
)
# Les fichiers d'un lab que le cycle joue, reconnus par leur fin de chemin.
MESURE_PAR_LAB = (
    "/lab.yaml",
    "/setup.yaml",
    "/cleanup.yaml",
    "/challenge/solution.sh",
)
TESTS_DU_LAB = "/challenge/tests/"
RELEVE = "validation-labs.json"


def mesure_un_verdict(chemin: str) -> bool:
    """Vrai si ce fichier determine ce qu'un verdict dit."""
    if chemin.startswith(MESURE):
        return True
    if not chemin.startswith("labs/"):
        return False
    return TESTS_DU_LAB in chemin or chemin.endswith(MESURE_PAR_LAB)


def fichiers_indexes() -> list[str]:
    issue = subprocess.run(
        ["git", "diff", "--cached", "--name-only"],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )
    if issue.returncode != 0:
        print(f"git a repondu {issue.returncode} : {issue.stderr.strip()}", file=sys.stderr)
        # Ne rien pouvoir mesurer n'est pas « tout va bien » : on sort en 2.
        sys.exit(2)
    return [ligne for ligne in issue.stdout.splitlines() if ligne]


def main() -> int:
    indexes = fichiers_indexes()
    if RELEVE not in indexes:
        return 0

    fautifs = [f for f in indexes if mesure_un_verdict(f)]
    if not fautifs:
        return 0

    print(
        f"REFUS : ce commit inscrit « {RELEVE} » ET modifie ce que les verdicts\n"
        "mesurent :\n",
        file=sys.stderr,
    )
    for f in sorted(fautifs):
        print(f"  {f}", file=sys.stderr)
    print(
        "\nUn verdict ecrit dans le meme commit que le code qu'il mesure n'est\n"
        "verifiable par personne : le controle de peremption compare des dates\n"
        "de commit.\n"
        "\n"
        "Faire deux commits, dans cet ordre :\n"
        "\n"
        "  git reset HEAD validation-labs.json   # sortir le releve de l'index\n"
        "  git commit                            # le correctif, seul\n"
        "  python3 scripts/valider-labs.py       # la campagne, apres lui\n"
        "  git add validation-labs.json && git commit\n",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
