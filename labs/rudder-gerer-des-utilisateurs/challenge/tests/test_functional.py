"""test_functional.py : rudder-gerer-des-utilisateurs

Ces tests lisent l'état réel : ce que `id`, `getent` et `ssh` disent sur les
machines, et ce que l'API du serveur dit de la règle. Ils ne lisent ni les
noms des directives, ni leur contenu, sauf pour trouver la règle qui porte le
compte.

Deux d'entre eux défont le travail : le compte est supprimé, puis le compte et
son groupe Unix, et c'est un run de l'agent qui doit les remettre. Un compte
créé à la main ne revient pas.

Aucun n'est vrai au départ. Le setup fournit les groupes de machines et les
clés, jamais un compte. L'absence sur web-01.lab serait vraie sur un lab neuf :
ce test exige donc d'abord le compte sur web-02.lab.
"""

from __future__ import annotations

import json
import time
from typing import Any

import pytest

from conftest import lab_host, message

CIBLE = "web-02.lab"
AUTRE = "web-01.lab"
API = "https://localhost/rudder/api/latest"
JETON = "/var/rudder/run/api-token-header"
GROUPE_RUDDER = "Serveurs de sauvegarde"
COMPTE = "lea"
GROUPE = "support"
SECONDAIRE = "adm"
SESSION = "ansible"


@pytest.fixture(scope="module")
def cible() -> Any:
    return lab_host(CIBLE)


@pytest.fixture(scope="module")
def autre() -> Any:
    return lab_host(AUTRE)


def _api(host, chemin: str) -> dict:
    res = host.run(f"curl -k -s -H @{JETON} '{API}{chemin}'")
    assert res.rc == 0 and res.stdout.strip(), message(
        en=f"The Rudder API does not answer on {chemin}. Is rudder-jetty running on rudder.lab?",
        fr=f"L'API de Rudder ne répond pas sur {chemin}. rudder-jetty tourne-t-il sur rudder.lab ?",
    )
    return json.loads(res.stdout)["data"]


def _existe(machine) -> bool:
    return machine.run(f"getent passwd {COMPTE}").rc == 0


def _groupe_principal(machine) -> str:
    return machine.run(f"id -gn {COMPTE}").stdout.strip()


def _regle_du_compte(host) -> dict:
    """La règle active qui pose le compte sur le groupe de machines, ou un échec."""
    comptes = {
        d["id"]
        for d in _api(host, "/directives")["directives"]
        if d["techniqueName"] == "userManagement"
        and f'"USERGROUP_USER_LOGIN", "value": "{COMPTE}"' in json.dumps(d["parameters"])
    }
    assert comptes, message(
        en=f"No directive of the Users technique manages the account {COMPTE!r}.",
        fr=f"Aucune directive de la technique Users ne gère le compte {COMPTE!r}.",
    )
    porteuses = [
        r for r in _api(host, "/rules")["rules"] if comptes & set(r.get("directives", []))
    ]
    assert porteuses, message(
        en=f"The directive of the account {COMPTE!r} is in no rule: it applies nowhere.",
        fr=f"La directive du compte {COMPTE!r} n'est dans aucune règle : elle ne s'applique nulle part.",
    )
    groupe = next(
        (g for g in _api(host, "/groups")["groups"] if g["displayName"] == GROUPE_RUDDER), None
    )
    assert groupe, message(
        en=f"The group {GROUPE_RUDDER!r} provided by the lab is gone. Start again with `dsoxlab reset`.",
        fr=f"Le groupe {GROUPE_RUDDER!r} fourni par le lab a disparu. Repartez avec `dsoxlab reset`.",
    )
    visent = [
        r
        for r in porteuses
        if r.get("enabled") and f"group:{groupe['id']}" in json.dumps(r.get("targets", []))
    ]
    assert visent, message(
        en=f"The rule {porteuses[0]['displayName']!r} must be enabled and target the group {GROUPE_RUDDER!r}.",
        fr=f"La règle {porteuses[0]['displayName']!r} doit être activée et viser le groupe {GROUPE_RUDDER!r}.",
    )
    return visent[0]


