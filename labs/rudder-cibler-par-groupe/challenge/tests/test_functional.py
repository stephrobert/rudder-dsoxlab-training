"""test_functional.py : rudder-cibler-par-groupe

Ces tests lisent l'état réel : les groupes, les propriétés et les règles que
l'API du serveur expose, et ce que `dpkg-query` et `systemctl` disent sur les
machines après un run forcé par le test lui-même.

Aucun n'est vrai au départ. Le setup crée la directive memcached et rien
d'autre : ni groupe, ni propriété, ni règle. Le dernier test, une absence,
serait vrai sur un lab neuf : il exige donc d'abord l'effet sur web-02.lab.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from conftest import lab_host, message

CIBLE = "web-02.lab"
AUTRE = "web-01.lab"
SERVEUR = "rudder.lab"
API = "https://localhost/rudder/api/latest"
JETON = "/var/rudder/run/api-token-header"
UUID = "/opt/rudder/etc/uuid.hive"
GROUPE = "Caches"
PROPRIETE = "usage"
VALEUR = "cache"
PAQUET = "memcached"


@pytest.fixture(scope="module")
def agents() -> dict[str, Any]:
    return {nom: lab_host(nom) for nom in (CIBLE, AUTRE)}


def _api(host, chemin: str) -> dict:
    res = host.run(f"curl -k -s -H @{JETON} '{API}{chemin}'")
    assert res.rc == 0 and res.stdout.strip(), message(
        en=f"The Rudder API does not answer on {chemin}. Is rudder-jetty running on {SERVEUR}?",
        fr=f"L'API de Rudder ne répond pas sur {chemin}. rudder-jetty tourne-t-il sur {SERVEUR} ?",
    )
    return json.loads(res.stdout)


def _uuid(machine) -> str:
    return machine.run(f"cat {UUID}").stdout.strip()


def _groupe(host) -> dict:
    """Le groupe de l'énoncé, ou un échec qui nomme les groupes présents."""
    groupes = [g for g in _api(host, "/groups")["data"]["groups"] if not g.get("system")]
    trouves = [g for g in groupes if g["displayName"].strip() == GROUPE]
    noms = sorted(g["displayName"] for g in groupes)
    assert trouves, message(
        en=f"No group is called {GROUPE!r}. Groups of your own: {noms}.",
        fr=f"Aucun groupe ne s'appelle {GROUPE!r}. Vos groupes : {noms}.",
    )
    return trouves[0]


def _valeur_sur(host, machine) -> Any:
    """La valeur de la propriété posée sur ce node lui-même, ou None."""
    nodes = _api(host, f"/nodes/{_uuid(machine)}?include=properties")["data"]["nodes"]
    for propriete in nodes[0].get("properties", []):
        if propriete["name"] == PROPRIETE:
            return propriete["value"]
    return None


def _installe(machine, paquet: str) -> bool:
    res = machine.run(f"dpkg-query -W -f '${{db:Status-Abbrev}}' {paquet}")
    return res.rc == 0 and res.stdout.startswith("ii")


def _regles_du_node(host, uuid: str) -> set[str]:
    """Les règles que le serveur applique à ce node."""
    reponse = _api(host, f"/compliance/nodes/{uuid}?level=2")
    if reponse.get("result") != "success" or not reponse["data"]["nodes"]:
        return set()
    return {r["id"] for r in reponse["data"]["nodes"][0].get("rules", [])}


@pytest.fixture(scope="module")
def runs_forces(host, agents) -> None:
    """Un run forcé sur chaque agent, puis sur le serveur, qui est aussi un node."""
    for machine in agents.values():
        machine.run("rudder agent run")
    host.run("rudder agent run")


def _verifier_l_effet(host, agents) -> None:
    """memcached est sur la cible, et c'est une règle visant le groupe qui l'y a mis."""
    groupe = _groupe(host)
    directives = {
        d["id"]
        for d in _api(host, "/directives")["data"]["directives"]
        if not d.get("system") and d["displayName"] == PAQUET
    }
    assert directives, message(
        en=f"The {PAQUET} directive provided by the lab is gone. Start again with `dsoxlab reset`.",
        fr=f"La directive {PAQUET} fournie par le lab a disparu. Repartez avec `dsoxlab reset`.",
    )
    porteuses = [
        r
        for r in _api(host, "/rules")["data"]["rules"]
        if not r.get("system") and directives & set(r.get("directives", []))
    ]
    assert porteuses, message(
        en=f"The {PAQUET} directive is in no rule: it applies nowhere.",
        fr=f"La directive {PAQUET} n'est dans aucune règle : elle ne s'applique nulle part.",
    )
    actives = [r for r in porteuses if r.get("enabled")]
    assert actives, message(
        en=f"The rule {porteuses[0]['displayName']!r} is disabled: it sends nothing to the agents.",
        fr=f"La règle {porteuses[0]['displayName']!r} est désactivée : elle n'envoie rien aux agents.",
    )
    visent = [r for r in actives if f"group:{groupe['id']}" in json.dumps(r.get("targets", []))]
    assert visent, message(
        en=f"The rule {actives[0]['displayName']!r} does not target the group {GROUPE!r}. Check its Groups tab.",
        fr=f"La règle {actives[0]['displayName']!r} ne vise pas le groupe {GROUPE!r}. Vérifiez son onglet Groups.",
    )
    cible = agents[CIBLE]
    recues = _regles_du_node(host, _uuid(cible))
    assert recues & {r["id"] for r in visent}, message(
        en=f"The rule {visent[0]['displayName']!r} does not reach {CIBLE}. Is this machine in the group {GROUPE!r}?",
        fr=f"La règle {visent[0]['displayName']!r} n'atteint pas {CIBLE}. Cette machine est-elle dans le groupe {GROUPE!r} ?",
    )
    assert _installe(cible, PAQUET), message(
        en=f"{PAQUET} is not installed on {CIBLE}, even after a forced run. Read that run: "
        "is there a packageManagement line?",
        fr=f"{PAQUET} n'est pas installé sur {CIBLE}, même après un run forcé. Lisez ce run : "
        "y a-t-il une ligne packageManagement ?",
    )
    actif = cible.run(f"systemctl is-active {PAQUET}").stdout.strip()
    assert actif == "active", message(
        en=f"The {PAQUET} service is not running on {CIBLE} (state: {actif}).",
        fr=f"Le service {PAQUET} ne tourne pas sur {CIBLE} (état : {actif}).",
    )


