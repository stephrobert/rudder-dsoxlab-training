"""test_functional.py : rudder-diagnostiquer-une-non-conformite

Ces tests lisent l'état réel : la directive et la règle par l'API, le paquet sur
chaque agent, la ligne du run forcé, et le rapport que le serveur a reçu.

Tous exigent d'abord la trace de ~/challenge.sh : avant lui, la directive est
juste et les agents rendent compte, plusieurs tests réussiraient donc sans
travail. Un seul run est forcé sur chaque agent, avant tous les tests : leur
résultat ne dépend pas de leur ordre.
"""

from __future__ import annotations

import json
import re
import time
from typing import Any

import pytest

from conftest import lab_host, message

REPAREE = "web-01.lab"
AUTRE = "web-02.lab"
PAQUET = "pv"
REGLE = "Outils du portail"
DIRECTIVE = "outil portail"
TRACE = "/var/lib/rudder-lab/challenge-non-conformite"
API = "https://localhost/rudder/api/latest"
JETON = "/var/rudder/run/api-token-header"
MANQUANTS = ("applying", "noReport", "error")


@pytest.fixture(scope="module")
def trace(host) -> dict[str, Any] | None:
    """Ce que ~/challenge.sh a noté, ou None s'il n'a pas été lancé jusqu'au bout."""
    res = host.run(f"cat {TRACE}")
    return json.loads(res.stdout) if res.rc == 0 and res.stdout.strip() else None


def _exiger_la_trace(trace: dict[str, Any] | None) -> dict[str, Any]:
    assert trace, message(
        en="The challenge has not started. On rudder.lab, run `~/challenge.sh` and wait for its last message.",
        fr="Le challenge n'a pas commencé. Sur rudder.lab, lancez `~/challenge.sh` et attendez son dernier message.",
    )
    return trace


def _api(host, chemin: str) -> dict:
    res = host.run(f"curl -k -s -H @{JETON} '{API}{chemin}'")
    assert res.rc == 0 and res.stdout.strip(), message(
        en=f"The Rudder API does not answer on {chemin}. Is rudder-jetty running on rudder.lab?",
        fr=f"L'API de Rudder ne répond pas sur {chemin}. rudder-jetty tourne-t-il sur rudder.lab ?",
    )
    return json.loads(res.stdout).get("data") or {}


def _objet(host, famille: str, identifiant: str) -> dict | None:
    """L'objet d'origine, retrouvé par son identifiant et non par son nom."""
    return next((o for o in _api(host, f"/{famille}")[famille] if o["id"] == identifiant), None)


# ----------------------------------------------------------------------
# Le run forcé, une seule fois par machine
# ----------------------------------------------------------------------
@pytest.fixture(scope="module")
def runs(host, trace) -> dict[str, dict[str, Any]]:
    """La sortie d'un run forcé sur chaque agent, et l'heure du serveur avant lui."""
    if not trace:
        return {}
    resultat = {}
    for nom in (REPAREE, AUTRE):
        machine = lab_host(nom)
        avant = int(host.run("date +%s").stdout.strip())
        machine.run("rudder agent update")
        res = machine.run("rudder agent run")
        resultat[nom] = {
            "machine": machine,
            "avant": avant,
            "sortie": re.sub(r"\x1b\[[0-9;]*m", "", res.stdout + res.stderr),
        }
    return resultat


def _ligne_du_paquet(run: dict[str, Any]) -> tuple[str, str] | None:
    """(lettre, état) de la ligne Package dont la clé est le paquet voulu."""
    for ligne in run["sortie"].splitlines():
        trouve = re.match(rf"^([AE])\|\s+(\S+)\s+packageManagement\s+Package\s+{PAQUET}\s", ligne)
        if trouve:
            return trouve.group(1), trouve.group(2)
    return None


# ----------------------------------------------------------------------
# 1. La directive d'origine demande le bon paquet
# ----------------------------------------------------------------------
def _valeurs(section: dict) -> dict[str, str]:
    valeurs = {v["var"]["name"]: v["var"]["value"] for v in section.get("vars", [])}
    for sous in section.get("sections", []):
        valeurs.update(_valeurs(sous["section"]))
    return valeurs


