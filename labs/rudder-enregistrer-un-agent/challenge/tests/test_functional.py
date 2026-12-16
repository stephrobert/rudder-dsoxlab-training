"""test_functional.py : rudder-enregistrer-un-agent

Ces tests lisent l'état réel : le paquet et la configuration de l'agent sur
web-01.lab, puis ce que le serveur sait de ses nodes par son API. Ils ne
regardent jamais les commandes tapées.

Aucun n'est vrai au départ : le setup retire les agents et tous les nodes
autres que celui du serveur. Les deux tests du parc intact (web-02.lab non
enregistré, agent du serveur toujours actif) exigent d'abord que web-01.lab
soit accepté : sans cette condition, ils seraient vrais avant le travail.
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit

import pytest
import yaml

from conftest import lab_host, message

VERSIONS = yaml.safe_load(
    (Path(__file__).resolve().parents[4] / "shared" / "versions.yml").read_text(encoding="utf-8")
)
PAQUET = VERSIONS["rudder_paquet"]
DEPOT = "repository.rudder.io"
AGENT = "web-01.lab"
DEMO = "web-02.lab"
SERVEUR = "rudder.lab"
API = "https://localhost/rudder/api/latest"
JETON = "/var/rudder/run/api-token-header"
DEBUT_LAB = "/var/lib/rudder-lab/debut-lab"
# Le serveur joue son propre agent toutes les 5 minutes : 15 minutes sans
# run veulent dire qu'il ne tourne plus.
FRAICHEUR_DU_SERVEUR = timedelta(minutes=15)


@pytest.fixture(scope="module")
def agent():
    return lab_host(AGENT)


def _api(host, chemin: str) -> dict:
    res = host.run(f"curl -k -s -H @{JETON} {API}{chemin}")
    assert res.rc == 0 and res.stdout.strip(), message(
        en=f"The Rudder API does not answer on {chemin}. Is rudder-jetty running on {SERVEUR}?",
        fr=f"L'API de Rudder ne répond pas sur {chemin}. rudder-jetty tourne-t-il sur {SERVEUR} ?",
    )
    return json.loads(res.stdout)


def _date(texte: str) -> datetime:
    return datetime.fromisoformat(texte.strip().replace("Z", "+00:00"))


def _uuid(agent) -> str:
    return agent.run("cat /opt/rudder/etc/uuid.hive").stdout.strip()


def _node(host, uuid: str) -> dict | None:
    """Ce que le serveur sait d'un node, quel que soit son état, ou None."""
    reponse = _api(host, f"/nodes/{uuid}?include=minimal,lastRunDate")
    if reponse.get("result") != "success" or not reponse["data"]["nodes"]:
        return None
    return reponse["data"]["nodes"][0]


def _web_01_accepte(host, agent) -> dict | None:
    uuid = _uuid(agent)
    if not uuid:
        return None
    node = _node(host, uuid)
    return node if node and node.get("status") == "accepted" else None


def _exiger_web_01_accepte(host, agent) -> dict:
    node = _web_01_accepte(host, agent)
    assert node, message(
        en=f"This check waits for {AGENT} to be accepted by the server: enroll it first.",
        fr=f"Ce contrôle attend que {AGENT} soit accepté par le serveur : enregistrez-le d'abord.",
    )
    return node


# ----------------------------------------------------------------------
# 1. L'agent de web-01.lab, depuis le dépôt officiel.
# ----------------------------------------------------------------------
def test_l_agent_vient_du_depot_officiel(agent):
    paquet = agent.package("rudder-agent")
    assert paquet.is_installed, message(
        en=f"The rudder-agent package is not installed on {AGENT}.",
        fr=f"Le paquet rudder-agent n'est pas installé sur {AGENT}.",
    )
    assert paquet.version == PAQUET, message(
        en=f"rudder-agent is in version {paquet.version} on {AGENT}, the lab targets {PAQUET}, the version of the server.",
        fr=f"rudder-agent est en version {paquet.version} sur {AGENT}, le lab vise {PAQUET}, la version du serveur.",
    )
    assert any(hote == DEPOT for hote in _hotes_de_la_version_installee(agent)), message(
        en=f"The rudder-agent installed on {AGENT} does not come from repository.rudder.io: "
        "`apt policy rudder-agent` shows where it comes from.",
        fr=f"Le rudder-agent installé sur {AGENT} ne vient pas de repository.rudder.io : "
        "`apt policy rudder-agent` montre d'où il vient.",
    )


def _hotes_de_la_version_installee(machine) -> list[str]:
    """Les serveurs APT listés sous la version marquée *** par `apt-cache policy`."""
    hotes: list[str] = []
    dans_le_bloc = False
    for ligne in machine.run("apt-cache policy rudder-agent").stdout.splitlines():
        if ligne.startswith(" *** "):
            dans_le_bloc = True
        elif dans_le_bloc and ligne.startswith("        "):
            # `500 http://serveur/chemin suite/composant …` ; le fichier local
            # /var/lib/dpkg/status n'a pas de nom de serveur.
            hotes += [h for mot in ligne.split() if (h := urlsplit(mot).hostname)]
        elif dans_le_bloc:
            break
    return hotes


