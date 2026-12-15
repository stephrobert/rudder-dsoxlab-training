"""test_functional.py : rudder-premiere-regle

Ces tests lisent l'état réel : les directives, les règles et la conformité
que l'API du serveur expose, et ce que `dpkg-query` et `systemctl` disent sur
les agents après un run forcé par le test lui-même. Ils ne regardent jamais
les commandes tapées ni les clics.

Aucun n'est vrai au départ : le setup retire toute directive et toute règle
de l'utilisateur, et purge redis-server et vsftpd des trois machines.
"""

from __future__ import annotations

import json
import time
from typing import Any

import pytest

from conftest import lab_host, message

AGENTS = ("web-01.lab", "web-02.lab")
SERVEUR = "rudder.lab"
API = "https://localhost/rudder/api/latest"
JETON = "/var/rudder/run/api-token-header"
UUID = "/opt/rudder/etc/uuid.hive"
PAQUET = "redis-server"
SERVICE = "redis-server"
PAQUET_EN_ATTENTE = "vsftpd"
TECHNIQUE = "packageManagement"


@pytest.fixture(scope="module")
def agents() -> dict[str, Any]:
    return {nom: lab_host(nom) for nom in AGENTS}


def _api(host, chemin: str) -> dict:
    res = host.run(f"curl -k -s -H @{JETON} '{API}{chemin}'")
    assert res.rc == 0 and res.stdout.strip(), message(
        en=f"The Rudder API does not answer on {chemin}. Is rudder-jetty running on {SERVEUR}?",
        fr=f"L'API de Rudder ne répond pas sur {chemin}. rudder-jetty tourne-t-il sur {SERVEUR} ?",
    )
    return json.loads(res.stdout)


def _paquets_voulus(section: dict) -> list[tuple[str, str]]:
    """Les couples (paquet, état) d'une directive Packages, à toute profondeur."""
    trouves: list[tuple[str, str]] = []
    valeurs = {v["var"]["name"]: v["var"]["value"] for v in section.get("vars", [])}
    if "PACKAGE_LIST" in valeurs:
        trouves.append((valeurs["PACKAGE_LIST"].strip(), valeurs.get("PACKAGE_STATE", "").strip()))
    for sous in section.get("sections", []):
        trouves.extend(_paquets_voulus(sous["section"]))
    return trouves


def _directives_qui_veulent(host, paquet: str) -> list[dict]:
    directives = _api(host, "/directives")["data"]["directives"]
    return [
        d
        for d in directives
        if not d.get("system")
        and d.get("techniqueName") == TECHNIQUE
        and (paquet, "present") in _paquets_voulus(d["parameters"]["section"])
    ]


def _regles(host) -> list[dict]:
    return [r for r in _api(host, "/rules")["data"]["rules"] if not r.get("system")]


def _regles_actives_de(host, directives: list[dict]) -> list[dict]:
    ids = {d["id"] for d in directives}
    return [r for r in _regles(host) if r.get("enabled") and ids & set(r.get("directives", []))]


def _regles_du_node(host, uuid: str) -> set[str]:
    """Les règles que le serveur applique à ce node."""
    reponse = _api(host, f"/compliance/nodes/{uuid}?level=2")
    if reponse.get("result") != "success" or not reponse["data"]["nodes"]:
        return set()
    return {r["id"] for r in reponse["data"]["nodes"][0].get("rules", [])}


def _uuid(machine) -> str:
    return machine.run(f"cat {UUID}").stdout.strip()


def _installe(machine, paquet: str) -> bool:
    res = machine.run(f"dpkg-query -W -f '${{db:Status-Abbrev}}' {paquet}")
    return res.rc == 0 and res.stdout.startswith("ii")


def _regle_de_redis(host) -> dict:
    """La règle activée qui porte la directive redis-server, ou un échec qui dit ce qui manque."""
    directives = _directives_qui_veulent(host, PAQUET)
    assert directives, message(
        en=f"No directive based on the Packages technique wants {PAQUET} present yet.",
        fr=f"Aucune directive fondée sur la technique Packages ne veut encore {PAQUET} présent.",
    )
    actives = _regles_actives_de(host, directives)
    if not actives:
        desactivees = [
            r["displayName"]
            for r in _regles(host)
            if {d["id"] for d in directives} & set(r.get("directives", []))
        ]
        assert not desactivees, message(
            en=f"The rule {desactivees[0]!r} holds the {PAQUET} directive, but it is disabled: "
            "a disabled rule sends nothing to the agents.",
            fr=f"La règle {desactivees[0]!r} contient la directive {PAQUET}, mais elle est désactivée : "
            "une règle désactivée n'envoie rien aux agents.",
        )
        pytest.fail(
            message(
                en=f"The {PAQUET} directive is in no rule: on its own, a directive applies nowhere.",
                fr=f"La directive {PAQUET} n'est dans aucune règle : seule, une directive ne s'applique nulle part.",
            )
        )
    return actives[0]


@pytest.fixture(scope="module")
def runs_forces(host, agents) -> dict[str, str]:
    """Un run forcé sur chaque agent puis sur le serveur, qui est lui aussi un node."""
    sorties = {nom: machine.run("rudder agent run").stdout for nom, machine in agents.items()}
    sorties[SERVEUR] = host.run("rudder agent run").stdout
    return sorties


