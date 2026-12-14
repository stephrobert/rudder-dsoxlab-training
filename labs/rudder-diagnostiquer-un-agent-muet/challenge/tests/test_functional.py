"""test_functional.py : rudder-diagnostiquer-un-agent-muet

Ces tests lisent l'état réel : ce que le serveur sait de chaque node par son
API, et ce que rend un run de l'agent forcé par le test lui-même. Ils ne
regardent jamais les commandes tapées.

Aucun n'est vrai au départ : le setup régénère la clé de web-01.lab, que le
serveur ne reconnaît donc plus. Les deux tests du parc intact exigent
d'abord que le serveur reconnaisse de nouveau cette clé : sans cette
condition, ils seraient vrais avant le travail.
"""

from __future__ import annotations

import json
import re
import time
from datetime import datetime, timedelta

import pytest

from conftest import lab_host, message

AGENT = "web-01.lab"
DEMO = "web-02.lab"
SERVEUR = "rudder.lab"
API = "https://localhost/rudder/api/latest"
JETON = "/var/rudder/run/api-token-header"
CERTIFICAT = "/opt/rudder/etc/ssl/agent.cert"
UUID = "/opt/rudder/etc/uuid.hive"
LIGNE_EN_ERREUR = re.compile(r"^E\|\s+error\s", re.MULTILINE)
# Le serveur joue son propre agent toutes les 5 minutes : 15 minutes sans
# run veulent dire qu'il ne tourne plus.
FRAICHEUR_DU_SERVEUR = timedelta(minutes=15)


@pytest.fixture(scope="module")
def agent():
    return lab_host(AGENT)


@pytest.fixture(scope="module")
def demo():
    return lab_host(DEMO)


def _api(host, chemin: str) -> dict:
    res = host.run(f"curl -k -s -H @{JETON} '{API}{chemin}'")
    assert res.rc == 0 and res.stdout.strip(), message(
        en=f"The Rudder API does not answer on {chemin}. Is rudder-jetty running on {SERVEUR}?",
        fr=f"L'API de Rudder ne répond pas sur {chemin}. rudder-jetty tourne-t-il sur {SERVEUR} ?",
    )
    return json.loads(res.stdout)


def _date(texte: str) -> datetime:
    return datetime.fromisoformat(texte.strip().replace("Z", "+00:00"))


def _maintenant(host) -> datetime:
    return _date(host.run("date -u +%Y-%m-%dT%H:%M:%SZ").stdout)


def _sans_blancs(texte: str) -> str:
    return "".join(texte.split())


def _node(host, uuid: str, details: str = "minimal,lastRunDate") -> dict | None:
    reponse = _api(host, f"/nodes/{uuid}?include={details}")
    if reponse.get("result") != "success" or not reponse["data"]["nodes"]:
        return None
    return reponse["data"]["nodes"][0]


def _cle_reconnue(host, machine) -> tuple[bool, str]:
    """La clé actuelle de la machine est-elle celle que le serveur attend ?"""
    uuid = machine.run(f"cat {UUID}").stdout.strip()
    certificat = machine.run(f"cat {CERTIFICAT}").stdout
    if not uuid or not certificat.strip():
        return False, "absent"
    node = _node(host, uuid, "full")
    if not node:
        return False, "inconnu"
    if node.get("status") != "accepted":
        return False, str(node.get("status"))
    connues = (node.get("managementTechnologyDetails") or {}).get("cfengineKeys") or []
    return _sans_blancs(certificat) in {_sans_blancs(c) for c in connues}, "accepted"


def _run_force(machine) -> str:
    return machine.run("rudder agent run").stdout


def _exiger_cle_de_web_01(host, agent) -> None:
    reconnue, _ = _cle_reconnue(host, agent)
    assert reconnue, message(
        en=f"This check waits for the server to recognize {AGENT} again: repair it first.",
        fr=f"Ce contrôle attend que le serveur reconnaisse de nouveau {AGENT} : réparez-le d'abord.",
    )


@pytest.fixture(scope="module")
def run_de_web_01(host, agent):
    """Un run de web-01.lab forcé par les tests, et l'heure du serveur juste avant."""
    debut = _maintenant(host)
    return debut, _run_force(agent)


# ----------------------------------------------------------------------
# 1. La cause : le serveur reconnaît de nouveau la clé de web-01.lab.
# ----------------------------------------------------------------------
def test_le_serveur_reconnait_la_cle_de_web_01(host, agent):
    reconnue, etat = _cle_reconnue(host, agent)
    assert etat != "absent", message(
        en=f"{AGENT} has no agent identity (uuid.hive or agent.cert is missing): is the agent installed?",
        fr=f"{AGENT} n'a pas d'identité d'agent (uuid.hive ou agent.cert manque) : l'agent est-il installé ?",
    )
    assert etat == "accepted", message(
        en=f"The server does not list {AGENT} among its accepted nodes (state: {etat}).",
        fr=f"Le serveur ne compte pas {AGENT} parmi ses nodes acceptés (état : {etat}).",
    )
    assert reconnue, message(
        en=f"The server expects another key from {AGENT} than the one the agent holds. "
        "Compare the fingerprint shown on the node page with the one the agent gives.",
        fr=f"Le serveur attend de {AGENT} une autre clé que celle que l'agent détient. "
        "Comparez l'empreinte affichée sur la page du node avec celle que donne l'agent.",
    )


