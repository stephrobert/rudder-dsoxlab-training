"""test_functional.py : rudder-epreuve-avance

Les objets du serveur se lisent par l'API, avec le jeton système. L'effet se
lit auprès du service, sur les agents, après un run lancé par le contrôle.

1. Le serveur liste la technique pg_connexions, avec le paramètre `connexions`.
2. Une directive fondée sur elle, active, est dans une règle active qui vise
   le groupe « Bases de données ».
3. Après un run, PostgreSQL emploie 120 connexions sur web-01. web-02 n'a ni
   PostgreSQL ni le fichier, et le PostgreSQL du serveur n'a pas le fichier.
4. Le contrôle passe la propriété pg_connexions de web-01 à 150 par l'API, sans
   toucher à ses autres propriétés : au run suivant, PostgreSQL emploie 150.
   Le contrôle remet ensuite 120.
5. La règle supprimée par le setup est revenue avec son identifiant d'origine,
   ses directives et ses cibles, active ; la purge est sur les deux agents.
   Puis le contrôle retouche le fichier de web-01 : le run suivant le répare.
6. Le cas de test de ~/pg_connexions passe sur la technique de l'apprenant et
   échoue sur une technique abîmée.

Aucun n'est vrai au départ. Le 4 ne compte que si le 3 passe, le 6 que si le
1 passe. Un contrôle éliminatoire (1, 3, 5) ne s'appuie jamais sur un autre
contrôle : le 3 lit l'état du service, quelle que soit la cible de la règle.
"""

from __future__ import annotations

import base64
import json
import time
from pathlib import Path
from typing import Any

import pytest

from conftest import lab_host, message

SERVEUR = "rudder.lab"
BASE = "web-01.lab"
WEB = "web-02.lab"
POSTE = "poste-rudder.lab"
TECHNIQUE = "pg_connexions"
PARAMETRE = "connexions"
PROPRIETE = "pg_connexions"
VALEUR = "120"
AUTRE_VALEUR = "150"
GROUPE = "Bases de données"
REGLAGE = "/etc/postgresql/17/main/conf.d/connexions.conf"
LECTURE = "runuser -u postgres -- psql -tAc 'SHOW max_connections'"
NOTES = "/root/.lab-controle/regle.json"
PURGE = "/etc/cron.d/purge-applis"
LIGNE_PURGE = "30 2 * * * root find /var/tmp -name 'appli-*' -mtime +7 -delete"
API = "https://localhost/rudder/api/latest"
JETON = "/var/rudder/run/api-token-header"
SCRIPT = Path(__file__).with_name("controle_poste.py")


@pytest.fixture(scope="module")
def serveur() -> Any:
    return lab_host(SERVEUR)


@pytest.fixture(scope="module")
def base() -> Any:
    return lab_host(BASE)


@pytest.fixture(scope="module")
def web() -> Any:
    return lab_host(WEB)


@pytest.fixture(scope="module")
def poste() -> Any:
    return lab_host(POSTE)


def _api(serveur, chemin: str, methode: str = "GET", corps: dict | None = None) -> dict:
    commande = f"curl -k -s -X {methode} -H @{JETON} '{API}{chemin}'"
    if corps is not None:
        code = base64.b64encode(json.dumps(corps).encode()).decode()
        commande = (f"printf %s {code} | base64 -d | curl -k -s -X {methode} -H @{JETON} "
                    f"-H 'Content-Type: application/json' --data-binary @- '{API}{chemin}'")
    for _ in range(12):
        res = serveur.run(commande)
        if res.rc == 0:
            try:
                reponse = json.loads(res.stdout)
            except ValueError:
                reponse = {}
            if reponse.get("result") == "success":
                return reponse["data"]
            if reponse.get("result") == "error" and methode == "GET":
                return {}
        time.sleep(5)
    pytest.fail(
        message(
            en=f"The Rudder API does not answer on {chemin}. Is rudder-jetty running on rudder.lab?",
            fr=f"L'API de Rudder ne répond pas sur {chemin}. rudder-jetty tourne-t-il sur rudder.lab ?",
        )
    )


