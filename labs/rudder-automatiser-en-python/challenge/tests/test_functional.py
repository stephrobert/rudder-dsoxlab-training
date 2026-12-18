"""test_functional.py : rudder-automatiser-en-python

Ces tests lancent eux-mêmes les deux scripts de l'apprenant, sur web-01.lab,
sous son compte, depuis /home/ansible/cache-python, avec venv/bin/python. Le
jeton vient d'un compte de contrôle en écriture que les tests créent avec le
jeton système, puis suppriment : le jeton de l'apprenant n'est jamais lu.

Les objets se relisent par l'API du serveur avec le jeton système. La
relance se prouve dans le journal d'accès du serveur web, où chaque écriture
laisse une ligne. Le fichier de web-02.lab se lit après un run forcé.

Aucun n'est vrai au départ : le dossier, le venv et les scripts n'existent pas.
Chaque test exige d'abord une exécution réussie de cache.py.
"""

from __future__ import annotations

import base64
import json
import re
import time
import uuid
from typing import Any

import pytest

from conftest import lab_host, message

SERVEUR = "rudder.lab"
POSTE = "web-01.lab"
CIBLE = "web-02.lab"
DOSSIER = "/home/ansible/cache-python"
GROUPE = "Serveurs de cache"
DIRECTIVE = "Configuration cache"
REGLE = "Cache des serveurs"
FICHIER = "/etc/cache.conf"
VOULU = "taille=512"
CONTROLE = "controle-python"
API = "https://localhost/rudder/api/24"
JETON = "/var/rudder/run/api-token-header"
JOURNAL = "/var/log/rudder/apache2/access.log"
PAYLOAD = "GENERIC_FILE_CONTENT_PAYLOAD"


@pytest.fixture(scope="module")
def serveur() -> Any:
    return lab_host(SERVEUR)


@pytest.fixture(scope="module")
def cible() -> Any:
    return lab_host(CIBLE)


def _api(serveur, chemin: str, methode: str = "GET", corps: dict | None = None) -> dict:
    donnees = ""
    if corps is not None:
        encode = base64.b64encode(json.dumps(corps).encode()).decode()
        donnees = f"-H 'Content-Type: application/json' --data-binary \"$(echo {encode} | base64 -d)\""
    for _ in range(12):
        res = serveur.run(f"curl -k -s -X {methode} -H @{JETON} {donnees} '{API}{chemin}'")
        if res.rc == 0:
            try:
                reponse = json.loads(res.stdout)
            except ValueError:
                reponse = None
            if reponse is not None and reponse.get("result") == "success":
                return reponse["data"]
            if reponse is not None and methode != "GET":
                pytest.fail(f"{methode} {chemin} : {reponse.get('errorDetails')}")
        time.sleep(5)
    pytest.fail(
        message(
            en=f"The Rudder API does not answer on {chemin}. Is rudder-jetty running on rudder.lab?",
            fr=f"L'API de Rudder ne répond pas sur {chemin}. rudder-jetty tourne-t-il sur rudder.lab ?",
        )
    )


@pytest.fixture(scope="module")
def jeton(serveur) -> Any:
    """Un compte de contrôle en écriture, créé pour les tests, retiré après eux."""

    def _retirer() -> None:
        for compte in _api(serveur, "/apiaccounts")["accounts"]:
            if compte["name"] == CONTROLE:
                _api(serveur, f"/apiaccounts/{compte['id']}", "DELETE")

    _retirer()
    fin = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(time.time() + 86400))
    compte = _api(serveur, "/apiaccounts", "POST", {
        "name": CONTROLE, "description": "tests du lab", "status": "enabled",
        "generateToken": True, "authorizationType": "rw", "expirationPolicy": "datetime",
        "expirationDate": fin, "tenants": "*",
    })["accounts"][0]
    yield compte["token"]
    _retirer()


def _lancer(host, script: str, jeton: str) -> Any:
    for chemin, quoi_en, quoi_fr in (
        (DOSSIER, "the working folder", "le dossier de travail"),
        (f"{DOSSIER}/venv/bin/python", "the virtual environment", "l'environnement virtuel"),
        (f"{DOSSIER}/rudder.pem", "the server certificate", "le certificat du serveur"),
        (f"{DOSSIER}/{script}", f"the script {script}", f"le script {script}"),
    ):
        assert host.file(chemin).exists, message(
            en=f"{chemin} is missing on {POSTE}: create {quoi_en}.",
            fr=f"{chemin} manque sur {POSTE} : créez {quoi_fr}.",
        )
    return host.run(
        f"cd {DOSSIER} && timeout 120 runuser -u ansible -- "
        f"env RUDDER_TOKEN={jeton} venv/bin/python {script}"
    )


