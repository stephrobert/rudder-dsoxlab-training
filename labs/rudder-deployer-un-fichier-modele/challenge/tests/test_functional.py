"""test_functional.py : rudder-deployer-un-fichier-modele

Ces tests lisent l'état réel : le fichier sur les trois machines, l'en-tête que
nginx envoie, et ce que l'API du serveur dit de la règle. La technique choisie
est libre : ils cherchent la directive par le chemin du fichier.

Un fichier juste ne prouve pas que le service l'a lu : deux tests interrogent
donc nginx. Deux autres défont le travail : le fichier est modifié à la main,
nginx relancé avec la mauvaise valeur, et c'est un run de l'agent qui doit tout
remettre.

Aucun n'est vrai au départ. L'absence sur rudder.lab serait vraie sur un lab
neuf : ce test exige donc d'abord le fichier sur les agents.
"""

from __future__ import annotations

import json
import re
import time
from typing import Any

import pytest

from conftest import lab_host, message

AGENTS = {"web-01.lab": "paris", "web-02.lab": "lyon"}
TEMOIN = "web-01.lab"
FICHIER = "/etc/nginx/conf.d/datacenter.conf"
ENTETE = "X-Datacenter"
API = "https://localhost/rudder/api/latest"
JETON = "/var/rudder/run/api-token-header"
GROUPE = "Serveurs nginx"
RETOUCHE = "retouche"


@pytest.fixture(scope="module")
def agents() -> dict[str, Any]:
    return {nom: lab_host(nom) for nom in AGENTS}


@pytest.fixture(scope="module")
def runs_forces(agents) -> None:
    for machine in agents.values():
        machine.run("rudder agent run")
        machine.run("rudder agent run")


def _api(host, chemin: str) -> dict:
    res = host.run(f"curl -k -s -H @{JETON} '{API}{chemin}'")
    assert res.rc == 0 and res.stdout.strip(), message(
        en=f"The Rudder API does not answer on {chemin}. Is rudder-jetty running on rudder.lab?",
        fr=f"L'API de Rudder ne répond pas sur {chemin}. rudder-jetty tourne-t-il sur rudder.lab ?",
    )
    return json.loads(res.stdout)["data"]


def _regle_du_fichier(host) -> dict:
    """La règle active qui écrit le fichier sur le groupe, par une seule directive."""
    directives = {
        d["id"]
        for d in _api(host, "/directives")["directives"]
        if FICHIER in json.dumps(d["parameters"])
    }
    assert directives, message(
        en=f"No directive writes {FICHIER}.",
        fr=f"Aucune directive n'écrit {FICHIER}.",
    )
    groupe = next(
        (g for g in _api(host, "/groups")["groups"] if g["displayName"] == GROUPE), None
    )
    assert groupe, message(
        en=f"The group {GROUPE!r} provided by the lab is gone. Start again with `dsoxlab reset`.",
        fr=f"Le groupe {GROUPE!r} fourni par le lab a disparu. Repartez avec `dsoxlab reset`.",
    )
    regles = [
        r
        for r in _api(host, "/rules")["rules"]
        if r.get("enabled") and directives & set(r.get("directives", []))
    ]
    visent = [r for r in regles if f"group:{groupe['id']}" in json.dumps(r.get("targets", []))]
    assert visent, message(
        en=f"No enabled rule applies the directive of {FICHIER} to the group {GROUPE!r}.",
        fr=f"Aucune règle activée n'applique la directive de {FICHIER} au groupe {GROUPE!r}.",
    )
    actives = set().union(*(directives & set(r["directives"]) for r in regles))
    assert len(actives) == 1, message(
        en=f"{len(actives)} directives write {FICHIER}: only one must remain in your rules.",
        fr=f"{len(actives)} directives écrivent {FICHIER} : une seule doit rester dans vos règles.",
    )
    return visent[0]


def _contenu(machine) -> str | None:
    res = machine.run(f"cat {FICHIER}")
    return res.stdout if res.rc == 0 else None


def _annonce(machine) -> str:
    """La valeur de l'en-tête dans la réponse de nginx, vide s'il n'y est pas."""
    reponse = machine.run("curl -sI --max-time 5 http://localhost").stdout
    trouve = re.search(rf"^{ENTETE}:\s*(.*?)\s*$", reponse, re.I | re.M)
    return trouve.group(1) if trouve else ""


def _attendre_l_annonce(machine, valeur: str) -> str:
    """Laisse quelques secondes à nginx : `reload` rend la main avant la fin."""
    for _ in range(10):
        if _annonce(machine) == valeur:
            break
        time.sleep(1)
    return _annonce(machine)


def _verifier_les_fichiers(agents) -> None:
    for nom, valeur in AGENTS.items():
        contenu = _contenu(agents[nom])
        assert contenu is not None, message(
            en=f"{FICHIER} does not exist on {nom}, even after two forced runs. "
            "Read a run there, and the Status menu of the interface.",
            fr=f"{FICHIER} n'existe pas sur {nom}, même après deux runs forcés. "
            "Lisez un run sur cette machine, et le menu Status de l'interface.",
        )
        assert re.search(rf'^\s*add_header\s+{ENTETE}\s+"?{valeur}"?(\s+always)?\s*;', contenu, re.M), message(
            en=f"On {nom}, {FICHIER} must announce {valeur!r}. Content found:\n{contenu}",
            fr=f"Sur {nom}, {FICHIER} doit annoncer {valeur!r}. Contenu trouvé :\n{contenu}",
        )


