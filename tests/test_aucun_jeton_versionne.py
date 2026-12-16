"""Aucun jeton ni clé privée dans les fichiers du catalogue.

Un `.gitignore` protège les chemins qu'on a pensé à nommer. Ce test regarde le
CONTENU des fichiers suivis par git. Il ne lit pas l'historique : un jeton
commité puis retiré doit être révoqué, le retirer ne suffit pas.
"""

import re
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent

MOTIFS = {
    "un jeton d'API Rudder": re.compile(
        r"X-API-Token[\"']?\s*[:=,]\s*[\"']?[A-Za-z0-9]{32}\b", re.IGNORECASE
    ),
    "un jeton GitHub": re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36}|github_pat_\w{60,})"),
    "une clé d'accès AWS": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "une clé privée": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----\s+[A-Za-z0-9+/]{40}"),
}


def fichiers_suivis() -> list[str]:
    sortie = subprocess.run(
        ["git", "ls-files", "-z"], cwd=REPO, capture_output=True, text=True, check=True
    ).stdout
    return [f for f in sortie.split("\0") if f and (REPO / f).is_file()]


def trouvailles(contenu: str) -> list[str]:
    return [nom for nom, motif in MOTIFS.items() if motif.search(contenu)]


@pytest.mark.parametrize("fichier", fichiers_suivis())
def test_aucun_fichier_ne_porte_de_jeton(fichier: str) -> None:
    contenu = (REPO / fichier).read_text(encoding="utf-8", errors="replace")
    vus = trouvailles(contenu)
    assert not vus, (
        f"{fichier} porte {', '.join(vus)}. Révoquez-le d'abord : retiré du "
        "fichier, il reste dans l'historique git."
    )


def test_le_controle_lit_bien_quelque_chose() -> None:
    assert len(fichiers_suivis()) >= 100, "trop peu de fichiers examinés"


# Les valeurs sont construites, et non écrites : ce fichier se dénoncerait.
@pytest.mark.parametrize(
    ("nom", "faux"),
    [
        ("un jeton d'API Rudder", "X-API-" + "Token: " + "a1" * 16),
        ("un jeton GitHub", "ghp" + "_" + "a" * 36),
        ("une clé d'accès AWS", "AKIA" + "Z" * 16),
        ("une clé privée", "-----BEGIN OPENSSH " + "PRIVATE KEY-----\n" + "b" * 60),
    ],
)
def test_le_motif_reconnait_un_vrai_secret(nom: str, faux: str) -> None:
    assert trouvailles(faux) == [nom]


def test_une_simple_mention_ne_declenche_rien() -> None:
    assert not trouvailles("curl --header 'X-API-Token: <votre-jeton>'")
