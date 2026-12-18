"""test_functional.py : rudder-deposer-une-technique

Les objets du serveur se lisent par l'API, avec le jeton système. L'effet se
lit sur les agents, après un run lancé par le contrôle lui-même.

1. Le serveur liste noyau_lab en 1.1, avec le paramètre `routage`.
2. La directive « Noyau web-02 » emploie la 1.1, swappiness 10 et routage 1.
3. Après un run, le noyau de web-02 emploie 10 et 1, et le fichier
   /etc/sysctl.d/90-lab.conf porte les deux lignes.
4. Après un run, web-01 garde 60 et 0, sans fichier 90-lab.conf.
5. Le contrôle remet web-02 à 60 et 0, fichier compris : le run suivant
   rétablit 10 et 1.

Au départ, la 1.0 s'applique déjà à web-02 seule : les contrôles 4 et 5
seraient vrais sans rien faire. Ils ne comptent donc que si le 3 passe, et le
3 ne compte que si la directive emploie la 1.1.
"""

from __future__ import annotations

import json
import time
from typing import Any

import pytest

from conftest import lab_host, message

SERVEUR = "rudder.lab"
TEMOIN = "web-01.lab"
CIBLE = "web-02.lab"
TECHNIQUE = "noyau_lab"
VERSION = "1.1"
DIRECTIVE = "Noyau web-02"
VOULU = {"swappiness": "10", "routage": "1"}
ORIGINE = ["60", "0"]
CIBLE_VALEURS = ["10", "1"]
FICHIER = "/etc/sysctl.d/90-lab.conf"
LIGNES = ["vm.swappiness=10", "net.ipv4.ip_forward=1"]
API = "https://localhost/rudder/api/latest"
JETON = "/var/rudder/run/api-token-header"
SYSCTL = "/usr/sbin/sysctl -n vm.swappiness net.ipv4.ip_forward"


@pytest.fixture(scope="module")
def serveur() -> Any:
    return lab_host(SERVEUR)


@pytest.fixture(scope="module")
def temoin() -> Any:
    return lab_host(TEMOIN)


@pytest.fixture(scope="module")
def cible() -> Any:
    return lab_host(CIBLE)


def _api(serveur, chemin: str) -> dict:
    for _ in range(12):
        res = serveur.run(f"curl -k -s -H @{JETON} '{API}{chemin}'")
        if res.rc == 0:
            try:
                return json.loads(res.stdout)["data"]
            except (ValueError, KeyError):
                pass
        time.sleep(5)
    pytest.fail(
        message(
            en=f"The Rudder API does not answer on {chemin}. Is rudder-jetty running on rudder.lab?",
            fr=f"L'API de Rudder ne répond pas sur {chemin}. rudder-jetty tourne-t-il sur rudder.lab ?",
        )
    )


def _versions(serveur) -> list[str]:
    return [t["version"] for t in _api(serveur, f"/techniques/{TECHNIQUE}")["techniques"]]


def _valeurs_de_la_directive(serveur) -> tuple[dict | None, dict[str, str]]:
    """La directive, et ses valeurs rangées par nom de paramètre."""
    directives = _api(serveur, "/directives")["directives"]
    directive = next((d for d in directives if d["displayName"] == DIRECTIVE), None)
    if directive is None:
        return None, {}
    version = directive["techniqueVersion"]
    if version not in _versions(serveur):
        return directive, {}
    parametres = _api(serveur, f"/techniques/{TECHNIQUE}/{version}")["techniques"][0].get("parameters", [])
    noms = {p["id"].upper(): p["name"] for p in parametres}
    valeurs: dict[str, str] = {}
    pile = [directive.get("parameters", {}).get("section", {})]
    while pile:
        section = pile.pop()
        for var in section.get("vars", []):
            nom = noms.get(var["var"]["name"].upper())
            if nom:
                valeurs[nom] = str(var["var"].get("value", "")).strip()
        pile.extend(s["section"] for s in section.get("sections", []))
    return directive, valeurs


def _directive_en_1_1(serveur) -> bool:
    directive, valeurs = _valeurs_de_la_directive(serveur)
    return bool(directive) and directive["techniqueVersion"] == VERSION and valeurs == VOULU


def _run(machine) -> None:
    machine.run("rudder agent update")
    machine.run("rudder agent run")


def _noyau(machine) -> list[str]:
    return machine.run(SYSCTL).stdout.split()


def _lignes(machine) -> list[str]:
    fichier = machine.file(FICHIER)
    if not fichier.exists:
        return []
    return [ligne.replace(" ", "") for ligne in fichier.content_string.splitlines() if ligne.strip()]


@pytest.fixture(scope="module")
def cible_appliquee(serveur, cible) -> bool:
    """Contrôle 3, joué une fois : la directive en 1.1, puis web-02 à 10 et 1."""
    if not _directive_en_1_1(serveur):
        return False
    for _ in range(4):
        _run(cible)
        if _noyau(cible) == CIBLE_VALEURS and sorted(_lignes(cible)) == sorted(LIGNES):
            return True
        time.sleep(5)
    return False


def _exiger_le_controle_3(cible_appliquee: bool) -> None:
    if not cible_appliquee:
        pytest.fail(
            message(
                en="Not counted yet: this check only counts once web-02 applies version 1.1 (check 3).",
                fr="Pas encore compté : ce contrôle ne compte que si web-02 applique la 1.1 (contrôle 3).",
            )
        )