def _exiger_la_directive(host, trace) -> None:
    directive = _objet(host, "directives", trace["directive"])
    assert directive, message(
        en=f"The directive {DIRECTIVE!r} provided by the lab is gone. Fix it instead of replacing it: "
        "`dsoxlab reset` brings it back.",
        fr=f"La directive {DIRECTIVE!r} fournie par le lab a disparu. Il faut la corriger, pas la remplacer : "
        "`dsoxlab reset` la remet.",
    )
    valeurs = _valeurs(directive["parameters"]["section"])
    demande = (valeurs.get("PACKAGE_LIST", "").split(), valeurs.get("PACKAGE_STATE"))
    assert demande == ([PAQUET], "present"), message(
        en=f"The directive {DIRECTIVE!r} does not ask for the package the team needs. Read the run of an agent, "
        "above its table, to see what went wrong.",
        fr=f"La directive {DIRECTIVE!r} ne demande pas le paquet dont l'équipe a besoin. Lisez le run d'un agent, "
        "au-dessus de son tableau, pour voir ce qui a échoué.",
    )


def test_la_directive_demande_le_bon_paquet(host, trace):
    _exiger_la_directive(host, _exiger_la_trace(trace))


# ----------------------------------------------------------------------
# 2 et 3. Le paquet est installé, par cette directive
# ----------------------------------------------------------------------
def _etat_sur_le_serveur(host, trace, nom: str) -> str | None:
    """L'état du paquet sur cette machine, pour la directive d'origine."""
    regles = _api(host, f"/compliance/rules/{trace['regle']}?level=10").get("rules") or [{}]
    for directive in regles[0].get("directives", []):
        if directive["id"] != trace["directive"]:
            continue
        for composant in directive.get("components", []):
            for node in composant.get("nodes", []):
                if composant["name"] == "Package" and node["name"] == nom:
                    return next((r["status"] for v in node.get("values", []) for r in v.get("reports", [])), None)
    return None


def _exiger_le_paquet(host, trace, runs, nom: str) -> None:
    trace = _exiger_la_trace(trace)
    etat = runs[nom]["machine"].run(f"dpkg-query -W -f '${{db:Status-Status}}' {PAQUET}").stdout.strip()
    assert etat == "installed", message(
        en=f"The package {PAQUET} is not installed on {nom}. Run `sudo rudder agent run` there and read its messages.",
        fr=f"Le paquet {PAQUET} n'est pas installé sur {nom}. Lancez-y `sudo rudder agent run` et lisez ses messages.",
    )
    vu = None
    for _ in range(15):
        vu = _etat_sur_le_serveur(host, trace, nom)
        if vu in ("successAlreadyOK", "successRepaired"):
            break
        time.sleep(2)
    assert vu in ("successAlreadyOK", "successRepaired"), message(
        en=f"On {nom}, {PAQUET} is there, but the server does not see the directive {DIRECTIVE!r} install it. "
        f"State received: {vu}. The package must come from Rudder, through the rule {REGLE!r}.",
        fr=f"Sur {nom}, {PAQUET} est là, mais le serveur ne voit pas la directive {DIRECTIVE!r} l'installer. "
        f"État reçu : {vu}. Le paquet doit venir de Rudder, par la règle {REGLE!r}.",
    )


def test_le_paquet_est_installe_sur_web_01(host, trace, runs):
    _exiger_le_paquet(host, trace, runs, REPAREE)


def test_le_paquet_est_installe_sur_web_02(host, trace, runs):
    _exiger_le_paquet(host, trace, runs, AUTRE)


# ----------------------------------------------------------------------
# 4. Les deux machines rendent compte au serveur
# ----------------------------------------------------------------------
def _dernier_run(host, nom: str) -> int:
    """L'heure du dernier rapport reçu de cette machine, en secondes, ou 0."""
    for node in _api(host, "/nodes?include=full").get("nodes", []):
        if node["hostname"] == nom and node.get("lastRunDate"):
            res = host.run(f"date -d '{node['lastRunDate']}' +%s")
            return int(res.stdout.strip()) if res.rc == 0 else 0
    return 0


def test_les_deux_machines_rendent_compte(host, trace, runs):
    trace = _exiger_la_trace(trace)
    run = runs[REPAREE]
    adresse = run["machine"].run("cat /opt/rudder/etc/policy_server.dat").stdout.strip()
    assert adresse in (trace["serveur"], "rudder.lab"), message(
        en="One of the two agents does not report to the Rudder server any more. Which machine is it, and "
        "which server does its agent talk to? `sudo rudder agent info` tells you.",
        fr="Un des deux agents ne rend plus compte au serveur Rudder. Quelle machine est-ce, et à quel serveur "
        "son agent parle-t-il ? `sudo rudder agent info` le dit.",
    )
    for nom in (REPAREE, AUTRE):
        sortie = runs[nom]["sortie"]
        assert not re.search(r"^\S+\s+error\s+Common\s+Update\s", sortie, re.M), message(
            en=f"On {nom}, the line Update of the run is still in error. If you have just repaired the agent, wait "
            "about five minutes, or run `sudo rudder agent reset`, then check again.",
            fr=f"Sur {nom}, la ligne Update du run est encore en erreur. Si vous venez de réparer l'agent, attendez "
            "environ cinq minutes, ou lancez `sudo rudder agent reset`, puis relancez la correction.",
        )
        assert "Reports sent" in sortie, message(
            en=f"The run on {nom} did not send its report. Run `sudo rudder agent run` there and read the last lines.",
            fr=f"Le run de {nom} n'a pas envoyé son rapport. Lancez-y `sudo rudder agent run` et lisez la fin.",
        )
        for _ in range(15):
            recu = _dernier_run(host, nom)
            if recu >= runs[nom]["avant"] - 2:
                break
            time.sleep(2)
        assert recu >= runs[nom]["avant"] - 2, message(
            en=f"The server has not received the report that {nom} has just sent.",
            fr=f"Le serveur n'a pas reçu le rapport que {nom} vient d'envoyer.",
        )


