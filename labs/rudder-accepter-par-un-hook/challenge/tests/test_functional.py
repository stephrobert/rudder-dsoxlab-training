"""test_functional.py : rudder-accepter-par-un-hook

Ces tests lisent l'état réel par l'API du serveur, avec le jeton système. Une
machine se reconnaît à l'identifiant que porte son agent (uuid.hive), pas à
son nom : c'est cet identifiant qui est accepté ou en attente.

Aucun n'est vrai au départ : les deux agents attendent, aucun hook n'est posé,
aucun compte API du lab n'existe. Les tests de la machine inconnue exigent
d'abord que la machine attendue soit acceptée : sans cela, « toujours en
attente » serait vrai avant tout travail.

Le test du retour retire la machine attendue du serveur, puis lui fait
renvoyer son inventaire : seul un hook peut l'accepter de nouveau.
"""

from __future__ import annotations

import json
import time
from typing import Any

import pytest

from conftest import lab_host, message

ATTENDUE = "web-01.lab"
INCONNUE = "web-02.lab"
DOSSIER = "/opt/rudder/etc/hooks.d/node-inventory-received-pending"
LIVRES = {"auto-accept-nodes.example", "hook-template", "readme.adoc"}
COMPTE = "hook-acceptation"
API = "https://localhost/rudder/api/24"
JETON = "/var/rudder/run/api-token-header"


@pytest.fixture(scope="module")
def attendue() -> Any:
    return lab_host(ATTENDUE)


@pytest.fixture(scope="module")
def inconnue() -> Any:
    return lab_host(INCONNUE)


def _api(serveur, chemin: str, methode: str = "GET") -> dict:
    for _ in range(12):
        res = serveur.run(f"curl -k -s -X {methode} -H @{JETON} '{API}{chemin}'")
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


def _uuid(machine, nom: str) -> str:
    res = machine.run("cat /opt/rudder/etc/uuid.hive")
    assert res.rc == 0, message(
        en=f"{nom} has no Rudder agent identity any more. Run `dsoxlab reset`.",
        fr=f"{nom} n'a plus d'identité d'agent Rudder. Jouez `dsoxlab reset`.",
    )
    return res.stdout.strip()


def _acceptes(serveur) -> set[str]:
    return {n["id"] for n in _api(serveur, "/nodes")["nodes"]}


def _en_attente(serveur) -> dict[str, dict]:
    return {n["id"]: n for n in _api(serveur, "/nodes/pending?include=full")["nodes"]}


def _hooks(serveur) -> list[str]:
    res = serveur.run(f"find {DOSSIER} -maxdepth 1 -type f")
    return [f for f in res.stdout.split() if f.rsplit("/", 1)[-1] not in LIVRES]


def _inventaire(machine) -> None:
    for _ in range(6):
        if machine.run("rudder agent inventory").rc == 0:
            return
        time.sleep(10)


def _attendre_acceptee(serveur, identifiant: str, delai: int = 180) -> bool:
    fin = time.monotonic() + delai
    while time.monotonic() < fin:
        if identifiant in _acceptes(serveur):
            return True
        time.sleep(5)
    return False


def _exiger_l_attendue(host, attendue) -> str:
    identifiant = _uuid(attendue, ATTENDUE)
    if identifiant not in _acceptes(host):
        pytest.fail(
            message(
                en=f"{ATTENDUE} is not accepted yet: this check counts once it is.",
                fr=f"{ATTENDUE} n'est pas encore acceptée : ce contrôle compte une fois qu'elle l'est.",
            )
        )
    return identifiant


# ----------------------------------------------------------------------
# 1. La machine attendue est acceptée.
# ----------------------------------------------------------------------
def test_la_machine_attendue_est_acceptee(host, attendue):
    identifiant = _uuid(attendue, ATTENDUE)
    assert identifiant in _acceptes(host), message(
        en=f"{ATTENDUE} ({identifiant}) is not accepted. Is the hook executable and owned by root? Is "
        f"the fingerprint of its agent certificate in your list, without the `sha256 Fingerprint=` "
        f"prefix? Then send its inventory again: `ssh {ATTENDUE} sudo rudder agent inventory`.",
        fr=f"{ATTENDUE} ({identifiant}) n'est pas acceptée. Le hook est-il exécutable et à root ? "
        f"L'empreinte du certificat de son agent est-elle dans votre liste, sans le préfixe "
        f"`sha256 Fingerprint=` ? Renvoyez ensuite son inventaire : "
        f"`ssh {ATTENDUE} sudo rudder agent inventory`.",
    )


# ----------------------------------------------------------------------
# 2. La machine inconnue est toujours en attente.
# ----------------------------------------------------------------------
def test_la_machine_inconnue_reste_en_attente(host, attendue, inconnue):
    _exiger_l_attendue(host, attendue)
    identifiant = _uuid(inconnue, INCONNUE)
    assert identifiant not in _acceptes(host), message(
        en=f"{INCONNUE} is accepted: it is not expected. Its fingerprint must not be in the list.",
        fr=f"{INCONNUE} est acceptée : elle n'est pas attendue. Son empreinte ne doit pas être dans la liste.",
    )
    assert identifiant in _en_attente(host), message(
        en=f"{INCONNUE} is no longer pending: it was refused or removed. Leave it pending.",
        fr=f"{INCONNUE} n'est plus en attente : elle a été refusée ou retirée. Laissez-la en attente.",
    )


