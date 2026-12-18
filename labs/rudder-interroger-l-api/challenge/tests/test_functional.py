"""test_functional.py : rudder-interroger-l-api

Ces tests lisent l'état réel. Les objets se relisent par l'API du serveur,
avec le jeton système. Le compte en lecture seule se prouve par son jeton
lui-même : il doit lire, puis recevoir un refus qui le nomme quand il tente
d'écrire. Le fichier de web-02.lab se lit après un run forcé, et son absence
sur web-01.lab aussi.

Aucun n'est vrai au départ : aucun compte du lab, aucune propriété role,
aucune règle, aucun fichier sur les agents, aucune réponse, aucun fichier
d'en-tête. Les tests de l'effet et de la conformité exigent d'abord la règle,
sans quoi ils se contenteraient d'une absence.
"""

from __future__ import annotations

import json
import time
import uuid
from typing import Any

import pytest

from conftest import lab_host, message

SERVEUR = "rudder.lab"
POSTE = "web-01.lab"
CIBLE = "web-02.lab"
COMPTE = "lecture-lab"
DOSSIER = "/home/ansible"
ENTETE = f"{DOSSIER}/entete-lecture"
REPONSE = f"{DOSSIER}/conformite.json"
GROUPE = "Serveurs API"
DIRECTIVE = "Configuration API"
REGLE = "Configuration des serveurs API"
FICHIER = "/etc/service-api.conf"
VOULU = "service=api\nport=8080"
API = "https://localhost/rudder/api/24"
# Les appels faits depuis le poste visent le serveur par son nom.
API_DU_POSTE = "https://rudder.lab/rudder/api/24"
JETON = "/var/rudder/run/api-token-header"


@pytest.fixture(scope="module")
def serveur() -> Any:
    return lab_host(SERVEUR)


@pytest.fixture(scope="module")
def cible() -> Any:
    return lab_host(CIBLE)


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


def _id_par_nom(serveur, collection: str, nom: str) -> str | None:
    objets = _api(serveur, f"/{collection}")[collection]
    return next((o["id"] for o in objets if o["displayName"] == nom), None)


def _proprietes(serveur, machine: str) -> dict[str, Any]:
    nodes = _api(serveur, "/nodes?include=minimal,properties")["nodes"]
    node = next((n for n in nodes if n["hostname"] == machine), None)
    assert node is not None, message(
        en=f"{machine} is not an accepted node any more. Run `dsoxlab reset`.",
        fr=f"{machine} n'est plus un node accepté. Jouez `dsoxlab reset`.",
    )
    return {p["name"]: p.get("value") for p in node.get("properties", [])}


def _exiger_la_regle(serveur) -> dict:
    regles = _api(serveur, "/rules")["rules"]
    regle = next((r for r in regles if r["displayName"] == REGLE), None)
    if regle is None:
        pytest.fail(
            message(
                en=f"No rule is named {REGLE!r}. Create it with a PUT on /rules.",
                fr=f"Aucune règle ne s'appelle {REGLE!r}. Créez-la par un PUT sur /rules.",
            )
        )
    return regle


def _jeton_du_fichier(host) -> str:
    fichier = host.file(ENTETE)
    assert fichier.is_file, message(
        en=f"{ENTETE} is missing on {POSTE}. Store the token of {COMPTE} in it, on one line "
        "`X-API-Token: <token>`.",
        fr=f"{ENTETE} manque sur {POSTE}. Rangez-y le jeton de {COMPTE}, sur une ligne "
        "`X-API-Token: <jeton>`.",
    )
    for ligne in fichier.content_string.splitlines():
        nom, _, valeur = ligne.partition(":")
        if nom.strip().lower() == "x-api-token" and valeur.strip():
            return valeur.strip()
    pytest.fail(
        message(
            en=f"{ENTETE} holds no line `X-API-Token: <token>`.",
            fr=f"{ENTETE} ne contient aucune ligne `X-API-Token: <jeton>`.",
        )
    )