def _parametres(serveur) -> list[str]:
    """Les paramètres de la plus haute version de la technique, vide si elle est absente."""
    techniques = _api(serveur, f"/techniques/{TECHNIQUE}").get("techniques", [])
    if not techniques:
        return []
    derniere = max(techniques, key=lambda t: tuple(int(x) for x in t["version"].split(".") if x.isdigit()))
    return sorted(p["name"] for p in derniere.get("parameters", []))


def _groupe(serveur) -> str | None:
    groupes = _api(serveur, "/groups")["groups"]
    return next((g["id"] for g in groupes if g["displayName"] == GROUPE), None)


def _regles_avec_la_technique(serveur) -> list[dict]:
    """Les règles actives qui portent une directive active de la technique, quelle que soit leur cible."""
    directives = {
        d["id"] for d in _api(serveur, "/directives")["directives"]
        if d.get("techniqueName") == TECHNIQUE and d.get("enabled", True)
    }
    return [
        regle for regle in _api(serveur, "/rules")["rules"]
        if regle.get("enabled") and directives & set(regle.get("directives", []))
    ]


def _regles_sur_le_groupe(serveur) -> list[str]:
    """Les règles actives qui visent le groupe avec une directive active de la technique."""
    groupe = _groupe(serveur)
    if not groupe:
        return []
    return [
        regle["displayName"] for regle in _regles_avec_la_technique(serveur)
        if f"group:{groupe}" in json.dumps(regle.get("targets", []))
    ]


def _noeud(serveur, nom: str) -> dict:
    noeuds = _api(serveur, "/nodes?include=minimal,properties")["nodes"]
    return next((n for n in noeuds if n["hostname"] == nom), {})


def _poser(serveur, nom: str, valeur: str) -> None:
    noeud = _noeud(serveur, nom)
    _api(serveur, f"/nodes/{noeud['id']}", "POST", {"properties": [{"name": PROPRIETE, "value": valeur}]})


def _proprietes(serveur, nom: str) -> dict[str, str]:
    return {
        p["name"]: json.dumps(p["value"]) if not isinstance(p["value"], str) else p["value"]
        for p in _noeud(serveur, nom).get("properties", [])
    }


def _agent_libre(machine) -> None:
    """Attend la fin d'un run déjà lancé, par exemple le run périodique.

    Deux runs en même temps se disputent dpkg : l'un installe postgresql,
    l'autre échoue à l'installer mais écrit déjà connexions.conf, et PostgreSQL
    ne démarre jamais. Le contrôle ne doit pas provoquer cette course.
    """
    machine.run("timeout 300 sh -c 'while pgrep -x cf-agent > /dev/null; do sleep 2; done'")


def _run(machine) -> None:
    _agent_libre(machine)
    machine.run("rudder agent update")
    _agent_libre(machine)
    machine.run("rudder agent run")


def _connexions(machine) -> str:
    res = machine.run(LECTURE)
    return res.stdout.strip() if res.rc == 0 else ""


def _attendre_connexions(machine, voulu: str, essais: int = 6) -> str:
    lu = ""
    for _ in range(essais):
        _run(machine)
        lu = _connexions(machine)
        if lu == voulu:
            return lu
        time.sleep(10)
    return lu


def _purge_en_place(machine) -> bool:
    fichier = machine.file(PURGE)
    return fichier.exists and LIGNE_PURGE in fichier.content_string


def _poste(poste, action: str) -> dict:
    code = base64.b64encode(SCRIPT.read_bytes()).decode()
    res = poste.run(
        f"printf %s {code} | base64 -d > /root/.controle-lab.py && "
        f"python3 /root/.controle-lab.py {action}; rm -f /root/.controle-lab.py"
    )
    lignes = res.stdout.strip().splitlines()
    try:
        return json.loads(lignes[-1])
    except (IndexError, ValueError):
        return {"erreur": f"rc={res.rc} {res.stderr.strip()[-300:]}"}