def _executer(host, jeton: str) -> str:
    res = _lancer(host, "cache.py", jeton)
    assert res.rc == 0, message(
        en=f"`venv/bin/python cache.py` ends with code {res.rc} on {POSTE}, with a valid write "
        f"token. Output:\n{res.stdout}{res.stderr}",
        fr=f"`venv/bin/python cache.py` se termine avec le code {res.rc} sur {POSTE}, avec un "
        f"jeton valable en écriture. Sortie :\n{res.stdout}{res.stderr}",
    )
    return res.stdout


def _par_nom(serveur, collection: str, nom: str) -> list[dict]:
    return [o for o in _api(serveur, f"/{collection}")[collection] if o["displayName"] == nom]


def _un_seul(serveur, collection: str, nom: str, mot_en: str, mot_fr: str) -> dict:
    trouves = _par_nom(serveur, collection, nom)
    assert trouves, message(
        en=f"After cache.py, no {mot_en} is named {nom!r}.",
        fr=f"Après cache.py, aucun{mot_fr} ne s'appelle {nom!r}.",
    )
    assert len(trouves) == 1, message(
        en=f"{len(trouves)} objects are named {nom!r}: the script must find the existing one "
        "before creating.",
        fr=f"{len(trouves)} objets s'appellent {nom!r} : le script doit chercher l'existant avant "
        "de créer.",
    )
    return trouves[0]


def _variable(directive: dict, nom: str) -> str | None:
    """Cherche une variable dans l'arborescence des sections d'une directive."""

    def _fouiller(section: Any) -> str | None:
        if isinstance(section, dict):
            for cle, valeur in section.items():
                if cle == "var" and isinstance(valeur, dict) and valeur.get("name") == nom:
                    return valeur.get("value")
                trouve = _fouiller(valeur)
                if trouve is not None:
                    return trouve
        if isinstance(section, list):
            for element in section:
                trouve = _fouiller(element)
                if trouve is not None:
                    return trouve
        return None

    return _fouiller(directive.get("parameters"))


def _id_du_node(serveur, machine: str) -> str:
    nodes = _api(serveur, "/nodes?include=minimal")["nodes"]
    node = next((n for n in nodes if n["hostname"] == machine), None)
    assert node is not None, message(
        en=f"{machine} is not an accepted node any more. Run `dsoxlab reset`.",
        fr=f"{machine} n'est plus un node accepté. Jouez `dsoxlab reset`.",
    )
    return node["id"]


def _ecritures(serveur) -> int:
    res = serveur.run(f"grep -cE '\"(PUT|POST|DELETE) /rudder/api' {JOURNAL}")
    return int(res.stdout.strip() or 0)


# ----------------------------------------------------------------------
# 1. Après une exécution, les trois objets existent et sont reliés.
# ----------------------------------------------------------------------
def test_la_premiere_execution_cree_les_objets_relies(host, serveur, jeton):
    _executer(host, jeton)
    groupe = _un_seul(serveur, "groups", GROUPE, "group", " groupe")
    assert groupe.get("dynamic") is True, message(
        en=f"The group {GROUPE!r} is static: make it dynamic.",
        fr=f"Le groupe {GROUPE!r} est statique : rendez-le dynamique.",
    )
    web02 = _id_du_node(serveur, CIBLE)
    assert groupe.get("nodeIds") == [web02], message(
        en=f"The group {GROUPE!r} must hold {CIBLE} and only it (ids found: {groupe.get('nodeIds')}).",
        fr=f"Le groupe {GROUPE!r} doit contenir {CIBLE}, et elle seule (identifiants trouvés : "
        f"{groupe.get('nodeIds')}).",
    )
    directive = _un_seul(serveur, "directives", DIRECTIVE, "directive", "e directive")
    assert directive.get("techniqueName") == "checkGenericFileContent", message(
        en=f"The directive {DIRECTIVE!r} must use the File content technique.",
        fr=f"La directive {DIRECTIVE!r} doit utiliser la technique File content.",
    )
    chemin = _variable(directive, "GENERIC_FILE_CONTENT_PATH")
    contenu = (_variable(directive, PAYLOAD) or "").strip()
    assert chemin == FICHIER and contenu == VOULU, message(
        en=f"The directive {DIRECTIVE!r} must write {VOULU!r} in {FICHIER} (found: {chemin!r}, "
        f"{contenu!r}).",
        fr=f"La directive {DIRECTIVE!r} doit écrire {VOULU!r} dans {FICHIER} (trouvé : {chemin!r}, "
        f"{contenu!r}).",
    )
    regle = _un_seul(serveur, "rules", REGLE, "rule", "e règle")
    assert regle.get("enabled"), message(
        en=f"The rule {REGLE!r} is disabled.",
        fr=f"La règle {REGLE!r} est désactivée.",
    )
    assert regle.get("directives") == [directive["id"]], message(
        en=f"The rule {REGLE!r} must hold the directive {DIRECTIVE!r}, and only it.",
        fr=f"La règle {REGLE!r} doit contenir la directive {DIRECTIVE!r}, et elle seule.",
    )
    cibles = regle.get("targets") or []
    inclus = [c for t in cibles if isinstance(t, dict) for c in t.get("include", {}).get("or", [])]
    inclus += [t for t in cibles if isinstance(t, str)]
    assert inclus == [f"group:{groupe['id']}"], message(
        en=f"The rule {REGLE!r} must target the group {GROUPE!r}, and only it (found: {inclus}).",
        fr=f"La règle {REGLE!r} doit viser le groupe {GROUPE!r}, et lui seul (trouvé : {inclus}).",
    )