def _verifier_la_presence(cible) -> None:
    assert _existe(cible), message(
        en=f"The account {COMPTE!r} does not exist on {CIBLE}, even after two forced runs. "
        "Read a run there: which line is in error?",
        fr=f"Le compte {COMPTE!r} n'existe pas sur {CIBLE}, même après deux runs forcés. "
        "Lisez un run sur cette machine : quelle ligne est en erreur ?",
    )


@pytest.fixture(scope="module")
def runs_forces(cible, autre) -> None:
    """Deux runs : la clé d'un compte neuf n'est posée qu'au second."""
    for machine in (cible, autre):
        machine.run("rudder agent run")
        machine.run("rudder agent run")


# ----------------------------------------------------------------------
# 1. Le compte, sur la machine visée, posé par une règle.
# ----------------------------------------------------------------------
def test_le_compte_existe_avec_son_groupe_principal(host, cible, runs_forces):
    _regle_du_compte(host)
    _verifier_la_presence(cible)
    principal = _groupe_principal(cible)
    assert principal == GROUPE, message(
        en=f"The primary group of {COMPTE!r} must be {GROUPE!r}. Found: {principal!r}.",
        fr=f"Le groupe principal de {COMPTE!r} doit être {GROUPE!r}. Trouvé : {principal!r}.",
    )


# ----------------------------------------------------------------------
# 2. Rien sur l'autre machine. Vrai sur un lab neuf, donc lié au test 1.
# ----------------------------------------------------------------------
def test_le_compte_est_absent_de_l_autre_machine(host, cible, autre, runs_forces):
    _regle_du_compte(host)
    _verifier_la_presence(cible)
    assert not _existe(autre), message(
        en=f"The account {COMPTE!r} also exists on {AUTRE}. Check which machines your rule targets, "
        f"then remove it there with `sudo userdel -r {COMPTE}`.",
        fr=f"Le compte {COMPTE!r} existe aussi sur {AUTRE}. Vérifiez les machines que votre règle vise, "
        f"puis retirez-le de là avec `sudo userdel -r {COMPTE}`.",
    )
    assert autre.run(f"getent group {GROUPE}").rc != 0, message(
        en=f"The Unix group {GROUPE!r} also exists on {AUTRE}. Check the targets of your rule, "
        f"then remove it there with `sudo groupdel {GROUPE}`.",
        fr=f"Le groupe Unix {GROUPE!r} existe aussi sur {AUTRE}. Vérifiez les cibles de votre règle, "
        f"puis retirez-le de là avec `sudo groupdel {GROUPE}`.",
    )


# ----------------------------------------------------------------------
# 3. Le groupe secondaire.
# ----------------------------------------------------------------------
def test_le_compte_est_membre_du_groupe_secondaire(host, cible, runs_forces):
    _regle_du_compte(host)
    _verifier_la_presence(cible)
    groupes = cible.run(f"id -Gn {COMPTE}").stdout.split()
    assert SECONDAIRE in groupes, message(
        en=f"{COMPTE!r} is not a member of the group {SECONDAIRE!r} on {CIBLE}. Groups found: {groupes}.",
        fr=f"{COMPTE!r} n'est pas membre du groupe {SECONDAIRE!r} sur {CIBLE}. Groupes trouvés : {groupes}.",
    )


# ----------------------------------------------------------------------
# 4. La connexion par clé, et le mot de passe verrouillé.
# ----------------------------------------------------------------------
def test_la_connexion_par_cle_fonctionne(host, cible, runs_forces):
    _verifier_la_presence(cible)
    etat = cible.run(f"passwd -S {COMPTE}").stdout.split()
    assert len(etat) > 1 and etat[1] == "L", message(
        en=f"The password of {COMPTE!r} is not locked. In the directive of the account, "
        "choose Enter pre-hashed value and type `*`.",
        fr=f"Le mot de passe de {COMPTE!r} n'est pas verrouillé. Dans la directive du compte, "
        "choisissez Enter pre-hashed value et saisissez `*`.",
    )
    res = host.run(
        f"sudo -u {SESSION} ssh -n -o BatchMode=yes -o ConnectTimeout=10 -o LogLevel=ERROR "
        f"-o IdentitiesOnly=yes -i /home/{SESSION}/cles/{COMPTE} {COMPTE}@{CIBLE} id -un"
    )
    assert res.stdout.strip() == COMPTE, message(
        en=f"{COMPTE!r} cannot log in to {CIBLE} with the key ~/cles/{COMPTE}. "
        f"Is the whole line of ~/cles/{COMPTE}.pub in the directive of the key? Answer: {res.stderr.strip()[-200:]}",
        fr=f"{COMPTE!r} ne peut pas se connecter à {CIBLE} avec la clé ~/cles/{COMPTE}. "
        f"Toute la ligne de ~/cles/{COMPTE}.pub est-elle dans la directive de la clé ? "
        f"Réponse : {res.stderr.strip()[-200:]}",
    )


