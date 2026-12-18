"""test_functional.py : rudder-developper-une-technique

La version livrée par l'apprenant est celle que porte la directive
« Memcached web-01 », à condition qu'elle soit supérieure à 1.0. Le contrôle
la lit une fois et s'en sert partout.

1. La directive porte une version supérieure à 1.0, listée par le serveur.
2. Le contenu servi dans cette version est celui du dernier commit de
   `livraison` qui a modifié memcached_lab/technique.yml (ou resources/), et un
   pipeline a réussi sur ce commit ou sur un suivant.
3. check et test, rejoués sur un clone neuf de `livraison`, passent, et le test
   échoue quand la technique n'emploie plus l'un de ses paramètres.
4. Après un run, memcached sur web-01 tourne avec -m 128 et -c 2048 ; web-02
   n'a pas memcached.
5. Sur une copie du dépôt créée par le contrôle : une version neuve poussée
   sur une branche d'essai, puis sur main, donne deux pipelines verts, et le
   serveur ne reçoit aucune des deux.
6. Sur la copie, branche livraison : un contenu neuf sous un numéro neuf
   passe au vert et arrive sur le serveur, sans toucher motd_lab ; un autre
   contenu sous ce même numéro donne un pipeline rouge, et le serveur garde
   le premier.
7. Sur la copie, avec un jeton en lecture seule dans le secret : une version
   neuve donne un pipeline rouge, et le serveur ne l'a pas.
8. Le jeton du secret n'est dans aucun commit du dépôt, sur la forge comme
   dans ~/techniques.

Les contrôles 3 à 8 ne comptent que si les contrôles 1 et 2 passent. Les
contrôles 5 à 7 n'emploient que des numéros absents du serveur (90.x) : la
version livrée par l'apprenant n'est jamais visée. Ces versions d'essai restent
sur le serveur, sans directive qui les emploie : une version ne se supprime
pas seule par l'API.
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
CIBLE = "web-01.lab"
TEMOIN = "web-02.lab"
POSTE = "poste-rudder.lab"
TECHNIQUE = "memcached_lab"
AUTRE = "motd_lab"
DIRECTIVE = "Memcached web-01"
ATTENDU = ["-m 128", "-c 2048"]
API = "https://localhost/rudder/api/latest"
JETON = "/var/rudder/run/api-token-header"
DEPOT_SERVEUR = "/var/rudder/configuration-repository"
SCRIPT = Path(__file__).with_name("controle_poste.py")


@pytest.fixture(scope="module")
def serveur() -> Any:
    return lab_host(SERVEUR)


@pytest.fixture(scope="module")
def cible() -> Any:
    return lab_host(CIBLE)


@pytest.fixture(scope="module")
def temoin() -> Any:
    return lab_host(TEMOIN)


@pytest.fixture(scope="module")
def poste() -> Any:
    return lab_host(POSTE)


def _api(serveur, chemin: str) -> dict:
    for _ in range(12):
        res = serveur.run(f"curl -k -s -H @{JETON} '{API}{chemin}'")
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


def _versions(serveur, technique: str = TECHNIQUE) -> list[str]:
    return [t["version"] for t in _api(serveur, f"/techniques/{technique}")["techniques"]]


def _numero(version: str) -> tuple[int, ...]:
    try:
        return tuple(int(x) for x in version.split("."))
    except ValueError:
        return (0,)


def _poste(poste, action: str, *args: str) -> dict:
    code = base64.b64encode(SCRIPT.read_bytes()).decode()
    res = poste.run(
        f"printf %s {code} | base64 -d > /root/.controle-lab.py && "
        f"python3 /root/.controle-lab.py {action} {' '.join(args)}; rm -f /root/.controle-lab.py"
    )
    lignes = res.stdout.strip().splitlines()
    try:
        return json.loads(lignes[-1])
    except (IndexError, ValueError):
        return {"erreur": f"rc={res.rc} {res.stderr.strip()[-300:]}"}


def _erreur(resultat: dict) -> None:
    if "erreur" in resultat:
        pytest.fail(
            message(
                en=f"The check could not run on poste-rudder.lab: {resultat['erreur']}",
                fr=f"Le contrôle n'a pas pu se jouer sur poste-rudder.lab : {resultat['erreur']}",
            )
        )


@pytest.fixture(scope="module")
def livree(serveur) -> str | None:
    """La version qu'emploie la directive, si elle est supérieure à 1.0 et listée."""
    directive = next(
        (d for d in _api(serveur, "/directives")["directives"] if d["displayName"] == DIRECTIVE), None
    )
    if directive is None:
        return None
    version = directive["techniqueVersion"]
    if _numero(version) <= (1, 0) or version not in _versions(serveur):
        return None
    return version