# ----------------------------------------------------------------------
# 2. L'agent est de nouveau conforme, et le serveur reçoit son rapport.
# ----------------------------------------------------------------------
def test_un_run_force_de_web_01_passe_sans_erreur(run_de_web_01):
    _, sortie = run_de_web_01
    erreurs = [ligne.strip() for ligne in sortie.splitlines() if LIGNE_EN_ERREUR.match(ligne)]
    assert not erreurs, message(
        en=f"A run of {AGENT} still ends with errors: {erreurs[0] if erreurs else ''}. "
        "Right after a repair, the agent keeps its former update failures for a few minutes.",
        fr=f"Un run de {AGENT} finit encore en erreur : {erreurs[0] if erreurs else ''}. "
        "Juste après une réparation, l'agent garde quelques minutes la trace de ses échecs de mise à jour.",
    )
    assert "Reports sent" in sortie, message(
        en=f"A run of {AGENT} did not send its report (no `Reports sent` line).",
        fr=f"Un run de {AGENT} n'a pas envoyé son rapport (pas de ligne `Reports sent`).",
    )


def test_le_serveur_a_recu_le_rapport_de_ce_run(host, agent, run_de_web_01):
    debut, _ = run_de_web_01
    uuid = agent.run(f"cat {UUID}").stdout.strip()
    dernier_run = None
    # Le serveur traite les rapports par lots : on lui laisse une minute.
    for _ in range(7):
        node = _node(host, uuid) if uuid else None
        dernier_run = node.get("lastRunDate") if node else None
        if dernier_run and _date(dernier_run) >= debut:
            return
        time.sleep(10)
    pytest.fail(
        message(
            en=f"The server did not take the report of the run forced on {AGENT} "
            f"(last run it knows: {dernier_run or 'never'}).",
            fr=f"Le serveur n'a pas pris le rapport du run forcé sur {AGENT} "
            f"(dernier run qu'il connaît : {dernier_run or 'jamais'}).",
        )
    )


# ----------------------------------------------------------------------
# 3. Le reste du parc fonctionne toujours.
# ----------------------------------------------------------------------
def test_web_02_fonctionne_toujours(host, agent, demo):
    _exiger_cle_de_web_01(host, agent)
    reconnue, etat = _cle_reconnue(host, demo)
    assert reconnue, message(
        en=f"The server no longer recognizes {DEMO} (state: {etat}). It is the course machine: "
        "finish the course cleanup.",
        fr=f"Le serveur ne reconnaît plus {DEMO} (état : {etat}). C'est la machine du cours : "
        "terminez le nettoyage du cours.",
    )
    sortie = _run_force(demo)
    erreurs = [ligne.strip() for ligne in sortie.splitlines() if LIGNE_EN_ERREUR.match(ligne)]
    assert not erreurs and "Reports sent" in sortie, message(
        en=f"A run of {DEMO} no longer works ({erreurs[0] if erreurs else 'no report sent'}). "
        "It is the course machine: finish the course cleanup.",
        fr=f"Un run de {DEMO} ne marche plus ({erreurs[0] if erreurs else 'aucun rapport envoyé'}). "
        "C'est la machine du cours : terminez le nettoyage du cours.",
    )


def test_l_agent_du_serveur_rend_toujours_compte(host, agent):
    _exiger_cle_de_web_01(host, agent)
    racine = _node(host, "root")
    assert racine and racine.get("status") == "accepted", message(
        en=f"The server's own node (`root`) is no longer accepted: {SERVEUR} no longer manages itself.",
        fr=f"Le node du serveur lui-même (`root`) n'est plus accepté : {SERVEUR} ne se gère plus.",
    )
    dernier_run = racine.get("lastRunDate")
    assert dernier_run and _maintenant(host) - _date(dernier_run) < FRAICHEUR_DU_SERVEUR, message(
        en=f"The agent of {SERVEUR} has not reported for more than 15 minutes "
        f"(last run: {dernier_run or 'never'}). It runs every 5 minutes: is it still running?",
        fr=f"L'agent de {SERVEUR} n'a rien rendu depuis plus de 15 minutes "
        f"(dernier run : {dernier_run or 'jamais'}). Il tourne toutes les 5 minutes : tourne-t-il encore ?",
    )