# ----------------------------------------------------------------------
# 2. L'agent désigne le bon serveur.
# ----------------------------------------------------------------------
def test_l_agent_designe_le_serveur(host, agent):
    fichier = agent.file("/var/rudder/cfengine-community/policy_server.dat")
    assert fichier.exists and fichier.content_string.strip(), message(
        en=f"The agent of {AGENT} does not designate any policy server yet.",
        fr=f"L'agent de {AGENT} ne désigne encore aucun serveur de politiques.",
    )
    designe = fichier.content_string.strip()
    adresse = host.run("hostname -I").stdout.split()[0]
    assert designe in (SERVEUR, adresse), message(
        en=f"The agent of {AGENT} designates `{designe}` as its server. Its server is {SERVEUR} ({adresse}).",
        fr=f"L'agent de {AGENT} désigne `{designe}` comme serveur. Son serveur est {SERVEUR} ({adresse}).",
    )


# ----------------------------------------------------------------------
# 3. Le serveur a accepté web-01.lab et en a reçu un rapport.
# ----------------------------------------------------------------------
def test_le_node_est_accepte(host, agent):
    uuid = _uuid(agent)
    assert uuid, message(
        en=f"{AGENT} has no node identifier (/opt/rudder/etc/uuid.hive): is the agent installed?",
        fr=f"{AGENT} n'a pas d'identifiant de node (/opt/rudder/etc/uuid.hive) : l'agent est-il installé ?",
    )
    node = _node(host, uuid)
    assert node, message(
        en=f"The server does not know {AGENT}: it has not received its inventory yet.",
        fr=f"Le serveur ne connaît pas {AGENT} : il n'a pas encore reçu son inventaire.",
    )
    assert node.get("status") == "accepted", message(
        en=f"The server knows {AGENT}, with the status `{node.get('status')}`. "
        "Nobody has accepted it yet.",
        fr=f"Le serveur connaît {AGENT}, avec l'état `{node.get('status')}`. "
        "Personne ne l'a encore accepté.",
    )


def test_un_rapport_est_arrive_depuis_le_debut_du_lab(host, agent):
    _exiger_web_01_accepte(host, agent)
    debut = _date(host.file(DEBUT_LAB).content_string)
    uuid = _uuid(agent)
    # Le serveur traite les rapports par lots : on lui laisse une minute.
    dernier_run = None
    for _ in range(7):
        dernier_run = _node(host, uuid).get("lastRunDate")
        if dernier_run and _date(dernier_run) > debut:
            return
        time.sleep(10)
    pytest.fail(
        message(
            en=f"The server has received no report from {AGENT} since the start of the lab "
            f"(last run: {dernier_run or 'never'}). A run of the agent sends one.",
            fr=f"Le serveur n'a reçu aucun rapport de {AGENT} depuis le début du lab "
            f"(dernier run : {dernier_run or 'jamais'}). Un run de l'agent en envoie un.",
        )
    )


# ----------------------------------------------------------------------
# 4. Le reste du parc n'a pas bougé.
# ----------------------------------------------------------------------
def test_seul_web_01_a_ete_enregistre(host, agent):
    _exiger_web_01_accepte(host, agent)
    connus = _api(host, "/nodes?include=minimal")["data"]["nodes"]
    en_attente = _api(host, "/nodes/pending?include=minimal")["data"]["nodes"]
    demo = [n for n in connus + en_attente if n.get("hostname") == DEMO]
    assert not demo, message(
        en=f"The server still knows {DEMO} (status `{demo[0].get('status') if demo else ''}`). "
        "It is the machine of the course: finish the course cleanup, which deletes its node "
        "and removes its agent.",
        fr=f"Le serveur connaît encore {DEMO} (état `{demo[0].get('status') if demo else ''}`). "
        "C'est la machine du cours : terminez le nettoyage du cours, qui supprime son node "
        "et retire son agent.",
    )


def test_l_agent_du_serveur_rend_toujours_compte(host, agent):
    _exiger_web_01_accepte(host, agent)
    racine = _node(host, "root")
    assert racine and racine.get("status") == "accepted", message(
        en=f"The server's own node (`root`) is no longer accepted: {SERVEUR} no longer manages itself.",
        fr=f"Le node du serveur lui-même (`root`) n'est plus accepté : {SERVEUR} ne se gère plus.",
    )
    maintenant = _date(host.run("date -u +%Y-%m-%dT%H:%M:%SZ").stdout)
    dernier_run = racine.get("lastRunDate")
    assert dernier_run and maintenant - _date(dernier_run) < FRAICHEUR_DU_SERVEUR, message(
        en=f"The agent of {SERVEUR} has not reported for more than 15 minutes "
        f"(last run: {dernier_run or 'never'}). It runs every 5 minutes: is it still running?",
        fr=f"L'agent de {SERVEUR} n'a rien rendu depuis plus de 15 minutes "
        f"(dernier run : {dernier_run or 'jamais'}). Il tourne toutes les 5 minutes : tourne-t-il encore ?",
    )
