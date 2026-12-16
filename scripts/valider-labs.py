#!/usr/bin/env python3
"""Éprouve chaque lab dans les DEUX sens, par dsoxlab, et écrit son verdict.

Pour chaque lab, dans l'ordre de meta.yml :

    dsoxlab clean <id>     on part d'un état connu
    dsoxlab run   <id>     l'état de départ est posé
    dsoxlab check <id>     AUCUN test ne doit passer : le travail n'est pas fait
    (la solution de référence est déchiffrée en mémoire et jouée sur rudder.lab)
    dsoxlab check <id>     TOUS les tests doivent passer
    dsoxlab reset <id>     la remise à zéro repart du début
    dsoxlab check <id>     AUCUN test ne doit passer, de nouveau
    dsoxlab clean <id>

Le verdict va dans `validation-labs.json`, versionné. Le cycle prouve que les
tests distinguent l'état de départ de l'état d'arrivée. Il ne dit pas si la
question posée vaut la peine : cela reste une relecture.

Il faut les trois machines provisionnées (`dsoxlab provision`) et le fichier
`.vault-pass`. Une seule campagne à la fois : elle prend les machines du
catalogue pour elle.

Usage :
    python3 scripts/valider-labs.py                # tout le catalogue
    python3 scripts/valider-labs.py --lab <id>     # un seul lab
    python3 scripts/valider-labs.py --check        # relit les verdicts enregistrés
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verdict_check
from lecture_yaml import lire_yaml

RACINE = Path(__file__).resolve().parent.parent
LABS = RACINE / "labs"
VERDICTS = RACINE / "validation-labs.json"
VAULT = RACINE / ".vault-pass"
SERVEUR = "rudder.lab"


class EtapeEnEchec(RuntimeError):
    """Une commande du cycle a échoué : le lab ne peut pas être jugé VALIDE."""


@dataclass
class Verdict:
    """Ce qu'on a mesuré d'un lab, et ce qui permet d'en juger."""

    id: str
    chemin: str
    verdict: str = verdict_check.ROUGE
    score_avant: int | None = None
    score_apres: int | None = None
    score_apres_reset: int | None = None
    tests: str | None = None
    duree_s: float = 0.0
    pourquoi: str = ""


def _dsoxlab(*args: str, timeout: int = 1800) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["dsoxlab", *args],
        cwd=RACINE,
        env=dict(os.environ, LAB_HOME=str(RACINE)),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )


def _etape(*args: str) -> None:
    res = _dsoxlab(*args)
    if res.returncode != 0:
        raise EtapeEnEchec(
            f"`dsoxlab {args[0]}` a échoué (rc={res.returncode}) : "
            f"{(res.stderr or res.stdout)[-400:]}"
        )


def _ssh_config() -> Path:
    cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    return cache / "dsoxlab" / str(lire_yaml(RACINE / "meta.yml")["repo"]["id"]) / "ssh_config"