@pytest.fixture(scope="module")
def livraison(poste, livree) -> dict:
    if livree is None:
        return {}
    return _poste(poste, "livraison", livree)


def _controle_2(livree: str | None, livraison: dict) -> bool:
    return bool(
        livree
        and livraison.get("commit")
        and livraison.get("version_du_commit") == livree
        and livraison.get("meme_contenu")
        and livraison.get("pipeline_reussi")
    )


def _exiger_le_controle_2(livree: str | None, livraison: dict) -> None:
    if not _controle_2(livree, livraison):
        pytest.fail(
            message(
                en="Not counted yet: this check only counts once the directive uses a version delivered by "
                "the pipeline from livraison (checks 1 and 2).",
                fr="Pas encore compté : ce contrôle ne compte que si la directive emploie une version livrée "
                "par le pipeline depuis livraison (contrôles 1 et 2).",
            )
        )


@pytest.fixture(scope="module")
def numeros(serveur, livree, livraison) -> list[str]:
    """Cinq numéros jamais servis, pour les contrôles 5 à 7."""
    if not _controle_2(livree, livraison):
        return []
    deja = set(_versions(serveur))
    k = 0
    while any(f"90.{k + i}" in deja for i in range(5)):
        k += 1
    return [f"90.{k + i}" for i in range(5)]


@pytest.fixture(scope="module")
def copie(poste, numeros) -> Any:
    """La copie du dépôt, créée une fois pour les contrôles 5 à 7, puis supprimée."""
    if not numeros:
        yield {}
        return
    resultat = _poste(poste, "copie")
    yield resultat
    _poste(poste, "nettoyer")


# ----------------------------------------------------------------------
# 1. La directive emploie une version livrée.
# ----------------------------------------------------------------------
def test_la_directive_emploie_une_version_livree(serveur, livree):
    directive = next(
        (d for d in _api(serveur, "/directives")["directives"] if d["displayName"] == DIRECTIVE), None
    )
    assert directive is not None, message(
        en=f"No directive is named {DIRECTIVE!r} any more. Run `dsoxlab reset` to get it back.",
        fr=f"Plus aucune directive ne s'appelle {DIRECTIVE!r}. Jouez `dsoxlab reset` pour la retrouver.",
    )
    version = directive["techniqueVersion"]
    assert livree is not None, message(
        en=f"{DIRECTIVE!r} uses version {version} of {TECHNIQUE}, and the server lists "
        f"{_versions(serveur)}. Deliver a version above 1.0 through the pipeline, then move the "
        "directive to it.",
        fr=f"{DIRECTIVE!r} emploie la version {version} de {TECHNIQUE}, et le serveur liste "
        f"{_versions(serveur)}. Livrez une version supérieure à 1.0 par le pipeline, puis faites-y "
        "passer la directive.",
    )