# ----------------------------------------------------------------------
# 1. Le compte lecture-lab lit, ne peut pas écrire, et a une date de fin.
# ----------------------------------------------------------------------
def test_le_compte_lit_et_n_ecrit_pas(host, serveur):
    comptes = _api(serveur, "/apiaccounts")["accounts"]
    compte = next((c for c in comptes if c["name"] == COMPTE), None)
    assert compte is not None, message(
        en=f"No API account is named {COMPTE}. Create it in Users & access > API accounts.",
        fr=f"Aucun compte API ne s'appelle {COMPTE}. Créez-le dans Users & access > API accounts.",
    )
    assert compte.get("authorizationType") == "ro", message(
        en=f"{COMPTE} can write ({compte.get('authorizationType')}). Choose Read only: "
        "Full access is preselected in the form.",
        fr=f"{COMPTE} peut écrire ({compte.get('authorizationType')}). Choisissez Read only : "
        "Full access est présélectionné dans le formulaire.",
    )
    assert compte.get("status") == "enabled", message(
        en=f"{COMPTE} is disabled.",
        fr=f"{COMPTE} est désactivé.",
    )
    assert compte.get("expirationPolicy") == "datetime" and compte.get("expirationDate"), message(
        en=f"{COMPTE} has no end date. Give it one: a token without an end stays valid until "
        "someone deletes it.",
        fr=f"{COMPTE} n'a pas de date de fin. Donnez-lui-en une : un jeton sans fin reste "
        "valable jusqu'à ce que quelqu'un le supprime.",
    )
    _jeton_du_fichier(host)
    # Le contrôle lit avec le fichier de l'apprenant, puis tente une écriture
    # sans effet : la suppression d'une règle qui n'existe pas. Un compte qui
    # écrit la verrait réussir ; seul un compte en lecture reçoit 403.
    lecture = host.run(f"curl -k -s -o /dev/null -w '%{{http_code}}' -H @{ENTETE} {API_DU_POSTE}/info")
    assert lecture.stdout.strip() == "200", message(
        en=f"The token of {ENTETE} is refused (HTTP {lecture.stdout.strip()}): it is wrong, "
        "expired or revoked.",
        fr=f"Le jeton de {ENTETE} est refusé (HTTP {lecture.stdout.strip()}) : il est faux, "
        "expiré ou révoqué.",
    )
    ecriture = host.run(f"curl -k -s -X DELETE -H @{ENTETE} {API_DU_POSTE}/rules/{uuid.uuid4()}")
    assert f"User '{COMPTE}' is not allowed" in ecriture.stdout, message(
        en=f"With the token of {ENTETE}, a write is not refused for {COMPTE}. The file must hold "
        f"the token of {COMPTE}, and of no other account.",
        fr=f"Avec le jeton de {ENTETE}, une écriture n'est pas refusée au nom de {COMPTE}. Le "
        f"fichier doit contenir le jeton de {COMPTE}, et d'aucun autre compte.",
    )


# ----------------------------------------------------------------------
# 2. web-02.lab porte role=api et garde site=lyon.
# ----------------------------------------------------------------------
def test_la_propriete_est_posee_sans_effacer_les_autres(serveur):
    proprietes = _proprietes(serveur, CIBLE)
    assert proprietes.get("role") == "api", message(
        en=f"{CIBLE} does not carry role=api (found: {proprietes.get('role')!r}). Send a POST on "
        "/nodes/<id> with only this property.",
        fr=f"{CIBLE} ne porte pas role=api (trouvé : {proprietes.get('role')!r}). Envoyez un POST "
        "sur /nodes/<identifiant> avec cette seule propriété.",
    )
    assert proprietes.get("site") == "lyon", message(
        en=f"site=lyon disappeared from {CIBLE}. Send only the property to set: the others stay.",
        fr=f"site=lyon a disparu de {CIBLE}. N'envoyez que la propriété à poser : les autres restent.",
    )
    autre = _proprietes(serveur, POSTE)
    assert autre.get("role") != "api", message(
        en=f"{POSTE} also carries role=api: only {CIBLE} must receive it.",
        fr=f"{POSTE} porte aussi role=api : seule {CIBLE} doit la recevoir.",
    )


# ----------------------------------------------------------------------
# 3. La règle relie la directive au groupe.
# ----------------------------------------------------------------------
def test_la_regle_relie_la_directive_au_groupe(serveur):
    regle = _exiger_la_regle(serveur)
    directive = _id_par_nom(serveur, "directives", DIRECTIVE)
    groupe = _id_par_nom(serveur, "groups", GROUPE)
    assert regle.get("enabled"), message(
        en=f"The rule {REGLE!r} is disabled.",
        fr=f"La règle {REGLE!r} est désactivée.",
    )
    assert regle.get("directives") == [directive], message(
        en=f"The rule {REGLE!r} must hold the directive {DIRECTIVE!r}, and only it.",
        fr=f"La règle {REGLE!r} doit contenir la directive {DIRECTIVE!r}, et elle seule.",
    )
    cibles = regle.get("targets") or []
    inclus = [c for t in cibles if isinstance(t, dict) for c in t.get("include", {}).get("or", [])]
    inclus += [t for t in cibles if isinstance(t, str)]
    assert inclus == [f"group:{groupe}"], message(
        en=f"The rule {REGLE!r} must target the group {GROUPE!r}, and only it (found: {inclus}).",
        fr=f"La règle {REGLE!r} doit viser le groupe {GROUPE!r}, et lui seul (trouvé : {inclus}).",
    )


