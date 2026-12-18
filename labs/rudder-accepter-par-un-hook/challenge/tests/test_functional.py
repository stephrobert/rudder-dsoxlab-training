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

Les deux derniers tests ajoutent une ligne à la liste de l'équipe, font
renvoyer son inventaire à la machine inconnue, puis remettent la liste en
l'état. Une ligne qui porte le bon nom et une autre empreinte doit laisser la
machine en attente. Une ligne qui porte sa vraie empreinte et son nom doit la
faire accepter. Elle est ensuite retirée du serveur et remise en attente.
"""

from __future__ import annotations

import json
import time
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import pytest

from conftest import lab_host, message

ATTENDUE = "web-02.lab"
INCONNUE = "web-01.lab"
LISTE = "/etc/rudder-hook/machines-attendues"
FAUSSE_EMPREINTE = ":".join(["00"] * 32)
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


def _empreinte(machine) -> str:
    res = machine.run("openssl x509 -in /opt/rudder/etc/ssl/agent.cert -noout -fingerprint -sha256")
    assert res.rc == 0 and "=" in res.stdout, message(
        en="The agent certificate cannot be read. Run `dsoxlab reset`.",
        fr="Le certificat de l'agent est illisible. Jouez `dsoxlab reset`.",
    )
    return res.stdout.strip().split("=", 1)[1]


def _inventaire_recu(serveur, machine, identifiant: str) -> bool:
    """Fait renvoyer son inventaire à une machine en attente, et attend qu'il arrive."""
    avant = (_en_attente(serveur).get(identifiant) or {}).get("lastInventoryDate")
    _inventaire(machine)
    fin = time.monotonic() + 120
    while time.monotonic() < fin:
        node = _en_attente(serveur).get(identifiant)
        if node is None or node.get("lastInventoryDate") != avant:
            return True
        time.sleep(5)
    return False


def _remettre_en_attente(serveur, machine, identifiant: str) -> None:
    """Retire un node accepté par un test, puis attend qu'il revienne en attente."""
    for _ in range(3):
        _api(serveur, f"/nodes/{identifiant}", methode="DELETE")
        # Le service du port 5309 redémarre après un node retiré.
        time.sleep(15)
        _inventaire(machine)
        fin = time.monotonic() + 180
        while time.monotonic() < fin:
            if identifiant in _en_attente(serveur):
                return
            time.sleep(5)
    pytest.fail(
        message(
            en=f"{INCONNUE} did not come back pending after the test. Run `dsoxlab reset`.",
            fr=f"{INCONNUE} n'est pas revenue en attente après le test. Jouez `dsoxlab reset`.",
        )
    )


@contextmanager
def _liste_avec(serveur, ligne: str) -> Iterator[None]:
    """Ajoute une ligne à la liste de l'équipe, et la remet en l'état à la fin."""
    res = serveur.run(f"cp -p {LISTE} {LISTE}.test && printf '%s\\n' '{ligne}' >> {LISTE}")
    if res.rc != 0:
        pytest.fail(
            message(
                en=f"{LISTE} cannot be read or written. Run `dsoxlab reset`.",
                fr=f"{LISTE} est illisible ou ne peut pas être écrite. Jouez `dsoxlab reset`.",
            )
        )
    try:
        yield
    finally:
        serveur.run(f"mv {LISTE}.test {LISTE}")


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
        en=f"{ATTENDUE} ({identifiant}) is not accepted. Is the hook executable and owned by root? "
        f"Does it compare the fingerprint, without the `sha256 Fingerprint=` prefix, and the name "
        f"with the lines of {LISTE}? Then send its inventory again: "
        f"`ssh {ATTENDUE} sudo rudder agent inventory`.",
        fr=f"{ATTENDUE} ({identifiant}) n'est pas acceptée. Le hook est-il exécutable et à root ? "
        f"Compare-t-il l'empreinte, sans le préfixe `sha256 Fingerprint=`, et le nom aux lignes "
        f"de {LISTE} ? Renvoyez ensuite son inventaire : "
        f"`ssh {ATTENDUE} sudo rudder agent inventory`.",
    )