# ----------------------------------------------------------------------
# 3. L'inconnue renvoie son inventaire, et reste en attente.
# ----------------------------------------------------------------------
def test_l_inconnue_reste_en_attente_apres_un_nouvel_inventaire(host, attendue, inconnue):
    _exiger_l_attendue(host, attendue)
    assert _hooks(host), message(
        en=f"No hook in {DOSSIER}.",
        fr=f"Aucun hook dans {DOSSIER}.",
    )
    identifiant = _uuid(inconnue, INCONNUE)
    avant = (_en_attente(host).get(identifiant) or {}).get("lastInventoryDate")
    _inventaire(inconnue)
    recu = False
    fin = time.monotonic() + 120
    while time.monotonic() < fin:
        node = _en_attente(host).get(identifiant)
        if node is None or node.get("lastInventoryDate") != avant:
            recu = True
            break
        time.sleep(5)
    assert recu, message(
        en=f"The server did not receive the new inventory of {INCONNUE} within two minutes.",
        fr=f"Le serveur n'a pas reçu le nouvel inventaire de {INCONNUE} en deux minutes.",
    )
    # Laisser au hook le temps d'agir sur cet inventaire.
    time.sleep(20)
    assert identifiant not in _acceptes(host), message(
        en=f"{INCONNUE} was accepted when it sent its inventory again. The hook must accept only "
        "the fingerprints of the list, and end in 32 on anything else.",
        fr=f"{INCONNUE} a été acceptée quand elle a renvoyé son inventaire. Le hook ne doit accepter "
        "que les empreintes de la liste, et finir en 32 sur tout le reste.",
    )
    assert identifiant in _en_attente(host), message(
        en=f"{INCONNUE} is no longer pending after its new inventory.",
        fr=f"{INCONNUE} n'est plus en attente après son nouvel inventaire.",
    )


# ----------------------------------------------------------------------
# 4. La machine attendue, retirée du serveur, revient sans clic.
# ----------------------------------------------------------------------
def test_l_attendue_retiree_revient_sans_clic(host, attendue):
    identifiant = _exiger_l_attendue(host, attendue)
    _api(host, f"/nodes/{identifiant}", methode="DELETE")
    # Le service du port 5309 redémarre après un node retiré.
    time.sleep(15)
    _inventaire(attendue)
    assert _attendre_acceptee(host, identifiant), message(
        en=f"{ATTENDUE} was removed from the server, then sent its inventory: it is still not "
        "accepted three minutes later. Read the journal of your hook and "
        "/var/log/rudder/webapp/webapp.log.",
        fr=f"{ATTENDUE} a été retirée du serveur, puis a renvoyé son inventaire : elle n'est "
        "toujours pas acceptée trois minutes plus tard. Lisez le journal de votre hook et "
        "/var/log/rudder/webapp/webapp.log.",
    )


# ----------------------------------------------------------------------
# 5. Le hook a son propre compte, jamais le jeton système.
# ----------------------------------------------------------------------
def test_le_hook_a_son_propre_compte(host):
    hooks = _hooks(host)
    assert hooks, message(
        en=f"No hook in {DOSSIER}.",
        fr=f"Aucun hook dans {DOSSIER}.",
    )
    for chemin in hooks:
        fichier = host.file(chemin)
        assert fichier.user == "root" and fichier.mode & 0o111, message(
            en=f"{chemin} is not an executable file owned by root: Rudder ignores it without a trace.",
            fr=f"{chemin} n'est pas un fichier exécutable à root : Rudder l'ignore sans laisser de trace.",
        )
        assert "api-token-header" not in fichier.content_string, message(
            en=f"{chemin} uses the system token of the server. Give the hook its own account, {COMPTE}.",
            fr=f"{chemin} utilise le jeton système du serveur. Donnez au hook son propre compte, {COMPTE}.",
        )
    comptes = _api(host, "/apiaccounts")["accounts"]
    compte = next((c for c in comptes if c["name"] == COMPTE), None)
    assert compte is not None, message(
        en=f"No API account is named {COMPTE}.",
        fr=f"Aucun compte API ne s'appelle {COMPTE}.",
    )
    assert compte.get("status") == "enabled" and compte.get("authorizationType") == "rw", message(
        en=f"{COMPTE} must be enabled and able to write: accepting a node is a write.",
        fr=f"{COMPTE} doit être actif et pouvoir écrire : accepter un node est une écriture.",
    )
    assert compte.get("expirationPolicy") == "datetime" and compte.get("expirationDate"), message(
        en=f"{COMPTE} has no end date. Give it one.",
        fr=f"{COMPTE} n'a pas de date de fin. Donnez-lui-en une.",
    )