# ----------------------------------------------------------------------
# 1. Le groupe : dynamique, avec un critère sur la propriété.
# ----------------------------------------------------------------------
def test_un_groupe_dynamique_porte_sur_la_propriete(host):
    groupe = _groupe(host)
    assert groupe.get("dynamic"), message(
        en=f"The group {GROUPE!r} is static. A later machine would not enter it: make it dynamic.",
        fr=f"Le groupe {GROUPE!r} est statique. Une prochaine machine n'y entrerait pas : rendez-le dynamique.",
    )
    criteres = (groupe.get("query") or {}).get("where", [])
    proprietes = [c for c in criteres if c["objectType"] == "serializedNodeProperty"]
    assert proprietes, message(
        en=f"The criteria of {GROUPE!r} use no node property.",
        fr=f"Les critères de {GROUPE!r} ne portent sur aucune propriété de node.",
    )
    assert any(PROPRIETE in c["value"] for c in proprietes), message(
        en=f"The criterion of {GROUPE!r} does not look at the {PROPRIETE!r} property: {proprietes[0]['value']!r}.",
        fr=f"Le critère de {GROUPE!r} ne regarde pas la propriété {PROPRIETE!r} : {proprietes[0]['value']!r}.",
    )


# ----------------------------------------------------------------------
# 2. Les membres : la machine attendue, et elle seule.
# ----------------------------------------------------------------------
def test_le_groupe_contient_exactement_la_cible(host, agents):
    noms = {_uuid(m): nom for nom, m in agents.items()} | {"root": SERVEUR}
    membres = sorted(noms.get(i, i) for i in _groupe(host)["nodeIds"])
    assert membres, message(
        en=f"The group {GROUPE!r} is empty. Compare its criterion with the property, character by character.",
        fr=f"Le groupe {GROUPE!r} est vide. Comparez son critère et la propriété, caractère par caractère.",
    )
    assert membres == [CIBLE], message(
        en=f"The group {GROUPE!r} must contain {CIBLE} only. It contains: {membres}.",
        fr=f"Le groupe {GROUPE!r} doit contenir {CIBLE}, et rien d'autre. Il contient : {membres}.",
    )


# ----------------------------------------------------------------------
# 3. La propriété : sur la bonne machine, pas sur l'autre.
# ----------------------------------------------------------------------
def test_la_propriete_est_sur_la_bonne_machine(host, agents):
    valeur = _valeur_sur(host, agents[CIBLE])
    assert valeur == VALEUR, message(
        en=f"{CIBLE} must carry the property {PROPRIETE}={VALEUR}. Value found: {valeur!r}.",
        fr=f"{CIBLE} doit porter la propriété {PROPRIETE}={VALEUR}. Valeur trouvée : {valeur!r}.",
    )
    autre = _valeur_sur(host, agents[AUTRE])
    assert autre is None, message(
        en=f"{AUTRE} also carries the property {PROPRIETE} (value: {autre!r}). Remove it from its page.",
        fr=f"{AUTRE} porte aussi la propriété {PROPRIETE} (valeur : {autre!r}). Retirez-la depuis sa page.",
    )


# ----------------------------------------------------------------------
# 4. L'effet, sur la machine visée.
# ----------------------------------------------------------------------
def test_memcached_tourne_sur_la_cible(host, agents, runs_forces):
    _verifier_l_effet(host, agents)


# ----------------------------------------------------------------------
# 5. Aucun effet ailleurs. Vrai sur un lab neuf, donc lié au test 4.
# ----------------------------------------------------------------------
def test_memcached_est_absent_des_autres_machines(host, agents, runs_forces):
    _verifier_l_effet(host, agents)
    for nom, machine in ((AUTRE, agents[AUTRE]), (SERVEUR, host)):
        assert not _installe(machine, PAQUET), message(
            en=f"{PAQUET} is installed on {nom} too. Check which machines your rule targets, "
            f"then remove it there with `sudo apt purge {PAQUET}`.",
            fr=f"{PAQUET} est aussi installé sur {nom}. Vérifiez les machines que votre règle vise, "
            f"puis retirez-le de là avec `sudo apt purge {PAQUET}`.",
        )
