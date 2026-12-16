"""test_functional.py : rudder-challenge-configurer-le-parc

Ces tests lisent l'état réel : le groupe dans l'API du serveur, puis le paquet,
le compte, le fichier et la réponse d'Apache sur les machines. Les techniques
et les noms des directives sont libres.

Deux tests défont le travail. L'un modifie le fichier et supprime le compte :
un seul run doit tout remettre. L'autre change la propriété `site_aide` : le
fichier et Apache doivent suivre, ce qu'une adresse écrite en dur ne fait pas.
La valeur d'origine est toujours remise, même quand le test échoue.

Aucun n'est vrai au départ. L'absence sur les autres machines le serait sur un
lab neuf : ce test exige donc d'abord le portail sur web-01.lab.
"""

from __future__ import annotations

import json
import re
import time
from typing import Any

import pytest

from conftest import lab_host, message

PORTAIL = "web-01.lab"
AUTRE = "web-02.lab"
SERVEUR = "rudder.lab"
API = "https://localhost/rudder/api/latest"
JETON = "/var/rudder/run/api-token-header"
UUID = "/opt/rudder/etc/uuid.hive"
GROUPE = "Portail interne"
ROLE = "fonction"
ADRESSE = "site_aide"
SITE = "https://aide-lyon.example.com/"
AUTRE_SITE = "https://aide-nantes.example.com/"
RETOUCHE = "https://retouche.example.com/"
FICHIER = "/etc/apache2/conf-enabled/aide.conf"
COMPTE = "nadia"
GROUPE_UNIX = "portail"
PROPRIETES_RECUES = "/var/rudder/cfengine-community/inputs/properties.d/properties.json"


@pytest.fixture(scope="module")
def portail() -> Any:
    return lab_host(PORTAIL)


@pytest.fixture(scope="module")
def autre() -> Any:
    return lab_host(AUTRE)


@pytest.fixture(scope="module")
def runs_forces(portail, autre) -> None:
    """Deux runs : le second écrit ce qui attendait l'installation du paquet."""
    for machine in (portail, autre):
        machine.run("rudder agent update")
        machine.run("rudder agent run")
        machine.run("rudder agent run")


def _api(host, chemin: str, corps: dict | None = None) -> dict:
    commande = f"curl -k -s -H @{JETON} '{API}{chemin}'"
    if corps is None:
        res = host.run(commande)
    else:
        res = host.run(
            commande + " -X POST -H 'Content-Type: application/json' --data %s", json.dumps(corps)
        )
    assert res.rc == 0 and res.stdout.strip(), message(
        en=f"The Rudder API does not answer on {chemin}. Is rudder-jetty running on {SERVEUR}?",
        fr=f"L'API de Rudder ne répond pas sur {chemin}. rudder-jetty tourne-t-il sur {SERVEUR} ?",
    )
    return json.loads(res.stdout)["data"]


def _uuid(machine) -> str:
    return machine.run(f"cat {UUID}").stdout.strip()


def _installe(machine, paquet: str) -> bool:
    res = machine.run(f"dpkg-query -W -f '${{db:Status-Abbrev}}' {paquet}")
    return res.rc == 0 and res.stdout.startswith("ii")


def _contenu(machine) -> str | None:
    res = machine.run(f"cat {FICHIER}")
    return res.stdout if res.rc == 0 else None


def _renvoi(machine) -> str:
    """L'adresse de la ligne Location quand on demande /aide, vide sans renvoi."""
    reponse = machine.run("curl -sI --max-time 5 http://localhost/aide").stdout
    trouve = re.search(r"^Location:\s*(\S+)\s*$", reponse, re.I | re.M)
    return trouve.group(1) if trouve else ""


def _attendre_le_renvoi(machine, adresse: str) -> str:
    """Laisse quelques secondes à Apache pour relire sa configuration."""
    for _ in range(10):
        if _renvoi(machine) == adresse:
            break
        time.sleep(1)
    return _renvoi(machine)


def _groupe_principal(machine) -> str | None:
    """Le groupe principal du compte, ou None si le compte n'existe pas."""
    res = machine.run(f"id -gn {COMPTE}")
    return res.stdout.strip() if res.rc == 0 else None


def _verifier_apache(portail) -> None:
    assert _installe(portail, "apache2"), message(
        en=f"apache2 is not installed on {PORTAIL}, even after two forced runs.",
        fr=f"apache2 n'est pas installé sur {PORTAIL}, même après deux runs forcés.",
    )
    etat = portail.run("systemctl is-active apache2").stdout.strip()
    assert etat == "active", message(
        en=f"The apache2 service is not running on {PORTAIL} (state: {etat}).",
        fr=f"Le service apache2 ne tourne pas sur {PORTAIL} (état : {etat}).",
    )


def _verifier_le_compte(portail) -> None:
    principal = _groupe_principal(portail)
    assert principal is not None, message(
        en=f"The account {COMPTE} does not exist on {PORTAIL}, even after two forced runs.",
        fr=f"Le compte {COMPTE} n'existe pas sur {PORTAIL}, même après deux runs forcés.",
    )
    assert principal == GROUPE_UNIX, message(
        en=f"On {PORTAIL}, the primary group of {COMPTE} is {principal!r}. Expected: {GROUPE_UNIX!r}.",
        fr=f"Sur {PORTAIL}, le groupe principal de {COMPTE} est {principal!r}. Attendu : {GROUPE_UNIX!r}.",
    )