# ----------------------------------------------------------------------
# 2. Cette version vient de livraison, par un pipeline réussi.
# ----------------------------------------------------------------------
def test_la_version_vient_du_pipeline(livree, livraison):
    if livree is None:
        pytest.fail(
            message(
                en="Not counted yet: the directive must use a version above 1.0 (check 1).",
                fr="Pas encore compté : la directive doit employer une version supérieure à 1.0 (contrôle 1).",
            )
        )
    _erreur(livraison)
    assert livraison.get("commit"), message(
        en=f"No commit of livraison changes {TECHNIQUE}/technique.yml. Is the branch pushed to the forge?",
        fr=f"Aucun commit de livraison ne modifie {TECHNIQUE}/technique.yml. La branche est-elle poussée "
        "sur la forge ?",
    )
    commit = livraison["commit"][:7]
    assert livraison.get("version_du_commit") == livree, message(
        en=f"The last commit of livraison that changes {TECHNIQUE}/technique.yml ({commit}) carries version "
        f"{livraison.get('version_du_commit')}, while the directive uses {livree}. Before checking, "
        "livraison must carry the version the directive uses.",
        fr=f"Le dernier commit de livraison qui modifie {TECHNIQUE}/technique.yml ({commit}) porte la "
        f"version {livraison.get('version_du_commit')}, alors que la directive emploie la {livree}. "
        "Avant de valider, livraison doit porter la version qu'emploie la directive.",
    )
    assert not livraison.get("erreur_construction"), message(
        en=f"rudderc cannot build {TECHNIQUE} from commit {commit}: {livraison.get('erreur_construction')}",
        fr=f"rudderc ne construit pas {TECHNIQUE} depuis le commit {commit} : "
        f"{livraison.get('erreur_construction')}",
    )
    assert livraison.get("meme_contenu"), message(
        en=f"Version {livree} on the server is not the content of commit {commit}: "
        f"{livraison.get('differences', '')}. A version already delivered is never rewritten: "
        "deliver under the next number. If only identifiers differ, give each parameter and each "
        "item a fixed `id`: without it, every build draws new ones.",
        fr=f"La {livree} du serveur n'est pas le contenu du commit {commit} : "
        f"{livraison.get('differences', '')}. Une version livrée ne se réécrit pas : livrez sous le "
        "numéro suivant. Si seuls des identifiants diffèrent, donnez un `id` fixe à chaque paramètre "
        "et à chaque élément : sans lui, chaque construction en tire de nouveaux.",
    )
    assert livraison.get("pipeline_reussi"), message(
        en=f"No pipeline succeeded on livraison at commit {commit} or after (runs: {livraison.get('runs')}). "
        "A version deposited by hand does not count. If a red pipeline left the version on the server "
        "and the rerun stays red, deliver under the next number.",
        fr=f"Aucun pipeline n'a réussi sur livraison au commit {commit} ou après (runs : "
        f"{livraison.get('runs')}). Une version déposée à la main ne compte pas. Si un pipeline rouge a "
        "laissé la version sur le serveur et que la relance reste rouge, livrez sous le numéro suivant.",
    )


# ----------------------------------------------------------------------
# 3. check et test passent, et le test refuse une technique abîmée.
# ----------------------------------------------------------------------
def test_check_et_test_passent_et_le_test_refuse_une_technique_abimee(livree, livraison):
    _exiger_le_controle_2(livree, livraison)
    assert livraison["check"]["rc"] == 0, message(
        en=f"`rudderc check` fails on livraison: {livraison['check']['sortie']}",
        fr=f"`rudderc check` échoue sur livraison : {livraison['check']['sortie']}",
    )
    assert livraison["test"]["rc"] == 0, message(
        en=f"`rudderc test` fails on livraison: {livraison['test']['sortie']}",
        fr=f"`rudderc test` échoue sur livraison : {livraison['test']['sortie']}",
    )
    abimees = livraison.get("abimees", {})
    passent = sorted(p for p, rc in abimees.items() if rc == 0)
    assert len(abimees) >= 2 and not passent, message(
        en=f"The check replaced ${{parameter}} by another valid value (twice the one of your test) in {TECHNIQUE}: your test still passes "
        f"for {passent or 'every parameter'}. A test must check each value the technique sets.",
        fr=f"Le contrôle a remplacé ${{paramètre}} par une autre valeur valide (le double de celle de votre test) dans {TECHNIQUE} : votre test passe "
        f"encore pour {passent or 'tous les paramètres'}. Un test doit vérifier chaque valeur que la "
        "technique règle.",
    )