# ----------------------------------------------------------------------
# 1. Le fichier, avec une valeur différente sur chaque agent.
# ----------------------------------------------------------------------
def test_chaque_agent_a_le_fichier_avec_sa_valeur(host, agents, runs_forces):
    _regle_du_fichier(host)
    _verifier_les_fichiers(agents)


# ----------------------------------------------------------------------
# 2. Le service lui-même, pas seulement son fichier.
# ----------------------------------------------------------------------
def test_nginx_annonce_la_valeur_de_sa_machine(host, agents, runs_forces):
    _regle_du_fichier(host)
    for nom, valeur in AGENTS.items():
        trouve = _annonce(agents[nom])
        assert trouve == valeur, message(
            en=f"On {nom}, nginx must send {ENTETE}: {valeur}. Found: {trouve!r}. "
            "Has nginx read its configuration again since the file changed?",
            fr=f"Sur {nom}, nginx doit envoyer {ENTETE}: {valeur}. Trouvé : {trouve!r}. "
            "nginx a-t-il relu sa configuration depuis que le fichier a changé ?",
        )


@pytest.fixture(scope="module")
def apres_retouche(host, agents, runs_forces) -> dict[str, Any]:
    """Modifie le fichier d'un agent, relance nginx dessus, puis fait un seul run."""
    _regle_du_fichier(host)
    _verifier_les_fichiers(agents)
    machine = agents[TEMOIN]
    avant = _contenu(machine)
    machine.run(f"sed -i 's/{AGENTS[TEMOIN]}/{RETOUCHE}/' {FICHIER}")
    machine.run("systemctl restart nginx")
    annonce = _attendre_l_annonce(machine, RETOUCHE)
    assert annonce == RETOUCHE, message(
        en=f"The test edited {FICHIER} on {TEMOIN} and restarted nginx, which does not announce "
        f"the new value (found: {annonce!r}). Does `sudo nginx -t` find a mistake?",
        fr=f"Le test a modifié {FICHIER} sur {TEMOIN} et relancé nginx, qui n'annonce pas la "
        f"nouvelle valeur (trouvé : {annonce!r}). `sudo nginx -t` trouve-t-il une faute ?",
    )
    machine.run("rudder agent run")
    return {"avant": avant, "apres": _contenu(machine),
            "annonce": _attendre_l_annonce(machine, AGENTS[TEMOIN])}


# ----------------------------------------------------------------------
# 3. La retouche à la main est effacée par le run suivant.
# ----------------------------------------------------------------------
def test_un_fichier_retouche_est_remis(apres_retouche):
    assert apres_retouche["apres"] == apres_retouche["avant"], message(
        en=f"The test edited {FICHIER} on {TEMOIN}, and the next run did not restore it. "
        f"Is the directive in Enforce mode? Content found:\n{apres_retouche['apres']}",
        fr=f"Le test a modifié {FICHIER} sur {TEMOIN}, et le run suivant ne l'a pas remis. "
        f"La directive est-elle en mode Enforce ? Contenu trouvé :\n{apres_retouche['apres']}",
    )


# ----------------------------------------------------------------------
# 4. Le service est relancé par Rudder, personne d'autre n'y touche.
# ----------------------------------------------------------------------
def test_nginx_est_relance_quand_le_fichier_change(apres_retouche):
    assert apres_retouche["annonce"] == AGENTS[TEMOIN], message(
        en=f"The run restored {FICHIER} on {TEMOIN}, but nginx still announces "
        f"{apres_retouche['annonce']!r}. Which field of the directive runs a command after a change?",
        fr=f"Le run a remis {FICHIER} sur {TEMOIN}, mais nginx annonce encore "
        f"{apres_retouche['annonce']!r}. Quel champ de la directive lance une commande après une modification ?",
    )


# ----------------------------------------------------------------------
# 5. Rien sur le serveur. Vrai sur un lab neuf, donc lié au test 1.
# ----------------------------------------------------------------------
def test_le_fichier_est_absent_du_serveur(host, agents, runs_forces):
    _regle_du_fichier(host)
    _verifier_les_fichiers(agents)
    host.run("rudder agent run")
    assert _contenu(host) is None, message(
        en=f"{FICHIER} also exists on rudder.lab. Check which machines your rule targets, "
        f"then remove it there with `sudo rm {FICHIER}`.",
        fr=f"{FICHIER} existe aussi sur rudder.lab. Vérifiez les machines que votre règle vise, "
        f"puis retirez-le de là avec `sudo rm {FICHIER}`.",
    )


# ----------------------------------------------------------------------
# 6. La conformité de la règle, telle que l'API la donne.
# ----------------------------------------------------------------------
def test_la_regle_est_conforme_a_cent_pour_cent(host, agents, runs_forces):
    regle = _regle_du_fichier(host)
    for machine in agents.values():
        machine.run("rudder agent run")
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
