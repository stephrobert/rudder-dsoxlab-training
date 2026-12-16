"""Aucune solution ne part en clair, et chaque lab a la sienne.

Ces tests tournent sans `.vault-pass` : tout le monde peut les jouer, la CI
comprise.
"""

import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
LABS = REPO / "labs"
ENTETE_VAULT = b"$ANSIBLE_VAULT"


def labs() -> list[Path]:
    return sorted(f.parent for f in LABS.rglob("lab.yaml"))


def test_il_y_a_des_labs() -> None:
    assert labs(), "aucun lab.yaml trouvé sous labs/"


@pytest.mark.parametrize("lab", labs(), ids=lambda p: p.name)
def test_la_solution_du_lab_est_chiffree(lab: Path) -> None:
    solution = lab / "challenge" / "solution.sh"
    assert solution.is_file(), (
        f"{lab.name} n'a pas de challenge/solution.sh : le lab ne peut pas être "
        "éprouvé dans les deux sens."
    )
    assert solution.read_bytes().startswith(ENTETE_VAULT), (
        f"{solution.relative_to(REPO)} n'est pas chiffré. Chiffrez-le avec : "
        "ansible-vault encrypt --vault-password-file .vault-pass <fichier>"
    )


def test_aucune_autre_solution_en_clair() -> None:
    """Un fichier `solution*` rangé ailleurs échapperait au test précédent."""
    en_clair = [
        str(f.relative_to(REPO))
        for f in LABS.rglob("*")
        if f.is_file()
        and "solution" in f.relative_to(LABS).as_posix().split("/", 1)[-1]
        and not f.read_bytes().startswith(ENTETE_VAULT)
    ]
    assert not en_clair, f"solution(s) en clair : {en_clair}"


@pytest.mark.parametrize("secret", [".vault-pass", "ssh/id_ed25519"])
def test_le_secret_n_est_pas_versionne(secret: str) -> None:
    proc = subprocess.run(
        ["git", "ls-files", "--error-unmatch", secret],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode != 0, (
        f"{secret} est suivi par git. Retirez-le de l'index "
        f"(git rm --cached {secret}), puis changez-le : il reste dans l'historique."
    )