# ----------------------------------------------------------------------
# 4. memcached sur web-01 emploie les deux valeurs, web-02 reste intact.
# ----------------------------------------------------------------------
def test_memcached_de_web_01_emploie_les_deux_valeurs(livree, livraison, cible, temoin):
    _exiger_le_controle_2(livree, livraison)
    ligne = ""
    for _ in range(4):
        cible.run("rudder agent update")
        cible.run("rudder agent run")
        ligne = cible.run("ps -o args= -C memcached").stdout.strip()
        if all(f" {a} " in f" {ligne} " for a in ATTENDU):
            break
        time.sleep(5)
    assert all(f" {a} " in f" {ligne} " for a in ATTENDU), message(
        en=f"After a run, memcached on web-01 runs as `{ligne}`, {ATTENDU} expected. Does the directive "
        "give both values?",
        fr=f"Après un run, memcached tourne sur web-01 en `{ligne}`, {ATTENDU} attendu. La directive "
        "donne-t-elle les deux valeurs ?",
    )
    assert not temoin.package("memcached").is_installed, message(
        en="memcached is installed on web-02: only web-01 must receive the technique.",
        fr="memcached est installé sur web-02 : seule web-01 doit recevoir la technique.",
    )


# ----------------------------------------------------------------------
# 5. Seule livraison dépose.
# ----------------------------------------------------------------------
def test_seule_livraison_depose(livree, livraison, serveur, poste, numeros, copie):
    _exiger_le_controle_2(livree, livraison)
    _erreur(copie)
    n1, n2 = numeros[0], numeros[1]
    r = _poste(poste, "branche-puis-main", n1, n2)
    _erreur(r)
    versions = _versions(serveur)
    lieux_en = {"branche": "a test branch", "main": "main"}
    lieux_fr = {"branche": "une branche d'essai", "main": "main"}
    for ou, numero in (("branche", n1), ("main", n2)):
        assert r[ou]["statut"] == "success", message(
            en=f"The check pushed a correct technique in version {numero} on {lieux_en[ou]}: "
            f"the pipeline ends `{r[ou]['statut']}` ({r[ou]['jobs']}). Checks and tests must pass on every branch.",
            fr=f"Le contrôle a poussé une technique juste en version {numero} sur "
            f"{lieux_fr[ou]} : le pipeline finit `{r[ou]['statut']}` "
            f"({r[ou]['jobs']}). La vérification et le test doivent passer sur toutes les branches.",
        )
        assert numero not in versions, message(
            en=f"The check pushed version {numero} on {lieux_en[ou]}: "
            "it reached the server. Only livraison may deposit.",
            fr=f"Le contrôle a poussé la version {numero} sur {lieux_fr[ou]} : "
            "elle est arrivée sur le serveur. Seule livraison peut déposer.",
        )


