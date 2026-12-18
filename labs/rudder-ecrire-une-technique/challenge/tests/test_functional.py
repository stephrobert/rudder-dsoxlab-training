"""test_functional.py : rudder-ecrire-une-technique

Le contrôle ne lit pas le dossier de travail : il clone le dépôt
~/bannissement de poste-rudder.lab dans un dossier neuf, donc seul ce qui est
commité compte. Il y écrit son propre cas de test, avec des durées tirées au
hasard, puis joue `rudderc test` quatre fois :

1. une première durée V1 ;
2. une seconde durée V2 ;
3. V2 encore, sans rien changer : rien ne doit être réparé, fail2ban ne
   doit pas redémarrer ;
4. V2 après une retouche du fichier à la main : la valeur doit revenir.

Aucun test n'est vrai au départ : le dépôt ne contient pas de technique, et
fail2ban n'est pas installé.
"""

from __future__ import annotations

import contextlib
import json
import random
import time
import uuid
from typing import Any

import pytest
import yaml

from conftest import lab_host, message

POSTE = "poste-rudder.lab"
DEPOT = "/home/ansible/bannissement"
BIBLIOTHEQUE = "/opt/rudder-lib/tree"
FICHIER = "/etc/fail2ban/jail.d/bannissement.local"
ID_TECHNIQUE = "bannissement_ssh"
PARAMETRE = "duree_bannissement"


def _evenements(donnees: Any) -> list[str]:
    """Tous les `event_type` du rapport de `rudderc test`, où qu'ils soient."""
    trouves: list[str] = []
    if isinstance(donnees, dict):
        if isinstance(donnees.get("event_type"), str):
            trouves.append(donnees["event_type"])
        for valeur in donnees.values():
            trouves.extend(_evenements(valeur))
    elif isinstance(donnees, list):
        for valeur in donnees:
            trouves.extend(_evenements(valeur))
    return trouves


class Banc:
    """Un clone neuf du dépôt, et les passages de `rudderc test` qu'on y joue."""

    def __init__(self, poste: Any) -> None:
        self.poste = poste
        self.clone = f"/tmp/controle-{uuid.uuid4().hex[:8]}"
        self.erreur_clone = ""
        res = poste.run(
            f"runuser -u ansible -- git clone -q {DEPOT} {self.clone}"
            f" && chmod -R go-w {self.clone}"
        )
        if res.rc != 0:
            self.erreur_clone = (res.stderr or res.stdout).strip()

    def executer(self, commande: str) -> tuple[int, str]:
        """Rend (code, sortie) d'une commande, quel que soit son code.

        testinfra prend un code 255 pour une coupure SSH et lève. Or
        `fail2ban-client` rend 255 quand sa configuration est refusée : c'est
        un résultat à noter, pas une panne. Le code passe donc par la sortie.
        """
        res = self.poste.run(f"{{ {commande} ; }} 2>&1; echo \"__rc=$?\"")
        texte, _, code = res.stdout.rpartition("__rc=")
        return (int(code.strip()) if code.strip().isdigit() else -1), texte

    def lire(self, chemin: str) -> str | None:
        res = self.poste.run(f"cat {self.clone}/{chemin}")
        return res.stdout if res.rc == 0 else None

    def construire(self) -> Any:
        return self.poste.run(
            f"runuser -u ansible -- sh -c 'umask 022; cd {self.clone}"
            f" && rudderc build -l {BIBLIOTHEQUE}'"
        )

    def passage(self, valeur: int) -> tuple[int, list[str], str]:
        """Joue la technique avec `valeur`, rend (code, événements, sortie)."""
        # `rudderc test` exige un champ `check` : un `true` neutre, la valeur
        # se lit ensuite au service, par self.bantime().
        cas = f"params:\\n  {PARAMETRE}: '{valeur}'\\ncheck:\\n  - sh: 'true'\\n"
        self.poste.run(f"mkdir -p {self.clone}/tests && printf \"{cas}\" > {self.clone}/tests/controle.yml")
        self.poste.run(f"rm -f {self.clone}/target/controle.json")
        code, sortie = self.executer(
            f"umask 022; cd {self.clone} && rudderc test -l {BIBLIOTHEQUE} controle"
        )
        rapport = self.lire("target/controle.json")
        evenements: list[str] = []
        if rapport:
            with contextlib.suppress(ValueError):
                evenements = _evenements(json.loads(rapport))
        return code, evenements, sortie[-1500:]

    def bantime(self) -> str:
        """La durée que fail2ban emploie vraiment, lue au service."""
        valeur = ""
        for _ in range(10):
            code, sortie = self.executer("fail2ban-client get sshd bantime")
            valeur = sortie.strip()
            if code == 0 and valeur.isdigit():
                return valeur
            time.sleep(1)
        return ""

    def pid(self) -> str:
        return self.poste.run("systemctl show -p MainPID --value fail2ban").stdout.strip()

    def retirer(self) -> None:
        self.poste.run(f"rm -rf {self.clone}")