# ----------------------------------------------------------------------
# 1. Le serveur liste la 1.1.
# ----------------------------------------------------------------------
def test_le_serveur_liste_la_version_1_1(serveur):
    versions = _versions(serveur)
    assert VERSION in versions, message(
        en=f"The server lists {TECHNIQUE} in versions {versions}, not {VERSION}. An import that answers "
        "success does not prove the deposit: read the versions with GET /techniques/noyau_lab. "
        "Did you rename the archive entry `technique` to `technique.yml`?",
        fr=f"Le serveur liste {TECHNIQUE} en versions {versions}, pas en {VERSION}. Un import qui répond "
        "success ne prouve pas le dépôt : lisez les versions par GET /techniques/noyau_lab. "
        "Avez-vous renommé l'entrée `technique` de l'archive en `technique.yml` ?",
    )
    parametres = _api(serveur, f"/techniques/{TECHNIQUE}/{VERSION}")["techniques"][0].get("parameters", [])
    noms = sorted(p["name"] for p in parametres)
    assert "routage" in noms, message(
        en=f"Version {VERSION} on the server has the parameters {noms}, without `routage`. "
        "Deposit the 1.1 committed in ~/noyau_lab.",
        fr=f"La {VERSION} du serveur a les paramètres {noms}, sans `routage`. "
        "Déposez la 1.1 commitée dans ~/noyau_lab.",
    )


# ----------------------------------------------------------------------
# 2. La directive emploie la 1.1, avec les valeurs demandées.
# ----------------------------------------------------------------------
def test_la_directive_emploie_la_1_1(serveur):
    directive, valeurs = _valeurs_de_la_directive(serveur)
    assert directive is not None, message(
        en=f"No directive is named {DIRECTIVE!r} any more. Run `dsoxlab reset` to get it back.",
        fr=f"Plus aucune directive ne s'appelle {DIRECTIVE!r}. Jouez `dsoxlab reset` pour la retrouver.",
    )
    assert directive["techniqueVersion"] == VERSION, message(
        en=f"{DIRECTIVE!r} still uses version {directive['techniqueVersion']}. Depositing a version "
        "changes no directive: move it with a POST on /directives/<id>.",
        fr=f"{DIRECTIVE!r} emploie encore la {directive['techniqueVersion']}. Déposer une version "
        "ne change aucune directive : faites-la passer par un POST sur /directives/<id>.",
    )
    assert valeurs == VOULU, message(
        en=f"{DIRECTIVE!r} has the values {valeurs}, {VOULU} expected.",
        fr=f"{DIRECTIVE!r} a les valeurs {valeurs}, {VOULU} attendu.",
    )


# ----------------------------------------------------------------------
# 3. Sur web-02, le noyau emploie les deux valeurs.
# ----------------------------------------------------------------------
def test_web_02_applique_la_1_1(serveur, cible, cible_appliquee):
    if not _directive_en_1_1(serveur):
        pytest.fail(
            message(
                en=f"Not counted yet: {DIRECTIVE!r} must use version {VERSION} with {VOULU} (check 2).",
                fr=f"Pas encore compté : {DIRECTIVE!r} doit employer la {VERSION} avec {VOULU} (contrôle 2).",
            )
        )
    assert cible_appliquee, message(
        en=f"After a run, web-02 reads {_noyau(cible)} (swappiness, ip_forward), {CIBLE_VALEURS} expected, "
        f"and {FICHIER} holds {_lignes(cible)}. Is the rule {DIRECTIVE!r} still enabled on web-02? "
        "Run `sudo rudder agent run` there and read its output.",
        fr=f"Après un run, web-02 lit {_noyau(cible)} (swappiness, ip_forward), {CIBLE_VALEURS} attendu, "
        f"et {FICHIER} contient {_lignes(cible)}. La règle {DIRECTIVE!r} vise-t-elle toujours web-02 ? "
        "Lancez-y `sudo rudder agent run` et lisez sa sortie.",
    )


# ----------------------------------------------------------------------
# 4. web-01 garde ses valeurs d'origine.
# ----------------------------------------------------------------------
def test_web_01_garde_ses_valeurs(temoin, cible_appliquee):
    _exiger_le_controle_3(cible_appliquee)
    _run(temoin)
    assert _noyau(temoin) == ORIGINE and not temoin.file(FICHIER).exists, message(
        en=f"After a run, web-01 reads {_noyau(temoin)}, {ORIGINE} expected, and {FICHIER} "
        f"{'exists' if temoin.file(FICHIER).exists else 'is absent'}. Only web-02 must change.",
        fr=f"Après un run, web-01 lit {_noyau(temoin)}, {ORIGINE} attendu, et {FICHIER} "
        f"{'existe' if temoin.file(FICHIER).exists else 'est absent'}. Seule web-02 doit changer.",
    )


# ----------------------------------------------------------------------
# 5. Un écart sur web-02 est réparé au run suivant.
# ----------------------------------------------------------------------
def test_un_ecart_sur_web_02_est_repare(cible, cible_appliquee):
    _exiger_le_controle_3(cible_appliquee)
    cible.run(f"printf 'vm.swappiness=60\\n' > {FICHIER}")
    cible.run("/usr/sbin/sysctl -q -w vm.swappiness=60 net.ipv4.ip_forward=0")
    assert _noyau(cible) == ORIGINE, message(
        en="The check could not put web-02 back to 60 and 0.",
        fr="Le contrôle n'a pas pu remettre web-02 à 60 et 0.",
    )
    cible.run("rudder agent run")
    assert _noyau(cible) == CIBLE_VALEURS and sorted(_lignes(cible)) == sorted(LIGNES), message(
        en=f"The check set web-02 to 60 and 0. After a run, it reads {_noyau(cible)} and {FICHIER} "
        f"holds {_lignes(cible)}: version {VERSION} does not repair the drift.",
        fr=f"Le contrôle a remis web-02 à 60 et 0. Après un run, il lit {_noyau(cible)} et {FICHIER} "
        f"contient {_lignes(cible)} : la {VERSION} ne répare pas l'écart.",
    )
