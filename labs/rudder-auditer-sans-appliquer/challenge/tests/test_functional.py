"""test_functional.py : rudder-auditer-sans-appliquer

Ces tests lisent l'état réel : le fichier sur chaque agent, la ligne du run qui
porte la lettre A ou E, et l'écart que le serveur a reçu. Le réglage choisi par
l'apprenant n'est jamais lu : l'API rend la valeur réglée, pas le mode appliqué.
Seule exception, le mode de la directive, que l'énoncé demande de garder en
Enforce : sans lui, les réglages ne se contredisent pas.

Aucun n'est vrai au départ. Le fichier de web-02.lab est intact sur un lab
neuf : le premier test exige donc d'abord que l'agent le vérifie.
"""

from __future__ import annotations

import json
import re
import time
from typing import Any

import pytest

from conftest import lab_host, message

CORRIGEE = "web-01.lab"
PROTEGEE = "web-02.lab"
FICHIER = "/etc/logrotate.d/portail"
DIRECTIVE = "rotation portail"
REGLE = "Journaux du portail"
API = "https://localhost/rudder/api/latest"
JETON = "/var/rudder/run/api-token-header"


def _rotation(jours: int) -> str:
    return f"/var/log/portail/*.log {{\n    daily\n    rotate {jours}\n    missingok\n}}"


DEPART = _rotation(90)
VOULU = _rotation(30)
RETOUCHE = _rotation(3)


@pytest.fixture(scope="module")
def corrigee() -> Any:
    return lab_host(CORRIGEE)


@pytest.fixture(scope="module")
def protegee() -> Any:
    return lab_host(PROTEGEE)


def _run(machine) -> tuple[str, str] | None:
    """Fait un run et rend (lettre, état) pour le fichier, ou None sans ligne."""
    machine.run("rudder agent update")
    sortie = re.sub(r"\x1b\[[0-9;]*m", "", machine.run("rudder agent run").stdout)
    for ligne in sortie.splitlines():
        trouve = re.match(r"^([AE])\|\s+(\S+)\s+checkGenericFileContent\s+File\s", ligne)
        if trouve and FICHIER in ligne:
            return trouve.group(1), trouve.group(2)
    return None


@pytest.fixture(scope="module")
def lignes(corrigee, protegee) -> dict[str, tuple[str, str] | None]:
    """La ligne du fichier dans un run forcé, sur chaque agent."""
    return {CORRIGEE: _run(corrigee), PROTEGEE: _run(protegee)}


def _contenu(machine) -> str:
    return machine.run(f"cat {FICHIER}").stdout.strip()


def _api(host, chemin: str) -> dict:
    res = host.run(f"curl -k -s -H @{JETON} '{API}{chemin}'")
    assert res.rc == 0 and res.stdout.strip(), message(
        en=f"The Rudder API does not answer on {chemin}. Is rudder-jetty running on rudder.lab?",
        fr=f"L'API de Rudder ne répond pas sur {chemin}. rudder-jetty tourne-t-il sur rudder.lab ?",
    )
    return json.loads(res.stdout)["data"]


def _fourni(host, famille: str, nom: str) -> dict:
    """La règle ou la directive fournie par le lab."""
    objet = next((o for o in _api(host, f"/{famille}")[famille] if o["displayName"] == nom), None)
    assert objet, message(
        en=f"{nom!r}, provided by the lab, is gone. Start again with `dsoxlab reset`.",
        fr=f"{nom!r}, fournie par le lab, a disparu. Repartez avec `dsoxlab reset`.",
    )
    return objet


def _exiger_la_ligne(lignes, nom: str) -> tuple[str, str]:
    ligne = lignes[nom]
    assert ligne, message(
        en=f"The run on {nom} says nothing about {FICHIER}: this machine does not check it. "
        f"Run `sudo rudder agent run` there. Is the rule {REGLE!r} enabled, and does the run go to its end?",
        fr=f"Le run de {nom} ne dit rien de {FICHIER} : cette machine ne le vérifie pas. "
        f"Lancez-y `sudo rudder agent run`. La règle {REGLE!r} est-elle active, et le run va-t-il au bout ?",
    )
    return ligne


# ----------------------------------------------------------------------
# 1. web-02.lab : vérifiée, et intacte. L'ordre compte, voir l'en-tête.
# ----------------------------------------------------------------------
def test_web_02_est_verifiee_sans_etre_modifiee(protegee, lignes):
    _exiger_la_ligne(lignes, PROTEGEE)
    contenu = _contenu(protegee)
    assert contenu == DEPART, message(
        en=f"{FICHIER} has changed on {PROTEGEE}. It had to keep its 90 days. Rudder does not give "
        f"the old content back: `dsoxlab reset` restores the starting point. Content found:\n{contenu}",
        fr=f"{FICHIER} a changé sur {PROTEGEE}. Il devait garder ses 90 jours. Rudder ne rend pas "
        f"l'ancien contenu : `dsoxlab reset` remet le point de départ. Contenu trouvé :\n{contenu}",
    )