@pytest.fixture(scope="module")
def banc() -> Any:
    b = Banc(lab_host(POSTE))
    yield b
    b.retirer()


@pytest.fixture(scope="module")
def resultats(banc: Banc) -> dict[str, Any]:
    """Les quatre passages, joués une seule fois pour tous les tests."""
    v1 = random.randint(1000, 4999)  # noqa: S311 - une valeur de test, pas un secret
    v2 = random.randint(5000, 9999)  # noqa: S311
    r: dict[str, Any] = {"v1": v1, "v2": v2}
    if banc.erreur_clone or banc.lire("technique.yml") is None:
        return r
    r["p1"] = banc.passage(v1)
    r["bantime1"] = banc.bantime()
    r["p2"] = banc.passage(v2)
    r["bantime2"] = banc.bantime()
    pid_avant = banc.pid()
    r["p3"] = banc.passage(v2)
    r["pid"] = (pid_avant, banc.pid())
    banc.executer(f"sed -i 's/^bantime.*/bantime = 42/' {FICHIER} && fail2ban-client reload")
    r["bantime_retouche"] = banc.bantime()
    r["p4"] = banc.passage(v2)
    r["bantime4"] = banc.bantime()
    return r


def _exiger_technique(banc: Banc) -> str:
    assert not banc.erreur_clone, message(
        en=f"Could not clone {DEPOT} on poste-rudder.lab: {banc.erreur_clone}",
        fr=f"Impossible de cloner {DEPOT} sur poste-rudder.lab : {banc.erreur_clone}",
    )
    texte = banc.lire("technique.yml")
    assert texte is not None, message(
        en="No technique.yml is committed in ~/bannissement. Write it, then `git add` and `git commit` it.",
        fr="Aucun technique.yml n'est commité dans ~/bannissement. Écrivez-le, puis faites `git add` et `git commit`.",
    )
    return texte


def _exiger_seconde_valeur(resultats: dict[str, Any]) -> None:
    assert resultats.get("bantime2") == str(resultats["v2"]), message(
        en="The technique does not follow a change of duree_bannissement yet. Fix that first: this check depends on it.",
        fr="La technique ne suit pas encore un changement de duree_bannissement. Corrigez d'abord ce point : ce contrôle en dépend.",
    )


def test_la_technique_commitee_se_construit(banc: Banc) -> None:
    texte = _exiger_technique(banc)
    res = banc.construire()
    assert res.rc == 0, message(
        en=f"`rudderc build` fails on the committed technique:\n{(res.stdout + res.stderr)[-1500:]}",
        fr=f"`rudderc build` échoue sur la technique commitée :\n{(res.stdout + res.stderr)[-1500:]}",
    )
    technique = yaml.safe_load(texte) or {}
    assert technique.get("id") == ID_TECHNIQUE, message(
        en=f"The technique id is {technique.get('id')!r}, the brief asks for {ID_TECHNIQUE!r}.",
        fr=f"L'id de la technique vaut {technique.get('id')!r}, l'énoncé demande {ID_TECHNIQUE!r}.",
    )
    noms = [p.get("name") for p in technique.get("params") or [] if isinstance(p, dict)]
    assert PARAMETRE in noms, message(
        en=f"The technique declares no parameter named {PARAMETRE} (found: {noms}).",
        fr=f"La technique ne déclare aucun paramètre nommé {PARAMETRE} (trouvés : {noms}).",
    )