def _verifier_le_renvoi(portail) -> None:
    contenu = _contenu(portail)
    assert contenu is not None, message(
        en=f"{FICHIER} does not exist on {PORTAIL}, even after two forced runs.",
        fr=f"{FICHIER} n'existe pas sur {PORTAIL}, même après deux runs forcés.",
    )
    assert SITE in contenu, message(
        en=f"On {PORTAIL}, {FICHIER} does not contain the address {SITE}. Content found:\n{contenu}",
        fr=f"Sur {PORTAIL}, {FICHIER} ne contient pas l'adresse {SITE}. Contenu trouvé :\n{contenu}",
    )
    renvoi = _attendre_le_renvoi(portail, SITE)
    assert renvoi == SITE, message(
        en=f"On {PORTAIL}, Apache must redirect /aide to {SITE}. Address found: {renvoi!r}.",
        fr=f"Sur {PORTAIL}, Apache doit renvoyer /aide vers {SITE}. Adresse trouvée : {renvoi!r}.",
    )


# ----------------------------------------------------------------------
# 1. Le groupe : dynamique, sur la propriété, avec la bonne machine seulement.
# ----------------------------------------------------------------------
def test_le_groupe_dynamique_contient_le_seul_portail(host, portail, autre):
    groupes = [g for g in _api(host, "/groups")["groups"] if not g.get("system")]
    groupe = next((g for g in groupes if g["displayName"].strip() == GROUPE), None)
    noms_des_groupes = sorted(g["displayName"] for g in groupes)
    assert groupe, message(
        en=f"No group is called {GROUPE!r}. Groups of your own: {noms_des_groupes}.",
        fr=f"Aucun groupe ne s'appelle {GROUPE!r}. Vos groupes : {noms_des_groupes}.",
    )
    assert groupe.get("dynamic"), message(
        en=f"The group {GROUPE!r} is static. It must be dynamic.",
        fr=f"Le groupe {GROUPE!r} est statique. Il doit être dynamique.",
    )
    criteres = (groupe.get("query") or {}).get("where", [])
    assert any(
        c["objectType"] == "serializedNodeProperty" and ROLE in c["value"] for c in criteres
    ), message(
        en=f"No criterion of {GROUPE!r} uses the node property {ROLE!r}.",
        fr=f"Aucun critère de {GROUPE!r} ne porte sur la propriété de node {ROLE!r}.",
    )
    noms = {_uuid(portail): PORTAIL, _uuid(autre): AUTRE, "root": SERVEUR}
    membres = sorted(noms.get(i, i) for i in groupe["nodeIds"])
    assert membres == [PORTAIL], message(
        en=f"The group {GROUPE!r} must contain {PORTAIL} only. It contains: {membres}.",
        fr=f"Le groupe {GROUPE!r} doit contenir {PORTAIL} seulement. Il contient : {membres}.",
    )


# ----------------------------------------------------------------------
# 2. Apache, sur le portail.
# ----------------------------------------------------------------------
def test_apache_tourne_sur_le_portail(portail, runs_forces):
    _verifier_apache(portail)


# ----------------------------------------------------------------------
# 3. Le compte et son groupe principal.
# ----------------------------------------------------------------------
def test_le_compte_a_le_bon_groupe_principal(portail, runs_forces):
    _verifier_le_compte(portail)


# ----------------------------------------------------------------------
# 4. Le fichier, et ce qu'Apache en fait.
# ----------------------------------------------------------------------
def test_apache_renvoie_vers_l_adresse_de_la_propriete(portail, runs_forces):
    _verifier_le_renvoi(portail)


# ----------------------------------------------------------------------
# 5. Rien ailleurs. Vrai sur un lab neuf, donc lié aux tests 2 à 4.
# ----------------------------------------------------------------------
def test_les_autres_machines_n_ont_rien_recu(host, portail, autre, runs_forces):
    _verifier_apache(portail)
    _verifier_le_compte(portail)
    _verifier_le_renvoi(portail)
    host.run("rudder agent run")
    trouves = []
    if _installe(autre, "apache2"):
        trouves.append(f"{AUTRE} : apache2")
    for nom, machine in ((AUTRE, autre), (SERVEUR, host)):
        if _groupe_principal(machine) is not None:
            trouves.append(f"{nom} : {COMPTE}")
        if _contenu(machine) is not None:
            trouves.append(f"{nom} : {FICHIER}")
    assert not trouves, message(
        en=f"Other machines received a part of the portal: {trouves}. Which machines does your "
        "rule target? Fix that first, otherwise the agent puts everything back on the next run. Then clean "
        "these machines by hand: Rudder does not remove what it has already set up.",
        fr=f"D'autres machines ont reçu une partie du portail : {trouves}. Quelles machines votre "
        "règle vise-t-elle ? Corrigez d'abord ce point, sinon l'agent remet tout au run suivant. Nettoyez "
        "ensuite ces machines à la main : Rudder ne retire pas ce qu'il a déjà posé.",
    )