# ----------------------------------------------------------------------
# 2. L'écart de web-02.lab est arrivé au serveur.
# ----------------------------------------------------------------------
def _etat_sur_le_serveur(host, regle: str) -> str | None:
    """L'état du fichier de web-02.lab dans la conformité de la règle."""
    vue = _api(host, f"/compliance/rules/{regle}?level=10")["rules"][0]
    for directive in vue.get("directives", []):
        if directive["name"] != DIRECTIVE:
            continue
        for composant in directive.get("components", []):
            for node in composant.get("nodes", []):
                if composant["name"] == "File" and node["name"] == PROTEGEE:
                    return next(
                        (r["status"] for v in node.get("values", []) for r in v.get("reports", [])), None
                    )
    return None


def test_l_ecart_de_web_02_remonte_au_serveur(host, lignes):
    regle = _fourni(host, "rules", REGLE)
    _exiger_la_ligne(lignes, PROTEGEE)
    etat = None
    for _ in range(15):
        etat = _etat_sur_le_serveur(host, regle["id"])
        if etat == "auditNonCompliant":
            break
        time.sleep(2)
    assert etat == "auditNonCompliant", message(
        en=f"The server must show {FICHIER} as non-compliant on {PROTEGEE}, checked in Audit. State received: {etat}.",
        fr=f"Le serveur doit montrer {FICHIER} non conforme sur {PROTEGEE}, vérifié en Audit. État reçu : {etat}.",
    )


# ----------------------------------------------------------------------
# 3. web-01.lab : corrigée, et corrigée de nouveau après une retouche.
# ----------------------------------------------------------------------
def test_web_01_est_corrigee_et_le_reste(corrigee, lignes):
    _exiger_la_ligne(lignes, CORRIGEE)
    contenu = _contenu(corrigee)
    assert contenu == VOULU, message(
        en=f"On {CORRIGEE}, {FICHIER} must keep 30 days. Content found:\n{contenu}",
        fr=f"Sur {CORRIGEE}, {FICHIER} doit garder 30 jours. Contenu trouvé :\n{contenu}",
    )
    corrigee.run(f"sed -i 's/rotate 30/rotate 3/' {FICHIER}")
    assert _contenu(corrigee) == RETOUCHE, message(
        en=f"The test could not edit {FICHIER} on {CORRIGEE}. Run the check again.",
        fr=f"Le test n'a pas réussi à modifier {FICHIER} sur {CORRIGEE}. Relancez la correction.",
    )
    ligne = _run(corrigee)
    contenu = _contenu(corrigee)
    assert contenu == VOULU, message(
        en=f"The test edited {FICHIER} on {CORRIGEE}, and the next run left the change in place "
        f"(line of the run: {ligne}). Content found:\n{contenu}",
        fr=f"Le test a modifié {FICHIER} sur {CORRIGEE}, et le run suivant a laissé la modification "
        f"(ligne du run : {ligne}). Contenu trouvé :\n{contenu}",
    )


# ----------------------------------------------------------------------
# 4. Les réglages se contredisent : la lettre du run dit qui l'emporte.
# ----------------------------------------------------------------------
def test_le_mode_applique_differe_selon_la_machine(host, lignes):
    directive = _fourni(host, "directives", DIRECTIVE)
    assert directive.get("policyMode") == "enforce", message(
        en=f"The directive {DIRECTIVE!r} must stay in Enforce: other servers will use it. "
        f"Mode found: {directive.get('policyMode')}. Protect {PROTEGEE} in another way.",
        fr=f"La directive {DIRECTIVE!r} doit rester en Enforce : d'autres serveurs vont s'en servir. "
        f"Mode trouvé : {directive.get('policyMode')}. Protégez {PROTEGEE} autrement.",
    )
    lettres = {nom: _exiger_la_ligne(lignes, nom)[0] for nom in (CORRIGEE, PROTEGEE)}
    assert lettres == {CORRIGEE: "E", PROTEGEE: "A"}, message(
        en=f"The letter at the start of the line must be E on {CORRIGEE} and A on {PROTEGEE}. Found: {lettres}.",
        fr=f"La lettre en début de ligne doit être E sur {CORRIGEE} et A sur {PROTEGEE}. Trouvé : {lettres}.",
    )