# ----------------------------------------------------------------------
# 4. Après un run, le fichier est sur web-02.lab, et pas sur web-01.lab.
# ----------------------------------------------------------------------
def _apres_un_run(machine, test) -> str:
    contenu = ""
    for _ in range(6):
        machine.run("rudder agent update")
        machine.run("rudder agent run")
        contenu = machine.run(f"cat {FICHIER} 2> /dev/null").stdout.strip()
        if test(contenu):
            break
    return contenu


def test_le_fichier_est_sur_web_02_seulement(host, serveur, cible):
    _exiger_la_regle(serveur)
    contenu = _apres_un_run(cible, lambda c: c == VOULU)
    assert contenu == VOULU, message(
        en=f"{FICHIER} on {CIBLE} is not right after six runs. Is {CIBLE} in the group {GROUPE!r}? "
        f"Content found:\n{contenu}",
        fr=f"{FICHIER} n'est pas juste sur {CIBLE} après six runs. {CIBLE} est-elle dans le groupe "
        f"{GROUPE!r} ? Contenu trouvé :\n{contenu}",
    )
    host.run("rudder agent update")
    host.run("rudder agent run")
    assert not host.file(FICHIER).exists, message(
        en=f"{FICHIER} also exists on {POSTE}: the rule reaches a machine without role=api.",
        fr=f"{FICHIER} existe aussi sur {POSTE} : la règle atteint une machine sans role=api.",
    )


# ----------------------------------------------------------------------
# 5. La réponse enregistrée porte la conformité de cette règle.
# ----------------------------------------------------------------------
def test_la_reponse_porte_la_conformite_de_la_regle(host, serveur):
    regle = _exiger_la_regle(serveur)
    fichier = host.file(REPONSE)
    assert fichier.is_file, message(
        en=f"{REPONSE} is missing on {POSTE}. Save the answer of /rules/<id>/compliance in it.",
        fr=f"{REPONSE} manque sur {POSTE}. Enregistrez-y la réponse de /rules/<identifiant>/compliance.",
    )
    try:
        reponse = json.loads(fichier.content_string)
    except ValueError:
        pytest.fail(
            message(
                en=f"{REPONSE} is not JSON. Save the answer of the API as it is, with `curl -o`.",
                fr=f"{REPONSE} n'est pas du JSON. Enregistrez la réponse de l'API telle quelle, avec `curl -o`.",
            )
        )
    assert reponse.get("result") == "success", message(
        en=f"{REPONSE} holds an error answer: {reponse.get('errorDetails', reponse.get('result'))}",
        fr=f"{REPONSE} contient une réponse en erreur : {reponse.get('errorDetails', reponse.get('result'))}",
    )
    regles = (reponse.get("data") or {}).get("rules") or [{}]
    assert regles[0].get("id") == regle["id"], message(
        en=f"{REPONSE} gives the compliance of another rule ({regles[0].get('id')!r}), not of {REGLE!r}.",
        fr=f"{REPONSE} donne la conformité d'une autre règle ({regles[0].get('id')!r}), pas de {REGLE!r}.",
    )
    assert "compliance" in regles[0], message(
        en=f"{REPONSE} holds the rule but no compliance. Use the address /rules/<id>/compliance.",
        fr=f"{REPONSE} contient la règle mais aucune conformité. Prenez l'adresse /rules/<identifiant>/compliance.",
    )


# ----------------------------------------------------------------------
# 6. Le jeton est dans un fichier 0600, et dans aucun historique.
# ----------------------------------------------------------------------
def test_le_jeton_est_range_hors_de_l_historique(host):
    jeton = _jeton_du_fichier(host)
    fichier = host.file(ENTETE)
    assert fichier.mode == 0o600, message(
        en=f"{ENTETE} is in {oct(fichier.mode)[2:]}: other accounts can read it. Create it with "
        "`install -m 600 /dev/null entete-lecture`.",
        fr=f"{ENTETE} est en {oct(fichier.mode)[2:]} : d'autres comptes peuvent le lire. Créez-le avec "
        "`install -m 600 /dev/null entete-lecture`.",
    )
    traces = [
        chemin
        for chemin in (f"{DOSSIER}/.bash_history", "/root/.bash_history")
        if host.file(chemin).is_file and jeton in host.file(chemin).content_string
    ]
    assert not traces, message(
        en=f"The token is written in {', '.join(traces)}. Revoke it (create a new token for "
        f"{COMPTE}), then paste the new one with vi, never in the terminal.",
        fr=f"Le jeton est écrit dans {', '.join(traces)}. Révoquez-le (refaites le jeton de "
        f"{COMPTE}), puis collez le nouveau avec vi, jamais dans le terminal.",
    )
