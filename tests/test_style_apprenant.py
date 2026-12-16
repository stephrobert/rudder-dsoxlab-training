"""Ce que l'apprenant lit ne porte ni emoji hors des titres, ni tiret cadratin.

Les flèches `←` et `→` ne sont pas surveillées : elles disent une direction ou
une correspondance, là où un pictogramme ne dit rien.

    pytest tests/test_style_apprenant.py -v
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
LABS = RACINE / "labs"

#: Plages Unicode des pictogrammes décoratifs, sans les flèches (0x2190-0x21FF).
PLAGES_EMOJI = [
    (0x1F300, 0x1FAFF),
    (0x2600, 0x27BF),
    (0xFE0F, 0xFE0F),
    (0x2B00, 0x2BFF),
]
EMOJI = re.compile("[" + "".join(f"{chr(a)}-{chr(b)}" for a, b in PLAGES_EMOJI) + "]")

CADRATIN = chr(0x2014)

#: Le cours d'un lab peut porter un emoji dans ses TITRES, comme ceux des
#: catalogues voisins. Le corps du texte reste sans emoji.
NOMS_DU_COURS = ("README.md", "README.fr.md")


def _est_un_cours(fichier: Path) -> bool:
    return fichier.name in NOMS_DU_COURS and (fichier.parent / "lab.yaml").exists()


def _sans_titres(texte: str) -> str:
    return "\n".join(ligne for ligne in texte.splitlines() if not ligne.startswith("#"))


#: `challenge/work` est le brouillon de l'apprenant : il n'est pas du catalogue.
def _hors_du_brouillon(fichier: Path) -> bool:
    # Chemin relatif au dépôt : sur GitHub, il est cloné sous /home/runner/work/.
    parties = fichier.relative_to(RACINE).parts
    return "work" not in parties or "challenge" not in parties


def _fichiers_lus() -> list[Path]:
    """Tout ce que l'apprenant lit : cours et challenges."""
    return sorted(f for f in LABS.rglob("*.md") if _hors_du_brouillon(f))


def test_il_y_a_des_textes_a_lire() -> None:
    """Garde-fou : un glob cassé rendrait la suite verte sans rien mesurer."""
    trouves = _fichiers_lus()
    assert len(trouves) >= 30, f"Seulement {len(trouves)} fichier(s) .md trouvé(s)."


@pytest.mark.parametrize(
    "fichier", _fichiers_lus(), ids=lambda p: str(p.relative_to(LABS))
)
def test_pas_d_emoji_hors_des_titres(fichier: Path) -> None:
    rel = str(fichier.relative_to(LABS))
    texte = fichier.read_text(encoding="utf-8", errors="ignore")
    lu = _sans_titres(texte) if _est_un_cours(fichier) else texte
    trouves = sorted(set(EMOJI.findall(lu)))
    assert not trouves, (
        f"{rel} porte {len(trouves)} pictogramme(s) : {trouves}\n\n"
        "Ce que l'apprenant lit s'en passe, hors des titres du cours, où ils "
        "servent de repères de section."
    )


@pytest.mark.parametrize(
    "fichier", _fichiers_lus(), ids=lambda p: str(p.relative_to(LABS))
)
def test_pas_de_tiret_cadratin(fichier: Path) -> None:
    rel = str(fichier.relative_to(LABS))
    contenu = fichier.read_text(encoding="utf-8", errors="ignore")
    occurrences = contenu.count(CADRATIN)

    assert not occurrences, (
        f"{rel} porte {occurrences} tiret(s) cadratin.\n\n"
        "Il se distingue mal d'un tiret ordinaire à la relecture et n'appartient "
        "pas à la typographie de ce dépôt. Selon la phrase, il se remplace par "
        "une virgule, un deux-points, ou rien."
    )