# ----------------------------------------------------------------------
# 1. La directive : la technique Packages, avec le paquet de l'énoncé.
# ----------------------------------------------------------------------
def test_une_directive_veut_redis_server(host):
    directives = _directives_qui_veulent(host, PAQUET)
    assert directives, message(
        en=f"No directive based on the Packages technique wants {PAQUET} present. "
        "Check the package name and the Present state in the Parameters tab.",
        fr=f"Aucune directive fondée sur la technique Packages ne veut {PAQUET} présent. "
        "Vérifiez le nom du paquet et l'état Present dans l'onglet Parameters.",
    )
    assert any(d.get("enabled", True) for d in directives), message(
        en=f"The {PAQUET} directive is disabled: enable it from its page.",
        fr=f"La directive {PAQUET} est désactivée : activez-la depuis sa page.",
    )


# ----------------------------------------------------------------------
# 2. La règle : activée, elle relie la directive aux deux agents.
# ----------------------------------------------------------------------
def test_une_regle_active_l_applique_aux_deux_agents(host, agents):
    regle = _regle_de_redis(host)
    for nom, machine in agents.items():
        assert regle["id"] in _regles_du_node(host, _uuid(machine)), message(
            en=f"The rule {regle['displayName']!r} does not apply to {nom}: "
            "check the groups it includes, and the ones it excludes.",
            fr=f"La règle {regle['displayName']!r} ne s'applique pas à {nom} : "
            "vérifiez les groupes qu'elle inclut, et ceux qu'elle exclut.",
        )


# ----------------------------------------------------------------------
# 3. L'effet : le paquet et son service sur les deux agents.
# ----------------------------------------------------------------------
def test_redis_server_tourne_sur_les_deux_agents(agents, runs_forces):
    for nom, machine in agents.items():
        assert _installe(machine, PAQUET), message(
            en=f"{PAQUET} is not installed on {nom}, even after a forced run. "
            "Read that run: is there a Packages line for it?",
            fr=f"{PAQUET} n'est pas installé sur {nom}, même après un run forcé. "
            "Lisez ce run : y a-t-il une ligne Packages pour lui ?",
        )
        actif = machine.run(f"systemctl is-active {SERVICE}").stdout.strip()
        assert actif == "active", message(
            en=f"The {SERVICE} service is not running on {nom} (state: {actif}).",
            fr=f"Le service {SERVICE} ne tourne pas sur {nom} (état : {actif}).",
        )


# ----------------------------------------------------------------------
# 4. La conformité de la règle, vue par le serveur.
# ----------------------------------------------------------------------
def test_la_regle_est_conforme_a_100(host, runs_forces):
    regle = _regle_de_redis(host)
    conformite = None
    # Le serveur traite les rapports par lots : on lui laisse une minute et demie.
    for _ in range(10):
        reponse = _api(host, f"/compliance/rules/{regle['id']}?level=1")
        if reponse.get("result") == "success" and reponse["data"]["rules"]:
            conformite = reponse["data"]["rules"][0].get("compliance")
            if conformite is not None and float(conformite) >= 100.0:
                return
        time.sleep(10)
    pytest.fail(
        message(
            en=f"The rule {regle['displayName']!r} is at {conformite}% compliance, not 100%. "
            "Its Compliance tab names the node and the component that are not compliant.",
            fr=f"La règle {regle['displayName']!r} est à {conformite} % de conformité, pas à 100 %. "
            "Son onglet Compliance nomme le node et le composant qui ne sont pas conformes.",
        )
    )


# ----------------------------------------------------------------------
# 5. La directive en attente : elle existe, dans aucune règle, sans effet.
# ----------------------------------------------------------------------
def test_la_directive_vsftpd_n_est_dans_aucune_regle(host, agents):
    directives = _directives_qui_veulent(host, PAQUET_EN_ATTENTE)
    assert directives, message(
        en=f"No directive based on the Packages technique wants {PAQUET_EN_ATTENTE} present yet.",
        fr=f"Aucune directive fondée sur la technique Packages ne veut encore {PAQUET_EN_ATTENTE} présent.",
    )
    ids = {d["id"] for d in directives}
    porteuses = [r["displayName"] for r in _regles(host) if ids & set(r.get("directives", []))]
    assert not porteuses, message(
        en=f"The {PAQUET_EN_ATTENTE} directive is in the rule {porteuses[0] if porteuses else ''!r}: "
        "it must stay in no rule, enabled or not.",
        fr=f"La directive {PAQUET_EN_ATTENTE} est dans la règle {porteuses[0] if porteuses else ''!r} : "
        "elle ne doit être dans aucune règle, activée ou non.",
    )
    for nom, machine in agents.items():
        assert not _installe(machine, PAQUET_EN_ATTENTE), message(
            en=f"{PAQUET_EN_ATTENTE} is installed on {nom}. Nothing should have put it there: "
            f"remove it with `sudo apt purge {PAQUET_EN_ATTENTE}`.",
            fr=f"{PAQUET_EN_ATTENTE} est installé sur {nom}. Rien n'aurait dû l'y mettre : "
            f"retirez-le avec `sudo apt purge {PAQUET_EN_ATTENTE}`.",
        )
