"""test_functional.py : rudder-regler-un-conflit-de-proprietes

Ces tests lisent l'état réel : les propriétés, les groupes et les règles que
l'API du serveur expose, et ce que `dpkg-query` et `systemctl` disent sur
web-01.lab après un run forcé par le test lui-même.

Aucun n'est vrai au départ. Pendant un conflit, l'API rend quand même UNE des
deux valeurs héritées, à côté d'un `errorMessage` : le test 4 exige donc
l'absence d'erreur avant de regarder la valeur.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from conftest import lab_host, message

CIBLE = "web-01.lab"
AUTRE = "web-02.lab"
SERVEUR = "rudder.lab"
API = "https://localhost/rudder/api/latest"
JETON = "/var/rudder/run/api-token-header"
UUID = "/opt/rudder/etc/uuid.hive"

BAIE = ("rack", "B12")
GROUPE_BAIE = "Baie B12"
NORD = "Datacenter Nord"
PAIEMENT = "Equipe paiement"
SOUS_GROUPE = "Paiement Nord"
PROPRIETE = "log_server"
VALEURS = {NORD: "logs-nord.lab", PAIEMENT: "logs-paiement.lab"}
REGLE = "Journaux du datacenter"
PAQUET = "rsyslog"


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


def _groupe(host, nom: str) -> dict:
    """Le groupe de ce nom, ou un échec qui nomme les groupes présents."""
    groupes = [g for g in _api(host, "/groups")["data"]["groups"] if not g.get("system")]
    trouves = [g for g in groupes if g["displayName"].strip() == nom]
    noms = sorted(g["displayName"] for g in groupes)
    assert trouves, message(
        en=f"No group is called {nom!r}. Groups found: {noms}.",
        fr=f"Aucun groupe ne s'appelle {nom!r}. Groupes trouvés : {noms}.",
    )
    return trouves[0]


def _dynamique(groupe: dict) -> None:
    nom = groupe["displayName"]
    assert groupe.get("dynamic"), message(
        en=f"The group {nom!r} is static: its list of machines would stay frozen. Make it dynamic.",
        fr=f"Le groupe {nom!r} est statique : sa liste de machines resterait figée. Rendez-le dynamique.",
    )


def _propriete_du_node(host, machine, nom: str) -> dict | None:
    """La propriété portée par le node lui-même (pas héritée), ou None."""
    nodes = _api(host, f"/nodes/{_uuid(machine)}?include=properties")["data"]["nodes"]
    return next((p for p in nodes[0].get("properties", []) if p["name"] == nom), None)


def _propriete_resolue(host, machine, nom: str) -> dict | None:
    """La propriété telle que Rudder la calcule pour ce node, héritage compris."""
    data = _api(host, f"/nodes/{_uuid(machine)}/inheritedProperties")["data"]
    return next((p for p in data[0]["properties"] if p["name"] == nom), None)


# ----------------------------------------------------------------------
# 1. La propriété de la baie vient de l'inventaire.
# ----------------------------------------------------------------------
def test_la_baie_vient_de_l_inventaire(host, agents):
    nom, valeur = BAIE
    propriete = _propriete_du_node(host, agents[CIBLE], nom)
    assert propriete is not None, message(
        en=f"{CIBLE} has no {nom!r} property. Did the inventory leave without an error after you wrote the script?",
        fr=f"{CIBLE} n'a pas de propriété {nom!r}. L'inventaire est-il parti sans erreur après l'écriture du script ?",
    )
    assert propriete.get("provider") == "inventory", message(
        en=f"The {nom!r} property was set by hand. Remove it: the machine itself must declare it in its inventory.",
        fr=f"La propriété {nom!r} a été posée à la main. Retirez-la : c'est la machine qui doit la déclarer dans son inventaire.",
    )
    assert propriete["value"] == valeur, message(
        en=f"The {nom!r} property must be {valeur!r}. Value found: {propriete['value']!r}.",
        fr=f"La propriété {nom!r} doit valoir {valeur!r}. Valeur trouvée : {propriete['value']!r}.",
    )


# ----------------------------------------------------------------------
# 2. Le groupe de la baie : dynamique, sur la propriété, une seule machine.
# ----------------------------------------------------------------------
def test_le_groupe_de_la_baie_contient_la_bonne_machine(host, agents):
    groupe = _groupe(host, GROUPE_BAIE)
    _dynamique(groupe)
    criteres = (groupe.get("query") or {}).get("where", [])
    assert any(
        c["objectType"] == "serializedNodeProperty" and BAIE[0] in c["value"] for c in criteres
    ), message(
        en=f"No criterion of {GROUPE_BAIE!r} uses the {BAIE[0]!r} property.",
        fr=f"Aucun critère de {GROUPE_BAIE!r} ne porte sur la propriété {BAIE[0]!r}.",
    )
    noms = {_uuid(m): nom for nom, m in agents.items()} | {"root": SERVEUR}
    membres = sorted(noms.get(i, i) for i in groupe["nodeIds"])
    assert membres == [CIBLE], message(
        en=f"The group {GROUPE_BAIE!r} must contain {CIBLE} only. It contains: {membres}.",
        fr=f"Le groupe {GROUPE_BAIE!r} doit contenir {CIBLE}, et rien d'autre. Il contient : {membres}.",
    )


# ----------------------------------------------------------------------
# 3. Le sous-groupe référence les deux groupes du départ.
# ----------------------------------------------------------------------
def test_le_sous_groupe_reference_les_deux_groupes(host):
    sous_groupe = _groupe(host, SOUS_GROUPE)
    _dynamique(sous_groupe)
    references = {
        c["value"]
        for c in (sous_groupe.get("query") or {}).get("where", [])
        if c["objectType"] == "group" and c["comparator"] == "eq"
    }
    absents = [nom for nom in (NORD, PAIEMENT) if _groupe(host, nom)["id"] not in references]
    assert not absents, message(
        en=f"The criteria of {SOUS_GROUPE!r} do not mention these groups: {absents}.",
        fr=f"Les critères de {SOUS_GROUPE!r} ne citent pas ces groupes : {absents}.",
    )


# ----------------------------------------------------------------------
# 4. La valeur héritée, obtenue sans contourner les groupes du départ.
# ----------------------------------------------------------------------
def test_la_valeur_heritee_est_celle_du_paiement(host, agents):
    cible = _uuid(agents[CIBLE])
    for nom, valeur in VALEURS.items():
        groupe = _groupe(host, nom)
        trouvee = {p["name"]: p["value"] for p in groupe.get("properties", [])}.get(PROPRIETE)
        assert trouvee == valeur, message(
            en=f"The group {nom!r} must keep {PROPRIETE}={valeur}. Value found: {trouvee!r}.",
            fr=f"Le groupe {nom!r} doit garder {PROPRIETE}={valeur}. Valeur trouvée : {trouvee!r}.",
        )
        assert cible in groupe["nodeIds"], message(
            en=f"{CIBLE} has left the group {nom!r}. Put its criteria back.",
            fr=f"{CIBLE} ne fait plus partie du groupe {nom!r}. Remettez ses critères d'origine.",
        )
    posee = _propriete_du_node(host, agents[CIBLE], PROPRIETE)
    assert posee is None, message(
        en=f"{PROPRIETE} is set on {CIBLE} itself. Remove it: the value must come from the groups.",
        fr=f"{PROPRIETE} est posée sur {CIBLE}. Retirez-la : la valeur doit venir des groupes.",
    )
    ailleurs = [
        g["displayName"]
        for g in _api(host, "/groups")["data"]["groups"]
        if g["displayName"] not in VALEURS and any(p["name"] == PROPRIETE for p in g.get("properties", []))
    ]
    assert not ailleurs, message(
        en=f"{PROPRIETE} is also set on these groups: {ailleurs}. Only the two original groups must carry it.",
        fr=f"{PROPRIETE} est aussi posée sur ces groupes : {ailleurs}. Seuls les deux groupes du départ doivent la porter.",
    )
    heritee = _propriete_resolue(host, agents[CIBLE], PROPRIETE)
    assert heritee is not None, message(
        en=f"{CIBLE} inherits no {PROPRIETE} value.",
        fr=f"{CIBLE} n'hérite d'aucune valeur {PROPRIETE}.",
    )
    assert not heritee.get("hierarchyStatus", {}).get("errorMessage"), message(
        en=f"Rudder cannot compute the {PROPRIETE} value of {CIBLE}. Open the Properties tab of this machine.",
        fr=f"Rudder n'arrive pas à calculer la valeur {PROPRIETE} de {CIBLE}. Ouvrez l'onglet Properties de cette machine.",
    )
    assert heritee["value"] == VALEURS[PAIEMENT], message(
        en=f"{CIBLE} inherits {PROPRIETE}={heritee['value']}. The statement asks for {VALEURS[PAIEMENT]}.",
        fr=f"{CIBLE} hérite de {PROPRIETE}={heritee['value']}. L'énoncé demande {VALEURS[PAIEMENT]}.",
    )


# ----------------------------------------------------------------------
# 5. La règle bloquée arrive enfin sur la machine.
# ----------------------------------------------------------------------
def test_la_regle_est_appliquee_sur_la_cible(host, agents):
    cible = agents[CIBLE]
    regles = [r for r in _api(host, "/rules")["data"]["rules"] if r["displayName"] == REGLE]
    assert regles, message(
        en=f"The rule {REGLE!r} provided by the lab is gone. Start again with `dsoxlab reset`.",
        fr=f"La règle {REGLE!r} fournie par le lab a disparu. Repartez avec `dsoxlab reset`.",
    )
    regle = regles[0]
    cible.run("rudder agent run")
    conformite = _api(host, f"/compliance/nodes/{_uuid(cible)}?level=2")
    nodes = conformite.get("data", {}).get("nodes", [])
    recues = {r["id"] for r in nodes[0].get("rules", [])} if nodes else set()
    assert regle["id"] in recues, message(
        en=f"The rule {REGLE!r} still does not reach {CIBLE}. Does the server report an error about this machine?",
        fr=f"La règle {REGLE!r} n'arrive toujours pas sur {CIBLE}. Le serveur signale-t-il une erreur sur cette machine ?",
    )
    res = cible.run(f"dpkg-query -W -f '${{db:Status-Abbrev}}' {PAQUET}")
    assert res.rc == 0 and res.stdout.startswith("ii"), message(
        en=f"{PAQUET} is not installed on {CIBLE}, even after a forced run. Wait for the policy update, then run the agent again.",
        fr=f"{PAQUET} n'est pas installé sur {CIBLE}, même après un run forcé. Attendez la mise à jour des politiques, puis relancez l'agent.",
    )
    actif = cible.run(f"systemctl is-active {PAQUET}").stdout.strip()
    assert actif == "active", message(
        en=f"The {PAQUET} service is not running on {CIBLE} (state: {actif}).",
        fr=f"Le service {PAQUET} ne tourne pas sur {CIBLE} (état : {actif}).",
    )