def _poser_la_solution(lab: Path) -> None:
    """Joue la solution sur le serveur, sans jamais l'écrire en clair sur le disque."""
    clair = subprocess.run(
        ["ansible-vault", "view", "--vault-password-file", str(VAULT),
         str(lab / "challenge" / "solution.sh")],
        cwd=RACINE,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    if clair.returncode != 0:
        raise EtapeEnEchec(f"solution indéchiffrable : {clair.stderr[-300:]}")
    pose = subprocess.run(
        ["ssh", "-F", str(_ssh_config()), SERVEUR, "bash -s"],
        input=clair.stdout,
        capture_output=True,
        text=True,
        timeout=1800,
        check=False,
    )
    if pose.returncode != 0:
        raise EtapeEnEchec(
            f"la solution a échoué (rc={pose.returncode}) : "
            f"{(pose.stderr or pose.stdout)[-400:]}"
        )


def _aucun_test_ne_passe(v: Verdict, identifiant: str, moment: str) -> int | None:
    """Joue `check` et exige zéro test réussi. Rend la note, ou None si jugé."""
    lu = verdict_check.lire(_dsoxlab("check", identifiant, "--json").stdout)
    if not verdict_check.a_mesure(lu):
        v.verdict = verdict_check.SKIP
        v.pourquoi = f"{moment}, {verdict_check.pourquoi_rien_mesure(lu)}"
        return None
    if lu["passed"] != 0:
        v.pourquoi = f"{moment}, {lu['passed']} test(s) sur {lu['total']} passent déjà."
        return None
    return lu["score"]


def _cycle(v: Verdict, identifiant: str, lab: Path) -> None:
    _etape("clean", identifiant, "--yes")
    _etape("run", identifiant)
    v.score_avant = _aucun_test_ne_passe(v, identifiant, "avant tout travail")
    if v.score_avant is None:
        return

    _poser_la_solution(lab)
    lu = verdict_check.lire(_dsoxlab("check", identifiant, "--json").stdout)
    if not verdict_check.a_mesure(lu):
        v.verdict = verdict_check.SKIP
        v.pourquoi = f"après la solution, {verdict_check.pourquoi_rien_mesure(lu)}"
        return
    v.score_apres = lu["score"]
    v.tests = f"{lu['passed']}/{lu['total']}"
    # On juge sur les TESTS : le score perd les points des indices déjà lus sur
    # ce poste, et le lab n'y est pour rien.
    if lu["passed"] != lu["total"]:
        v.pourquoi = (
            f"la solution ne passe que {v.tests} tests : {', '.join(lu['echecs'])}"
        )
        return

    _etape("reset", identifiant, "--yes")
    v.score_apres_reset = _aucun_test_ne_passe(v, identifiant, "après reset")
    if v.score_apres_reset is not None:
        v.verdict = verdict_check.VALIDE


def valider(identifiant: str, lab: Path) -> Verdict:
    """Le cycle complet sur un lab. Le nettoyage final compte dans le verdict."""
    v = Verdict(id=identifiant, chemin=lab.relative_to(LABS).as_posix())
    debut = time.monotonic()
    try:
        _cycle(v, identifiant, lab)
    except (EtapeEnEchec, subprocess.TimeoutExpired) as erreur:
        v.verdict = verdict_check.ROUGE
        v.pourquoi = str(erreur)
    try:
        _etape("clean", identifiant, "--yes")
    except (EtapeEnEchec, subprocess.TimeoutExpired) as erreur:
        v.verdict = verdict_check.ROUGE
        v.pourquoi = f"{v.pourquoi} Nettoyage final : {erreur}".strip()
    v.duree_s = round(time.monotonic() - debut, 1)
    return v


def labs_du_catalogue() -> list[tuple[str, Path]]:
    """[(id, répertoire), ...] dans l'ordre de meta.yml."""
    chemins = [
        LABS / rel
        for section in lire_yaml(RACINE / "meta.yml").get("sections") or []
        for rel in section.get("labs") or []
    ]
    return [(str(lire_yaml(p / "lab.yaml")["id"]), p) for p in chemins]


def charger_verdicts() -> dict[str, dict]:
    if not VERDICTS.is_file():
        return {}
    return json.loads(VERDICTS.read_text(encoding="utf-8")).get("labs", {})


def ecrire_verdicts(labs: dict[str, dict]) -> None:
    versions = lire_yaml(RACINE / "shared" / "versions.yml")
    document = {
        "genere_le": time.strftime("%Y-%m-%d %H:%M:%S"),
        "dsoxlab": _dsoxlab("--version").stdout.strip(),
        "rudder": versions["rudder_paquet"],
        "labs": dict(sorted(labs.items())),
    }
    VERDICTS.write_text(
        json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def relire() -> int:
    """`--check` : chaque lab du catalogue a un verdict, et aucun n'est ROUGE."""
    enregistres = charger_verdicts()
    absents = [i for i, _ in labs_du_catalogue() if i not in enregistres]
    for identifiant, v in enregistres.items():
        if v["verdict"] != verdict_check.VALIDE:
            print(f"{v['verdict']} {identifiant} : {v['pourquoi']}", file=sys.stderr)
    if absents:
        print(f"sans verdict : {', '.join(absents)}", file=sys.stderr)
        return verdict_check.RC_UN_ROUGE
    print(f"{len(enregistres)} lab(s) relus")
    return verdict_check.code_de_sortie(enregistres)


def main() -> int:
    analyseur = argparse.ArgumentParser(
        description="Éprouve chaque lab dans les deux sens et écrit son verdict.",
    )
    analyseur.add_argument("--lab", help="un seul lab, par son id")
    analyseur.add_argument(
        "--check", action="store_true", help="relit les verdicts sans rien rejouer"
    )
    arguments = analyseur.parse_args()
    if arguments.check:
        return relire()

    if not VAULT.is_file():
        print(".vault-pass absent : les solutions ne se déchiffrent pas.", file=sys.stderr)
        return 2
    a_jouer = [(i, p) for i, p in labs_du_catalogue() if arguments.lab in (None, i)]
    if not a_jouer:
        print(f"aucun lab ne porte l'id {arguments.lab}", file=sys.stderr)
        return 2

    resultats = charger_verdicts()
    joues: dict[str, dict] = {}
    for rang, (identifiant, lab) in enumerate(a_jouer, start=1):
        print(f"[{rang}/{len(a_jouer)}] {identifiant} ... ", end="", flush=True)
        v = valider(identifiant, lab)
        joues[identifiant] = asdict(v) | {"date": time.strftime("%Y-%m-%d")}
        print(
            f"{v.verdict} {v.score_avant} -> {v.score_apres} -> "
            f"{v.score_apres_reset} ({v.duree_s}s)"
        )
        if v.pourquoi:
            print(f"      {v.pourquoi}")
        # Au fil de l'eau : une campagne interrompue garde ce qu'elle a mesuré.
        ecrire_verdicts(resultats | joues)
    return verdict_check.code_de_sortie(joues)


if __name__ == "__main__":
    raise SystemExit(main())