# ----------------------------------------------------------------------
# 2. La machine inconnue est toujours en attente.
# ----------------------------------------------------------------------
def test_la_machine_inconnue_reste_en_attente(host, attendue, inconnue):
    _exiger_l_attendue(host, attendue)
    identifiant = _uuid(inconnue, INCONNUE)
    assert identifiant not in _acceptes(host), message(
        en=f"{INCONNUE} is accepted: it is not expected. Its fingerprint is in {LISTE}, but under "
        "another name: the hook must find the fingerprint and the name on the same line.",
        fr=f"{INCONNUE} est acceptée : elle n'est pas attendue. Son empreinte est dans {LISTE}, mais "
        "sous un autre nom : le hook doit trouver l'empreinte et le nom sur la même ligne.",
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
    assert _inventaire_recu(host, inconnue, identifiant), message(
        en=f"The server did not receive the new inventory of {INCONNUE} within two minutes.",
        fr=f"Le serveur n'a pas reçu le nouvel inventaire de {INCONNUE} en deux minutes.",
    )
    # Laisser au hook le temps d'agir sur cet inventaire.
    time.sleep(20)
    assert identifiant not in _acceptes(host), message(
        en=f"{INCONNUE} was accepted when it sent its inventory again. The hook must accept only "
        "a fingerprint and a name found on the same line of the list, and end in 32 on anything else.",
        fr=f"{INCONNUE} a été acceptée quand elle a renvoyé son inventaire. Le hook ne doit accepter "
        "qu'une empreinte et un nom trouvés sur la même ligne de la liste, et finir en 32 sur tout "
        "le reste.",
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


# ----------------------------------------------------------------------
# 6. Le bon nom avec une autre empreinte : la machine reste en attente.
# ----------------------------------------------------------------------
def test_un_nom_connu_ne_suffit_pas(host, attendue, inconnue):
    _exiger_l_attendue(host, attendue)
    assert _hooks(host), message(
        en=f"No hook in {DOSSIER}.",
        fr=f"Aucun hook dans {DOSSIER}.",
    )
    identifiant = _uuid(inconnue, INCONNUE)
    with _liste_avec(host, f"{FAUSSE_EMPREINTE} {INCONNUE}"):
        recu = _inventaire_recu(host, inconnue, identifiant)
        # Laisser au hook le temps d'agir sur cet inventaire.
        time.sleep(20)
        acceptee = identifiant in _acceptes(host)
    if acceptee:
        _remettre_en_attente(host, inconnue, identifiant)
    assert recu, message(
        en=f"The server did not receive the new inventory of {INCONNUE} within two minutes.",
        fr=f"Le serveur n'a pas reçu le nouvel inventaire de {INCONNUE} en deux minutes.",
    )
    assert not acceptee, message(
        en=f"{INCONNUE} was accepted from its name alone: the test added the line "
        f"`{FAUSSE_EMPREINTE} {INCONNUE}` to {LISTE}, with a fingerprint that is not its own. "
        "The hook must find the fingerprint and the name on the same line.",
        fr=f"{INCONNUE} a été acceptée sur son seul nom : le test a ajouté la ligne "
        f"`{FAUSSE_EMPREINTE} {INCONNUE}` à {LISTE}, avec une empreinte qui n'est pas la sienne. "
        "Le hook doit trouver l'empreinte et le nom sur la même ligne.",
    )


# ----------------------------------------------------------------------
# 7. La liste décide : une ligne juste fait accepter la machine.
# ----------------------------------------------------------------------
def test_le_hook_suit_la_liste_de_l_equipe(host, attendue, inconnue):
    _exiger_l_attendue(host, attendue)
    assert _hooks(host), message(
        en=f"No hook in {DOSSIER}.",
        fr=f"Aucun hook dans {DOSSIER}.",
    )
    identifiant = _uuid(inconnue, INCONNUE)
    with _liste_avec(host, f"{_empreinte(inconnue)} {INCONNUE}"):
        _inventaire(inconnue)
        acceptee = _attendre_acceptee(host, identifiant)
    if acceptee:
        _remettre_en_attente(host, inconnue, identifiant)
    assert acceptee, message(
        en=f"The test added the line of {INCONNUE}, with its real fingerprint, to {LISTE}, then "
        f"sent its inventory again: it is still not accepted three minutes later. The hook must "
        f"read this list at each inventory, not a copy or a fingerprint written in the script.",
        fr=f"Le test a ajouté la ligne de {INCONNUE}, avec sa vraie empreinte, à {LISTE}, puis lui "
        f"a fait renvoyer son inventaire : elle n'est toujours pas acceptée trois minutes plus "
        f"tard. Le hook doit lire cette liste à chaque inventaire, pas une copie ni une empreinte "
        f"écrite dans le script.",
    )