@pytest.fixture(scope="module")
def etat_sur_la_base(serveur, base) -> str:
    """Contrôle 3, joué une fois : la valeur qu'emploie PostgreSQL sur web-01.

    Sans aucune règle active qui porte la technique, rien ne peut écrire le
    réglage : inutile d'attendre six runs. La cible de la règle, elle, n'est pas
    regardée ici, c'est le contrôle 2 qui la juge.
    """
    if not _regles_avec_la_technique(serveur):
        return ""
    return _attendre_connexions(base, VALEUR)


def _exiger(condition: bool, numero: int) -> None:
    if not condition:
        pytest.fail(
            message(
                en=f"Not counted yet: this check only counts once check {numero} passes.",
                fr=f"Pas encore compté : ce contrôle ne compte que si le contrôle {numero} passe.",
            )
        )


# ----------------------------------------------------------------------
# 1. La technique est sur le serveur, avec son paramètre.
# ----------------------------------------------------------------------
def test_la_technique_est_sur_le_serveur(serveur):
    parametres = _parametres(serveur)
    assert PARAMETRE in parametres, message(
        en=f"The server lists {TECHNIQUE} with the parameters {parametres}, `{PARAMETRE}` expected.",
        fr=f"Le serveur liste {TECHNIQUE} avec les paramètres {parametres}, `{PARAMETRE}` attendu.",
    )


# ----------------------------------------------------------------------
# 2. Une directive et une règle visent le groupe des bases.
# ----------------------------------------------------------------------
def test_une_regle_vise_le_groupe_des_bases(serveur):
    assert _regles_sur_le_groupe(serveur), message(
        en=f"No enabled rule targets the group {GROUPE!r} with an enabled directive based on {TECHNIQUE}.",
        fr=f"Aucune règle active ne vise le groupe {GROUPE!r} avec une directive active fondée sur {TECHNIQUE}.",
    )


# ----------------------------------------------------------------------
# 3. PostgreSQL emploie la valeur sur web-01, et seulement là.
# ----------------------------------------------------------------------
def test_l_etat_est_sur_le_groupe_seulement(serveur, base, web, etat_sur_la_base):
    assert etat_sur_la_base == VALEUR, message(
        en=f"After a run, PostgreSQL on web-01 uses {etat_sur_la_base or 'nothing'} connections, {VALEUR} expected.",
        fr=f"Après un run, PostgreSQL sur web-01 emploie {etat_sur_la_base or 'rien'} connexions, {VALEUR} attendu.",
    )
    _run(web)
    _run(serveur)
    ailleurs = [nom for nom, machine in ((WEB, web), (SERVEUR, serveur)) if machine.file(REGLAGE).exists]
    if web.package("postgresql").is_installed:
        ailleurs.append(f"{WEB} (postgresql)")
    assert not ailleurs, message(
        en=f"The setting also reached {ailleurs}. Only the group {GROUPE!r} must receive it.",
        fr=f"Le réglage est aussi arrivé sur {ailleurs}. Seul le groupe {GROUPE!r} doit le recevoir.",
    )


# ----------------------------------------------------------------------
# 4. Une propriété changée arrive au service au run suivant.
# ----------------------------------------------------------------------
def test_la_propriete_pilote_le_service(serveur, base, etat_sur_la_base):
    _exiger(etat_sur_la_base == VALEUR, 3)
    avant = _proprietes(serveur, BASE)
    try:
        _poser(serveur, BASE, AUTRE_VALEUR)
        apres = _proprietes(serveur, BASE)
        autres = {k: v for k, v in avant.items() if k != PROPRIETE}
        assert {k: v for k, v in apres.items() if k != PROPRIETE} == autres, message(
            en="The check changed other properties of web-01 than pg_connexions.",
            fr="Le contrôle a changé d'autres propriétés de web-01 que pg_connexions.",
        )
        lu = _attendre_connexions(base, AUTRE_VALEUR, essais=9)
        assert lu == AUTRE_VALEUR, message(
            en=f"The check set {PROPRIETE}={AUTRE_VALEUR} on web-01. After the next runs, PostgreSQL uses "
            f"{lu or 'nothing'} connections: the value does not come from the property.",
            fr=f"Le contrôle a posé {PROPRIETE}={AUTRE_VALEUR} sur web-01. Après les runs suivants, PostgreSQL "
            f"emploie {lu or 'rien'} connexions : la valeur ne vient pas de la propriété.",
        )
    finally:
        # Une valeur vide retire la propriété : celle de l'apprenant revient telle quelle.
        _poser(serveur, BASE, avant.get(PROPRIETE, ""))
        _attendre_connexions(base, avant.get(PROPRIETE, VALEUR))