# ----------------------------------------------------------------------
# 2. Une seconde exécution réussit et n'écrit rien sur le serveur.
# ----------------------------------------------------------------------
def test_la_seconde_execution_n_ecrit_rien(host, serveur, jeton):
    _executer(host, jeton)
    avant = _ecritures(serveur)
    sortie = _executer(host, jeton)
    apres = _ecritures(serveur)
    assert apres == avant, message(
        en=f"With every object in place, cache.py still sent {apres - avant} write(s) (PUT, POST "
        f"or DELETE in {JOURNAL}). Compare before writing. Output:\n{sortie}",
        fr=f"Avec tous les objets en place, cache.py envoie encore {apres - avant} écriture(s) "
        f"(PUT, POST ou DELETE dans {JOURNAL}). Comparez avant d'écrire. Sortie :\n{sortie}",
    )


# ----------------------------------------------------------------------
# 3. Une valeur changée à la main est remise, avec le même identifiant.
# ----------------------------------------------------------------------
def test_une_valeur_changee_est_remise(host, serveur, jeton):
    _executer(host, jeton)
    directive = _un_seul(serveur, "directives", DIRECTIVE, "directive", "e directive")
    parametres = json.loads(json.dumps(directive["parameters"]).replace(
        json.dumps(VOULU)[1:-1], "taille=64", 1))
    _api(serveur, f"/directives/{directive['id']}", "POST", {"parameters": parametres})
    change = _un_seul(serveur, "directives", DIRECTIVE, "directive", "e directive")
    assert (_variable(change, PAYLOAD) or "").strip() == "taille=64", "le test n'a pas pu changer la valeur"
    _executer(host, jeton)
    remise = _un_seul(serveur, "directives", DIRECTIVE, "directive", "e directive")
    contenu = (_variable(remise, PAYLOAD) or "").strip()
    assert contenu == VOULU, message(
        en=f"The content of {DIRECTIVE!r} was changed to 'taille=64'; after cache.py it is still "
        f"{contenu!r}. Compare the wanted fields and send a POST when they differ.",
        fr=f"Le contenu de {DIRECTIVE!r} a été changé en 'taille=64' ; après cache.py il vaut "
        f"encore {contenu!r}. Comparez les champs voulus et envoyez un POST quand ils diffèrent.",
    )
    assert remise["id"] == directive["id"], message(
        en=f"The directive {DIRECTIVE!r} has a new id: fix it with a POST on its id, do not "
        "create it again.",
        fr=f"La directive {DIRECTIVE!r} a un nouvel identifiant : corrigez-la par un POST sur son "
        "identifiant, ne la recréez pas.",
    )