def _supprimer(cible, groupe_aussi: bool) -> None:
    """Défait le compte à la main, comme un collègue le ferait par erreur."""
    _verifier_la_presence(cible)
    # Les processus d'une session restent une dizaine de secondes après elle.
    for _ in range(15):
        res = cible.run(f"userdel {COMPTE}")
        if res.rc != 8:
            break
        time.sleep(2)
    assert not _existe(cible), message(
        en=f"The test could not delete {COMPTE!r} on {CIBLE}. Close its open sessions and try again.",
        fr=f"Le test n'a pas pu supprimer {COMPTE!r} sur {CIBLE}. Fermez ses sessions ouvertes et recommencez.",
    )
    if groupe_aussi:
        cible.run(f"groupdel {GROUPE}")


# ----------------------------------------------------------------------
# 5. La dérive : le compte supprimé à la main revient au run suivant.
# ----------------------------------------------------------------------
def test_un_compte_supprime_revient_au_run_suivant(cible, runs_forces):
    _supprimer(cible, groupe_aussi=False)
    cible.run("rudder agent run")
    assert _existe(cible), message(
        en=f"The test deleted {COMPTE!r} on {CIBLE}, and the next run did not create it again. "
        "Is the directive in an enabled rule, in Enforce mode?",
        fr=f"Le test a supprimé {COMPTE!r} sur {CIBLE}, et le run suivant ne l'a pas recréé. "
        "La directive est-elle dans une règle activée, en mode Enforce ?",
    )


# ----------------------------------------------------------------------
# 6. L'ordre : le groupe Unix passe avant le compte, donc un run suffit.
# ----------------------------------------------------------------------
def test_un_seul_run_remet_le_groupe_et_le_compte(cible, runs_forces):
    _supprimer(cible, groupe_aussi=True)
    cible.run("rudder agent run")
    en_un_run = _existe(cible) and _groupe_principal(cible) == GROUPE
    # Le second run repose la clé, et répare un mauvais ordre : la machine
    # reste en état pour le test suivant.
    cible.run("rudder agent run")
    assert en_un_run, message(
        en=f"The test deleted {COMPTE!r} and the Unix group {GROUPE!r} on {CIBLE}: one run was not enough "
        "to bring both back. Rudder must handle the group before the account. What decides the order?",
        fr=f"Le test a supprimé {COMPTE!r} et le groupe Unix {GROUPE!r} sur {CIBLE} : un seul run n'a pas "
        "suffi pour les remettre. Rudder doit traiter le groupe avant le compte. Qu'est-ce qui fixe l'ordre ?",
    )


# ----------------------------------------------------------------------
# 7. La conformité de la règle, telle que l'API la donne.
# ----------------------------------------------------------------------
def test_la_regle_est_conforme_a_cent_pour_cent(host, cible, runs_forces):
    regle = _regle_du_compte(host)
    cible.run("rudder agent run")
    taux = None
    for _ in range(15):
        taux = _api(host, f"/compliance/rules/{regle['id']}?level=1")["rules"][0]["compliance"]
        if taux == 100:
            break
        time.sleep(2)
    assert taux == 100, message(
        en=f"The rule {regle['displayName']!r} is at {taux} % compliance. Open it and look for the line in error.",
        fr=f"La règle {regle['displayName']!r} est à {taux} % de conformité. Ouvrez-la et cherchez la ligne en erreur.",
    )