# ----------------------------------------------------------------------
# 5. La règle supprimée est revenue, avec son identifiant, et répare.
# ----------------------------------------------------------------------
def test_la_regle_supprimee_est_revenue(serveur, base, web):
    notes = json.loads(serveur.run(f"cat {NOTES}").stdout or "{}")
    assert notes, message(
        en="The check notes are missing on rudder.lab. Run `dsoxlab reset rudder-epreuve-avance`.",
        fr="Les notes du contrôle manquent sur rudder.lab. Jouez `dsoxlab reset rudder-epreuve-avance`.",
    )
    regles = _api(serveur, f"/rules/{notes['id']}").get("rules", [])
    assert regles, message(
        en=f"No rule has the identifier {notes['id']}, the one of the deleted rule. A rule created "
        "again by hand gets a new identifier.",
        fr=f"Aucune règle ne porte l'identifiant {notes['id']}, celui de la règle supprimée. Une règle "
        "recréée à la main reçoit un nouvel identifiant.",
    )
    regle = regles[0]
    assert regle.get("enabled") and sorted(regle.get("directives", [])) == sorted(notes["directives"]) \
        and regle.get("targets") == notes["targets"], message(
        en="The rule is back, but it is disabled or lost its directive or its group.",
        fr="La règle est revenue, mais elle est désactivée ou a perdu sa directive ou son groupe.",
    )
    for nom, machine in ((BASE, base), (WEB, web)):
        for _ in range(6):
            _run(machine)
            if _purge_en_place(machine):
                break
            time.sleep(10)
        assert _purge_en_place(machine), message(
            en=f"After a run, {PURGE} is missing or wrong on {nom}.",
            fr=f"Après un run, {PURGE} manque ou est faux sur {nom}.",
        )
    _agent_libre(base)
    base.run(f"printf 'retouche\\n' > {PURGE}")
    base.run("rudder agent run")
    assert _purge_en_place(base), message(
        en=f"The check edited {PURGE} on web-01. After a run, the file is not repaired.",
        fr=f"Le contrôle a retouché {PURGE} sur web-01. Après un run, le fichier n'est pas réparé.",
    )


# ----------------------------------------------------------------------
# 6. Le cas de test sait échouer.
# ----------------------------------------------------------------------
def test_le_cas_de_test_sait_echouer(serveur, poste):
    _exiger(PARAMETRE in _parametres(serveur), 1)
    r = _poste(poste, "cas-de-test")
    if "erreur" in r:
        pytest.fail(
            message(
                en=f"The check could not run on poste-rudder.lab: {r['erreur']}",
                fr=f"Le contrôle n'a pas pu se jouer sur poste-rudder.lab : {r['erreur']}",
            )
        )
    assert not r.get("absent") and r.get("tests"), message(
        en="~/pg_connexions on poste-rudder.lab has no technique.yml or no test case in tests/.",
        fr="~/pg_connexions sur poste-rudder.lab n'a pas de technique.yml ou pas de cas de test dans tests/.",
    )
    assert r["juste"]["rc"] == 0, message(
        en=f"`rudderc test` fails on your technique: {r['juste']['sortie']}",
        fr=f"`rudderc test` échoue sur votre technique : {r['juste']['sortie']}",
    )
    assert r.get("emploie_le_parametre") and r["abimee"]["rc"] != 0, message(
        en=f"Your test case still passes when the technique writes another value than `${{{PARAMETRE}}}`.",
        fr=f"Votre cas de test passe encore quand la technique écrit une autre valeur que `${{{PARAMETRE}}}`.",
    )