# ----------------------------------------------------------------------
# 4. Une règle supprimée est recréée ; groupe et directive restent.
# ----------------------------------------------------------------------
def test_une_regle_supprimee_est_recreee(host, serveur, jeton):
    _executer(host, jeton)
    groupe = _un_seul(serveur, "groups", GROUPE, "group", " groupe")["id"]
    directive = _un_seul(serveur, "directives", DIRECTIVE, "directive", "e directive")["id"]
    regle = _un_seul(serveur, "rules", REGLE, "rule", "e règle")["id"]
    _api(serveur, f"/rules/{regle}", "DELETE")
    _executer(host, jeton)
    nouvelle = _par_nom(serveur, "rules", REGLE)
    assert len(nouvelle) == 1, message(
        en=f"The rule {REGLE!r} was deleted; after cache.py, {len(nouvelle)} rule(s) carry its name.",
        fr=f"La règle {REGLE!r} a été supprimée ; après cache.py, {len(nouvelle)} règle(s) portent "
        "son nom.",
    )
    assert nouvelle[0].get("directives") == [directive], message(
        en=f"The new rule {REGLE!r} does not hold the existing directive {DIRECTIVE!r}.",
        fr=f"La nouvelle règle {REGLE!r} ne contient pas la directive existante {DIRECTIVE!r}.",
    )
    assert _un_seul(serveur, "groups", GROUPE, "group", " groupe")["id"] == groupe, message(
        en=f"The group {GROUPE!r} changed id: only the missing rule had to be created.",
        fr=f"Le groupe {GROUPE!r} a changé d'identifiant : seule la règle manquante devait être "
        "créée.",
    )


# ----------------------------------------------------------------------
# 5. Un faux jeton arrête le script en erreur, sans rien créer.
# ----------------------------------------------------------------------
def test_un_faux_jeton_arrete_le_script(host, serveur, jeton):
    _executer(host, jeton)
    regle = _un_seul(serveur, "rules", REGLE, "rule", "e règle")["id"]
    _api(serveur, f"/rules/{regle}", "DELETE")
    faux = uuid.uuid4().hex
    res = _lancer(host, "cache.py", faux)
    absente = not _par_nom(serveur, "rules", REGLE)
    _executer(host, jeton)
    assert res.rc != 0, message(
        en=f"With a wrong token, cache.py ends with code 0. A 401 raises nothing in requests: "
        f"examine each answer and stop in error. Output:\n{res.stdout}",
        fr=f"Avec un faux jeton, cache.py se termine avec le code 0. Un 401 ne lève rien dans "
        f"requests : examinez chaque réponse et arrêtez-vous en erreur. Sortie :\n{res.stdout}",
    )
    assert absente, message(
        en=f"With a wrong token, the rule {REGLE!r} was created anyway.",
        fr=f"Avec un faux jeton, la règle {REGLE!r} a quand même été créée.",
    )


# ----------------------------------------------------------------------
# 6. Après un run, le fichier est sur web-02.lab, et pas sur web-01.lab.
# ----------------------------------------------------------------------
def _apres_un_run(machine) -> str:
    contenu = ""
    for _ in range(6):
        machine.run("rudder agent update")
        machine.run("rudder agent run")
        contenu = machine.run(f"cat {FICHIER} 2> /dev/null").stdout.strip()
        if contenu == VOULU:
            break
    return contenu


def test_le_fichier_est_sur_web_02_seulement(host, serveur, cible, jeton):
    _executer(host, jeton)
    contenu = _apres_un_run(cible)
    assert contenu == VOULU, message(
        en=f"{FICHIER} on {CIBLE} is not right after six runs. Content found:\n{contenu}",
        fr=f"{FICHIER} n'est pas juste sur {CIBLE} après six runs. Contenu trouvé :\n{contenu}",
    )
    host.run("rudder agent update")
    host.run("rudder agent run")
    assert not host.file(FICHIER).exists, message(
        en=f"{FICHIER} also exists on {POSTE}: the group must hold {CIBLE} only.",
        fr=f"{FICHIER} existe aussi sur {POSTE} : le groupe ne doit contenir que {CIBLE}.",
    )


# ----------------------------------------------------------------------
# 7. Le rapport nomme chaque machine avec un état, et la règle.
# ----------------------------------------------------------------------
ETATS = {
    CIBLE: ("à jour", "up to date"),
    POSTE: ("rien à rapporter", "nothing to report"),
    SERVEUR: ("rien à rapporter", "nothing to report"),
}


def _ligne(sortie: str, machine: str) -> str:
    return next((ligne for ligne in sortie.splitlines() if machine in ligne), "")