def test_fail2ban_emploie_la_premiere_valeur(banc: Banc, resultats: dict[str, Any]) -> None:
    _exiger_technique(banc)
    code, _, sortie = resultats["p1"]
    assert code == 0, message(
        en=f"`rudderc test` fails with duree_bannissement = {resultats['v1']}:\n{sortie}",
        fr=f"`rudderc test` échoue avec duree_bannissement = {resultats['v1']} :\n{sortie}",
    )
    assert resultats["bantime1"] == str(resultats["v1"]), message(
        en=(
            f"After a run with duree_bannissement = {resultats['v1']}, fail2ban bans for "
            f"{resultats['bantime1'] or 'nothing readable'}. Is fail2ban installed, and does it reload "
            "when the file changes?"
        ),
        fr=(
            f"Après un passage avec duree_bannissement = {resultats['v1']}, fail2ban bannit pour "
            f"{resultats['bantime1'] or 'une durée illisible'}. fail2ban est-il installé, et "
            "se recharge-t-il quand le fichier change ?"
        ),
    )


def test_fail2ban_suit_une_seconde_valeur(banc: Banc, resultats: dict[str, Any]) -> None:
    _exiger_technique(banc)
    code, _, sortie = resultats["p2"]
    assert code == 0, message(
        en=f"`rudderc test` fails with duree_bannissement = {resultats['v2']}:\n{sortie}",
        fr=f"`rudderc test` échoue avec duree_bannissement = {resultats['v2']} :\n{sortie}",
    )
    assert resultats["bantime2"] == str(resultats["v2"]), message(
        en=(
            f"duree_bannissement went from {resultats['v1']} to {resultats['v2']}, but fail2ban bans for "
            f"{resultats['bantime2'] or 'nothing readable'}. Is the value written in the file a parameter, "
            "and does the reload follow the file change?"
        ),
        fr=(
            f"duree_bannissement est passé de {resultats['v1']} à {resultats['v2']}, mais fail2ban bannit pour "
            f"{resultats['bantime2'] or 'une durée illisible'}. La valeur écrite vient-elle du paramètre, et "
            "le rechargement suit-il le changement du fichier ?"
        ),
    )


def test_un_passage_de_plus_ne_relance_rien(banc: Banc, resultats: dict[str, Any]) -> None:
    _exiger_technique(banc)
    _exiger_seconde_valeur(resultats)
    code, evenements, sortie = resultats["p3"]
    assert code == 0, message(
        en=f"A second run with the same value fails:\n{sortie}",
        fr=f"Un second passage avec la même valeur échoue :\n{sortie}",
    )
    repares = evenements.count("result_repaired")
    assert repares == 0, message(
        en=f"A run with nothing to change still repairs {repares} item(s). Each method must only act when needed.",
        fr=f"Un passage sans rien à changer répare encore {repares} élément(s). Chaque méthode ne doit agir que si besoin.",
    )
    avant, apres = resultats["pid"]
    assert avant == apres, message(
        en="fail2ban restarted during a run with nothing to change. Tie the reload to the file change.",
        fr="fail2ban a redémarré pendant un passage sans rien à changer. Liez le rechargement au changement du fichier.",
    )


def test_un_fichier_change_a_la_main_est_remis(banc: Banc, resultats: dict[str, Any]) -> None:
    _exiger_technique(banc)
    _exiger_seconde_valeur(resultats)
    code, _, sortie = resultats["p4"]
    assert code == 0, message(
        en=f"The run after a manual edit fails:\n{sortie}",
        fr=f"Le passage qui suit une retouche à la main échoue :\n{sortie}",
    )
    assert resultats["bantime4"] == str(resultats["v2"]), message(
        en=(
            f"{FICHIER} was set to bantime = 42 by hand. After a run, fail2ban bans for "
            f"{resultats['bantime4'] or 'nothing readable'} instead of {resultats['v2']}. "
            "The technique must put the value back, and fail2ban must reload."
        ),
        fr=(
            f"{FICHIER} a été mis à bantime = 42 à la main. Après un passage, fail2ban bannit pour "
            f"{resultats['bantime4'] or 'une durée illisible'} au lieu de {resultats['v2']}. "
            "La technique doit remettre la valeur, et fail2ban doit se recharger."
        ),
    )