# ----------------------------------------------------------------------
# 5. La règle est à 100 %, avec de vrais rapports
# ----------------------------------------------------------------------
def test_la_regle_est_a_cent_pour_cent(host, trace, runs):
    trace = _exiger_la_trace(trace)
    vue: dict = {}
    for _ in range(15):
        vue = (_api(host, f"/compliance/rules/{trace['regle']}?level=10").get("rules") or [{}])[0]
        details = vue.get("complianceDetails", {})
        if vue.get("compliance") == 100.0 and not any(details.get(m) for m in MANQUANTS):
            return
        time.sleep(2)
    pytest.fail(message(
        en=f"The rule {REGLE!r} is not at 100%. Found: {vue.get('compliance')}, {vue.get('complianceDetails')}.",
        fr=f"La règle {REGLE!r} n'est pas à 100 %. Trouvé : {vue.get('compliance')}, {vue.get('complianceDetails')}.",
    ))


# ----------------------------------------------------------------------
# 6. Rien n'est retiré
# ----------------------------------------------------------------------
def _machines_visees(host, trace) -> set[str]:
    vue = (_api(host, f"/compliance/rules/{trace['regle']}?level=10&compute=byNode").get("rules") or [{}])[0]
    noms = {node["name"] for node in vue.get("nodes", [])}
    for directive in vue.get("directives", []):
        for composant in directive.get("components", []):
            noms |= {node["name"] for node in composant.get("nodes", [])}
    return noms


def test_rien_n_est_retire_de_la_regle(host, trace, runs):
    trace = _exiger_la_trace(trace)
    _exiger_la_directive(host, trace)
    regle = _objet(host, "rules", trace["regle"])
    assert regle and regle.get("enabled"), message(
        en=f"The rule {REGLE!r} must stay in place and enabled.",
        fr=f"La règle {REGLE!r} doit rester en place et active.",
    )
    assert set(trace["directives"]) <= set(regle["directives"]), message(
        en=f"The rule {REGLE!r} must keep its three directives.",
        fr=f"La règle {REGLE!r} doit garder ses trois directives.",
    )
    inactives = [
        d["displayName"] for d in _api(host, "/directives")["directives"]
        if d["id"] in trace["directives"] and not d.get("enabled", True)
    ]
    assert not inactives, message(
        en=f"These directives are disabled, they must stay enabled: {inactives}.",
        fr=f"Ces directives sont désactivées, elles doivent rester actives : {inactives}.",
    )
    visees = _machines_visees(host, trace)
    assert {REPAREE, AUTRE} <= visees, message(
        en=f"The rule {REGLE!r} must still apply to {REPAREE} and {AUTRE}. Machines found: {sorted(visees)}.",
        fr=f"La règle {REGLE!r} doit toujours viser {REPAREE} et {AUTRE}. Machines trouvées : {sorted(visees)}.",
    )


# ----------------------------------------------------------------------
# 7. Rien n'est contourné : Rudder corrige, il ne fait pas que vérifier
# ----------------------------------------------------------------------
def test_rudder_corrige_toujours_les_deux_machines(host, trace, runs):
    _exiger_la_directive(host, _exiger_la_trace(trace))
    lignes = {nom: _ligne_du_paquet(runs[nom]) for nom in (REPAREE, AUTRE)}
    lettres = {nom: ligne[0] if ligne else None for nom, ligne in lignes.items()}
    assert lettres == {REPAREE: "E", AUTRE: "E"}, message(
        en=f"On both machines, the line of {PAQUET} in the run must start with E. Found: {lettres}. "
        "A means that Rudder only checks; None means that the run does not mention the package.",
        fr=f"Sur les deux machines, la ligne de {PAQUET} dans le run doit commencer par E. Trouvé : {lettres}. "
        "A veut dire que Rudder vérifie seulement ; None, que le run ne parle pas du paquet.",
    )