def test_le_rapport_nomme_chaque_machine_et_la_regle(host, serveur, cible, jeton):
    _executer(host, jeton)
    _apres_un_run(cible)
    sortie = ""
    for _ in range(6):
        res = _lancer(host, "rapport.py", jeton)
        assert res.rc == 0, message(
            en=f"`venv/bin/python rapport.py` ends with code {res.rc}. Output:\n{res.stdout}{res.stderr}",
            fr=f"`venv/bin/python rapport.py` se termine avec le code {res.rc}. Sortie :\n"
            f"{res.stdout}{res.stderr}",
        )
        sortie = res.stdout
        if any(e in _ligne(sortie, CIBLE) for e in ETATS[CIBLE]):
            break
        time.sleep(10)
    for machine, etats in ETATS.items():
        assert any(e in _ligne(sortie, machine) for e in etats), message(
            en=f"The report has no line for {machine} with the state {etats[1]!r} (or "
            f"{etats[0]!r}). Report:\n{sortie}",
            fr=f"Le rapport n'a pas de ligne pour {machine} avec l'état {etats[0]!r} (ou "
            f"{etats[1]!r}). Rapport :\n{sortie}",
        )
    assert REGLE in sortie, message(
        en=f"The report does not name the rule {REGLE!r}. Read the rules of each machine with "
        f"level=2. Report:\n{sortie}",
        fr=f"Le rapport ne nomme pas la règle {REGLE!r}. Lisez les règles de chaque machine avec "
        f"level=2. Rapport :\n{sortie}",
    )


# ----------------------------------------------------------------------
# 8. Aucun jeton dans les scripts ni dans l'historique.
# ----------------------------------------------------------------------
FORME_DU_JETON = re.compile(r"(?<![A-Za-z0-9_-])[A-Za-z0-9_-]{32}(?![A-Za-z0-9_-])")


def test_aucun_jeton_dans_les_scripts_ni_l_historique(host, jeton):
    _executer(host, jeton)
    scripts = host.run(f"find {DOSSIER} -maxdepth 1 -name '*.py'").stdout.split()
    traces = []
    for chemin in [*scripts, "/home/ansible/.bash_history", "/root/.bash_history"]:
        fichier = host.file(chemin)
        if fichier.is_file and FORME_DU_JETON.search(fichier.content_string):
            traces.append(chemin)
    assert not traces, message(
        en=f"A token is written in {', '.join(traces)}. Revoke it, then read the new one with "
        "`read -rs RUDDER_TOKEN`: the script takes it from the environment.",
        fr=f"Un jeton est écrit dans {', '.join(traces)}. Révoquez-le, puis lisez le nouveau avec "
        "`read -rs RUDDER_TOKEN` : le script le prend dans l'environnement.",
    )


# ----------------------------------------------------------------------
# 9. Une directive ajoutée à la règle est retirée ; la règle garde son id.
# ----------------------------------------------------------------------
EN_TROP = "Directive en trop du test"


def test_une_directive_en_trop_est_retiree_de_la_regle(host, serveur, jeton):
    _executer(host, jeton)
    directive = _un_seul(serveur, "directives", DIRECTIVE, "directive", "e directive")
    regle = _un_seul(serveur, "rules", REGLE, "rule", "e règle")
    for ancienne in _par_nom(serveur, "directives", EN_TROP):
        _api(serveur, f"/directives/{ancienne['id']}", "DELETE")
    # Désactivée : un run d'agent pendant le test ne pose rien.
    en_trop = _api(serveur, "/directives", "PUT", {
        "id": str(uuid.uuid4()), "displayName": EN_TROP, "enabled": False,
        "techniqueName": directive["techniqueName"],
        "techniqueVersion": directive["techniqueVersion"],
        "parameters": directive["parameters"],
    })["directives"][0]["id"]
    try:
        _api(serveur, f"/rules/{regle['id']}", "POST", {"directives": [directive["id"], en_trop]})
        sortie = _executer(host, jeton)
        apres = _par_nom(serveur, "rules", REGLE)
    finally:
        _api(serveur, f"/directives/{en_trop}", "DELETE")
    assert len(apres) == 1 and apres[0]["id"] == regle["id"], message(
        en=f"The rule {REGLE!r} has a new id, or several rules carry its name: fix it with a POST "
        "on its id, do not create it again.",
        fr=f"La règle {REGLE!r} a un nouvel identifiant, ou plusieurs règles portent son nom : "
        "corrigez-la par un POST sur son identifiant, ne la recréez pas.",
    )
    assert apres[0].get("directives") == [directive["id"]], message(
        en=f"The test added the directive {EN_TROP!r} to the rule {REGLE!r}; after cache.py the "
        f"rule still holds it. The rule must hold {DIRECTIVE!r}, and nothing else. Output:\n{sortie}",
        fr=f"Le test a ajouté la directive {EN_TROP!r} à la règle {REGLE!r} ; après cache.py, la "
        f"règle la contient encore. La règle doit contenir {DIRECTIVE!r}, et rien d'autre. "
        f"Sortie :\n{sortie}",
    )
