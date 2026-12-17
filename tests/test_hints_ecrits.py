"""Les indices sont écrits, dans les deux langues, et leur coût est tenu.

Ils sont encodés en base64 pour qu'un apprenant n'y accède pas en ouvrant le
fichier. Une relecture ne les voit donc pas non plus : un indice resté au
gabarit, ou jamais traduit, partirait sans que personne le remarque.
"""

import base64
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parent.parent
LABS = REPO / "labs"

# Les PHRASES du gabarit, pas des fragments : « à écrire » seul se rencontre
# dans un indice légitime.
MARQUEURS = (
    "Nudge à écrire",
    "Méthode à écrire",
    "Quasi-solution à écrire",
    "Nudge to write",
    "Method to write",
    "Near-solution to write",
    "A_COMPLETER",
)

LANGUES = ("text_fr", "text_en")


def labs() -> list[str]:
    return sorted(str(f.parent.relative_to(LABS)) for f in LABS.rglob("lab.yaml"))


def indices_en_clair(rel: str) -> list[dict]:
    fichier = LABS / rel / "challenge" / "hints.yaml"
    contenu = yaml.safe_load(fichier.read_text(encoding="utf-8")) or {}
    return [
        {"cost": h["cost"]}
        | {
            langue: base64.b64decode(h.get(langue, "")).decode("utf-8")
            for langue in LANGUES
        }
        for h in contenu.get("hints") or []
    ]


def test_il_y_a_des_labs() -> None:
    """Sans lui, un glob cassé rendrait la suite verte sans rien mesurer."""
    assert labs(), "aucun lab.yaml trouvé sous labs/"


@pytest.mark.parametrize("rel", labs())
def test_les_indices_sont_ecrits_dans_les_deux_langues(rel: str) -> None:
    for rang, indice in enumerate(indices_en_clair(rel), start=1):
        for langue in LANGUES:
            texte = indice[langue]
            assert texte.strip(), f"{rel} : indice {rang} sans {langue}."
            assert not any(m in texte for m in MARQUEURS), (
                f"{rel} : l'indice {rang} est resté au gabarit ({langue})."
            )
        assert indice["text_fr"] != indice["text_en"], (
            f"{rel} : l'indice {rang} porte le même texte dans les deux langues."
        )


def _est_une_epreuve(rel: str) -> bool:
    lab = yaml.safe_load((LABS / rel / "lab.yaml").read_text(encoding="utf-8")) or {}
    return lab.get("lab_type") == "capstone"


@pytest.mark.parametrize("rel", [r for r in labs() if _est_une_epreuve(r)])
def test_une_epreuve_ne_donne_aucun_indice(rel: str) -> None:
    """Une épreuve mesure ce que l'apprenant sait seul : elle ne vend rien."""
    assert not indices_en_clair(rel), f"{rel} : une épreuve ne donne aucun indice."


@pytest.mark.parametrize("rel", [r for r in labs() if not _est_une_epreuve(r)])
def test_quatre_indices_dont_le_premier_est_le_moins_cher(rel: str) -> None:
    """Convention de ce catalogue : quatre indices, le premier à 5 points."""
    couts = [i["cost"] for i in indices_en_clair(rel)]
    assert len(couts) == 4, f"{rel} : {len(couts)} indice(s), quatre attendus."
    assert couts[0] == 5, f"{rel} : le premier indice coûte {couts[0]}, attendu 5."
    assert all(5 < c <= 20 for c in couts[1:]), (
        f"{rel} : coûts {couts}, les suivants doivent valoir de 10 à 20."
    )
