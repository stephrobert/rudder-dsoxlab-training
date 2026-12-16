"""Le contrôle des leçons en ligne ne laisse passer que le 404 annoncé."""

from __future__ import annotations

import importlib.util
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("verifier_liens", RACINE / "scripts" / "verifier-liens.py")
liens = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(liens)

ATTENTE = frozenset({"lab-en-attente"})


def _rapport(*problemes: dict, **champs) -> dict:
    return {"labs_checked": 2, "doc_urls_checked": True, "doc_urls_unreachable": [], "issues": list(problemes), **champs}


def _probleme(lab: str, code: int = 404, kind: str = "doc_url") -> dict:
    return {"kind": kind, "lab": lab, "message": f"HTTP {code}", "params": {"code": code, "url": "https://exemple.test/"}}


def test_tout_repond():
    assert liens.trier(_rapport(), ATTENTE) == ([], [])


def test_le_404_d_un_lab_en_attente_passe():
    erreurs, attendues = liens.trier(_rapport(_probleme("lab-en-attente")), ATTENTE)
    assert not erreurs and len(attendues) == 1


def test_le_404_d_un_autre_lab_est_refuse():
    assert liens.trier(_rapport(_probleme("autre-lab")), ATTENTE)[0]


def test_une_autre_erreur_d_un_lab_en_attente_est_refusee():
    assert liens.trier(_rapport(_probleme("lab-en-attente", 500)), ATTENTE)[0]
    assert liens.trier(_rapport(_probleme("lab-en-attente", kind="structure")), ATTENTE)[0]


def test_un_lien_sans_reponse_est_refuse():
    assert liens.trier(_rapport(doc_urls_unreachable=["https://exemple.test/"]), ATTENTE)[0]


def test_un_controle_qui_n_a_rien_lu_est_refuse():
    assert liens.trier(_rapport(doc_urls_checked=False), ATTENTE)[0]
    assert liens.trier(_rapport(labs_checked=0), ATTENTE)[0]


def test_les_labs_en_attente_existent():
    for lab in liens.EN_ATTENTE:
        assert (RACINE / "labs" / lab / "lab.yaml").is_file(), lab