# ----------------------------------------------------------------------
# 6. La dérive : le fichier modifié et le compte supprimé, puis un seul run.
# ----------------------------------------------------------------------
def test_une_derive_est_reparee_au_run_suivant(portail, runs_forces):
    _verifier_le_compte(portail)
    _verifier_le_renvoi(portail)
    avant = _contenu(portail)
    portail.run(f"sed -i 's#{SITE}#{RETOUCHE}#' {FICHIER}")
    portail.run("systemctl restart apache2")
    portail.run(f"userdel {COMPTE}")
    assert _attendre_le_renvoi(portail, RETOUCHE) == RETOUCHE and _groupe_principal(portail) is None, message(
        en=f"The test could not edit {FICHIER} and delete {COMPTE} on {PORTAIL}. Run the check again.",
        fr=f"Le test n'a pas réussi à modifier {FICHIER} et à supprimer {COMPTE} sur {PORTAIL}. Relancez la correction.",
    )
    portail.run("rudder agent run")
    apres = _contenu(portail)
    assert apres == avant, message(
        en=f"The test edited {FICHIER} on {PORTAIL}, and the next run did not restore it. Content found:\n{apres}",
        fr=f"Le test a modifié {FICHIER} sur {PORTAIL}, et le run suivant ne l'a pas remis. Contenu trouvé :\n{apres}",
    )
    renvoi = _attendre_le_renvoi(portail, SITE)
    assert renvoi == SITE, message(
        en=f"The run restored {FICHIER}, but Apache still redirects to {renvoi!r}: it has not read the file again.",
        fr=f"Le run a remis {FICHIER}, mais Apache renvoie encore vers {renvoi!r} : il n'a pas relu le fichier.",
    )
    principal = _groupe_principal(portail)
    assert principal == GROUPE_UNIX, message(
        en=f"The test deleted {COMPTE} on {PORTAIL}. After the next run, its primary group is {principal!r}.",
        fr=f"Le test a supprimé {COMPTE} sur {PORTAIL}. Après le run suivant, son groupe principal est {principal!r}.",
    )


# ----------------------------------------------------------------------
# 7. La propriété change : le fichier et Apache suivent.
# ----------------------------------------------------------------------
def _propriete_du_node(host, uuid: str) -> Any:
    """La valeur posée sur le node lui-même, ou None (absente, ou portée par un groupe)."""
    node = _api(host, f"/nodes/{uuid}?include=properties")["nodes"][0]
    return next((p["value"] for p in node.get("properties", []) if p["name"] == ADRESSE), None)


def _poser_l_adresse(host, portail, uuid: str, valeur: str, attendue: str) -> bool:
    """Change la propriété, attend que l'agent la reçoive, puis fait deux runs."""
    _api(host, f"/nodes/{uuid}", {"properties": [{"name": ADRESSE, "value": valeur}]})
    for _ in range(30):
        portail.run("rudder agent update")
        if attendue in portail.run(f"cat {PROPRIETES_RECUES}").stdout.replace("\\/", "/"):
            portail.run("rudder agent run")
            portail.run("rudder agent run")
            return True
        time.sleep(4)
    return False


def test_une_nouvelle_adresse_arrive_jusqu_a_apache(host, portail, runs_forces):
    _verifier_le_renvoi(portail)
    uuid = _uuid(portail)
    origine = _propriete_du_node(host, uuid)
    try:
        recue = _poser_l_adresse(host, portail, uuid, AUTRE_SITE, AUTRE_SITE)
        contenu = _contenu(portail) or ""
        renvoi = _attendre_le_renvoi(portail, AUTRE_SITE)
    finally:
        # Une valeur vide retire la propriété du node : celle du groupe revient.
        _poser_l_adresse(host, portail, uuid, origine or "", SITE)
    assert recue, message(
        en=f"The test changed {ADRESSE}, but {PORTAIL} did not receive the new value within two minutes. "
        "Is a policy generation in error in the Status menu?",
        fr=f"Le test a changé {ADRESSE}, mais {PORTAIL} n'a pas reçu la nouvelle valeur en deux minutes. "
        "Une génération est-elle en erreur dans le menu Status ?",
    )
    assert AUTRE_SITE in contenu, message(
        en=f"The test changed the property {ADRESSE} to {AUTRE_SITE}, and {FICHIER} did not follow. "
        f"Where does the address in your file come from? Content found:\n{contenu}",
        fr=f"Le test a changé la propriété {ADRESSE} en {AUTRE_SITE}, et {FICHIER} n'a pas suivi. "
        f"D'où vient l'adresse écrite dans votre fichier ? Contenu trouvé :\n{contenu}",
    )
    assert renvoi == AUTRE_SITE, message(
        en=f"The file has the new address, but Apache still redirects to {renvoi!r}: it has not read the file again.",
        fr=f"Le fichier a la nouvelle adresse, mais Apache renvoie encore vers {renvoi!r} : il n'a pas relu le fichier.",
    )