# ----------------------------------------------------------------------
# 6. Un contenu changé demande un numéro neuf.
# ----------------------------------------------------------------------
def test_un_contenu_change_demande_un_numero_neuf(livree, livraison, serveur, poste, numeros, copie):
    _exiger_le_controle_2(livree, livraison)
    _erreur(copie)
    n3 = numeros[2]
    debut = serveur.run("date +%s").stdout.strip()
    r = _poste(poste, "meme-numero", n3)
    _erreur(r)
    a_ou_non = "a" if r.get("premier_sur_le_serveur") else "n'a pas"
    assert r["premier"]["statut"] == "success" and r.get("premier_sur_le_serveur"), message(
        en=f"The check pushed new content in a new version {n3} on livraison: the pipeline ends "
        f"`{r['premier']['statut']}` ({r['premier']['jobs']}), and the server "
        f"{'has' if r.get('premier_sur_le_serveur') else 'does not have'} this content in {n3}.",
        fr=f"Le contrôle a poussé un contenu neuf en version neuve {n3} sur livraison : le pipeline finit "
        f"`{r['premier']['statut']}` ({r['premier']['jobs']}), et le serveur "
        f"{a_ou_non} ce contenu en {n3}.",
    )
    touches = serveur.run(
        f"git -C {DEPOT_SERVEUR} log --since=@{debut} --format=%h -- techniques/ncf_techniques/{AUTRE}"
    ).stdout.split()
    assert not touches, message(
        en=f"{AUTRE} did not change, yet the pipeline deposited it again (server commits {touches}). "
        "Deposit only what is new.",
        fr=f"{AUTRE} n'a pas changé, et le pipeline l'a quand même redéposée (commits du serveur {touches}). "
        "Ne déposez que ce qui est neuf.",
    )
    assert r["second"]["statut"] != "success", message(
        en=f"The check then pushed other content under the same version {n3}: the pipeline is green. "
        "A changed content under an already delivered number must turn it red.",
        fr=f"Le contrôle a ensuite poussé un autre contenu sous le même numéro {n3} : le pipeline est vert. "
        "Un contenu changé sous un numéro déjà livré doit le faire rougir.",
    )
    assert r.get("serveur_garde_le_premier"), message(
        en=f"After the second push, version {n3} on the server is no longer the first content: the "
        "pipeline rewrote a delivered version.",
        fr=f"Après la seconde poussée, la {n3} du serveur n'est plus le premier contenu : le pipeline a "
        "réécrit une version livrée.",
    )


# ----------------------------------------------------------------------
# 7. Le pipeline rougit quand la version n'est pas arrivée.
# ----------------------------------------------------------------------
def test_le_pipeline_rougit_si_la_version_manque(livree, livraison, serveur, poste, numeros, copie):
    _exiger_le_controle_2(livree, livraison)
    _erreur(copie)
    n4 = numeros[3]
    r = _poste(poste, "lecture-seule", n4)
    _erreur(r)
    assert not r.get("sur_le_serveur"), message(
        en=f"Version {n4} reached the server with a read-only token: the check cannot conclude.",
        fr=f"La {n4} est arrivée sur le serveur avec un jeton en lecture seule : le contrôle ne peut pas conclure.",
    )
    assert r["run"]["statut"] not in ("success", "aucun"), message(
        en=f"The check put a read-only token in the secret and pushed version {n4} on livraison: the "
        f"server refused it, and the pipeline ends `{r['run']['statut']}`. It must be red when the "
        "version did not arrive.",
        fr=f"Le contrôle a mis un jeton en lecture seule dans le secret et poussé la version {n4} sur "
        f"livraison : le serveur l'a refusée, et le pipeline finit `{r['run']['statut']}`. Il doit être "
        "rouge quand la version n'est pas arrivée.",
    )


# ----------------------------------------------------------------------
# 8. Le jeton n'est dans aucun commit.
# ----------------------------------------------------------------------
def test_le_jeton_n_est_dans_aucun_commit(livree, livraison, poste):
    _exiger_le_controle_2(livree, livraison)
    r = _poste(poste, "jeton")
    _erreur(r)
    assert not r["trouve_dans"], message(
        en=f"An API token (the one in ~/.rudder-jeton or the one of the RUDDER_DEPOT secret) appears in the history of {r['trouve_dans']}. "
        "A token belongs in the secret, never in a commit.",
        fr=f"Un jeton d'API (celui de ~/.rudder-jeton ou celui du secret RUDDER_DEPOT) apparaît dans l'historique de {r['trouve_dans']}. "
        "Un jeton se range dans le secret, jamais dans un commit.",
    )
