"""test_functional.py : rudder-epreuve-bases

Ces tests lisent l'état réel : l'acceptation, le groupe et la conformité dans
l'API du serveur, puis le paquet, le service, le compte et les métriques de
l'exporteur sur les machines. Les noms de la règle et des directives sont
libres, sauf `Telnet interdit`.

Deux tests défont le travail. L'un modifie le fichier de la métrique : un seul
run doit le remettre. L'autre change la propriété `site` de web-02.lab : le
fichier doit suivre, ce qu'un site écrit en dur ne fait pas. La valeur
d'origine est toujours remise, même quand le test échoue.

Aucun n'est vrai au départ. Deux le seraient sur un lab neuf : l'absence sur le
serveur, et telnet resté installé. Chacun exige donc d'abord le travail qui lui
donne un sens : une règle qui pose du travail sur un agent, la directive en
Audit. Un contrôle éliminatoire ne s'appuie jamais sur le résultat d'un autre
contrôle : l'exporteur, qui ne l'est pas, ne peut pas faire échouer l'épreuve
par ricochet.
"""

from __future__ import annotations

import json
import re
import time
from typing import Any

import pytest

from conftest import lab_host, message

AGENTS = ("web-01.lab", "web-02.lab")
ATTENTE = "web-02.lab"
SERVEUR = "rudder.lab"
API = "https://localhost/rudder/api/latest"
JETON = "/var/rudder/run/api-token-header"
UUID = "/opt/rudder/etc/uuid.hive"
GROUPE = "Collecteurs"
ROLE = "role"
SITE = "site"
SITES = {"web-01.lab": "lyon", "web-02.lab": "nantes"}
AUTRE_SITE = "rennes"
RETOUCHE = "retouche"
PAQUET = "prometheus-node-exporter"
SERVICE = "prometheus-node-exporter"
COMPTE = "supervision"
FICHIER = "/var/lib/prometheus/node-exporter/site.prom"
DIRECTIVE_AUDIT = "Telnet interdit"
TELNET = "inetutils-telnet"
PROPRIETES_RECUES = "/var/rudder/cfengine-community/inputs/properties.d/properties.json"


@pytest.fixture(scope="module")
def machines() -> dict[str, Any]:
    return {nom: lab_host(nom) for nom in AGENTS}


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


def _acceptes(host) -> dict[str, str]:
    """{nom de machine: identifiant} des nodes acceptés."""
    return {n["hostname"]: n["id"] for n in _api(host, "/nodes")["nodes"]}


@pytest.fixture(scope="module")
def runs_forces(host, machines) -> None:
    """Deux runs par agent accepté. Juste après l'acceptation, la mise à jour
    des politiques échoue quelques minutes : on l'attend jusqu'à trois."""
    acceptes = _acceptes(host)
    for nom, machine in machines.items():
        if nom not in acceptes:
            continue
        for _ in range(18):
            if machine.run("rudder agent update").rc == 0:
                break
            time.sleep(10)
        machine.run("rudder agent run")
        machine.run("rudder agent run")


def _installe(machine, paquet: str) -> bool:
    res = machine.run(f"dpkg-query -W -f '${{db:Status-Abbrev}}' {paquet}")
    return res.rc == 0 and res.stdout.startswith("ii")


def _compte(machine) -> bool:
    return machine.run(f"getent passwd {COMPTE}").rc == 0


def _contenu(machine) -> str | None:
    res = machine.run(f"cat {FICHIER}")
    return res.stdout if res.rc == 0 else None


def _sites_publies(machine, attendu: list[str] | None = None) -> list[str]:
    """Les sites de la métrique collecte_site, tels que l'exporteur les sert.

    Un run de l'agent ou un rechargement de l'exporteur peut le rendre muet
    quelques secondes : on relit jusqu'à six fois, trois secondes d'écart,
    tant que la lecture est vide ou diffère de la valeur attendue.
    """
    sites: list[str] = []
    for essai in range(6):
        if essai:
            time.sleep(3)
        metriques = machine.run("curl -s --max-time 5 http://localhost:9100/metrics").stdout
        sites = re.findall(r'^collecte_site\{site="([^"]*)"\} 1$', metriques, re.M)
        if sites and (attendu is None or sites == attendu):
            break
    return sites


def _exiger_l_exporteur(nom: str, machine) -> None:
    assert _installe(machine, PAQUET), message(
        en=f"{PAQUET} is not installed on {nom}, even after two forced runs.",
        fr=f"{PAQUET} n'est pas installé sur {nom}, même après deux runs forcés.",
    )
    etat = machine.run(f"systemctl is-active {SERVICE}").stdout.strip()
    assert etat == "active", message(
        en=f"The {SERVICE} service is not running on {nom} (state: {etat}).",
        fr=f"Le service {SERVICE} ne tourne pas sur {nom} (état : {etat}).",
    )


def _exiger_le_site(nom: str, machine, attendu: str) -> None:
    contenu = _contenu(machine)
    assert contenu is not None, message(
        en=f"{FICHIER} does not exist on {nom}, even after two forced runs.",
        fr=f"{FICHIER} n'existe pas sur {nom}, même après deux runs forcés.",
    )
    sites = _sites_publies(machine, [attendu])
    assert sites == [attendu], message(
        en=f"On {nom}, the exporter must publish collecte_site with the site {attendu!r}. "
        f"Sites found: {sites}. Content of {FICHIER}:\n{contenu}",
        fr=f"Sur {nom}, l'exporteur doit publier collecte_site avec le site {attendu!r}. "
        f"Sites trouvés : {sites}. Contenu de {FICHIER} :\n{contenu}",
    )


# ----------------------------------------------------------------------
# 1. web-02.lab est accepté.
# ----------------------------------------------------------------------
def test_web_02_est_acceptee(host):
    acceptes = sorted(_acceptes(host))
    assert ATTENTE in acceptes, message(
        en=f"{ATTENTE} is not among the accepted nodes. Accepted nodes: {acceptes}.",
        fr=f"{ATTENTE} n'est pas parmi les nodes acceptés. Nodes acceptés : {acceptes}.",
    )


# ----------------------------------------------------------------------
# 2. Le groupe : dynamique, sur la propriété, avec les deux agents seulement.
# ----------------------------------------------------------------------
def test_le_groupe_contient_les_deux_agents(host):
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
        c["objectType"] == "serializedNodeProperty" and c["value"].startswith(ROLE) for c in criteres
    ), message(
        en=f"No criterion of {GROUPE!r} uses the node property {ROLE!r}.",
        fr=f"Aucun critère de {GROUPE!r} ne porte sur la propriété de node {ROLE!r}.",
    )
    noms = {i: n for n, i in _acceptes(host).items()}
    membres = sorted(noms.get(i, i) for i in groupe["nodeIds"])
    assert membres == sorted(AGENTS), message(
        en=f"The group {GROUPE!r} must contain {list(AGENTS)} only. It contains: {membres}.",
        fr=f"Le groupe {GROUPE!r} doit contenir {list(AGENTS)} seulement. Il contient : {membres}.",
    )


# ----------------------------------------------------------------------
# 3. L'exporteur tourne sur les deux agents.
# ----------------------------------------------------------------------
def test_l_exporteur_tourne_sur_les_agents(machines, runs_forces):
    for nom, machine in machines.items():
        _exiger_l_exporteur(nom, machine)


# ----------------------------------------------------------------------
# 3 bis. Le compte supervision existe sur les deux agents.
# ----------------------------------------------------------------------
def test_le_compte_supervision_existe(machines, runs_forces):
    for nom, machine in machines.items():
        assert _compte(machine), message(
            en=f"The account {COMPTE} does not exist on {nom}, even after two forced runs.",
            fr=f"Le compte {COMPTE} n'existe pas sur {nom}, même après deux runs forcés.",
        )


# ----------------------------------------------------------------------
# 4. Rien sur le serveur. Vrai sur un lab neuf : le contrôle exige d'abord une
#    règle qui pose du travail sur un agent. Il ne dépend d'aucun autre
#    contrôle, l'exporteur compris : un contrôle éliminatoire ne doit pas
#    échouer à cause d'un contrôle qui ne l'est pas.
# ----------------------------------------------------------------------
def _noeuds_vises(cible: Any, groupes: dict[str, list[str]], tous: set[str]) -> set[str]:
    """Les identifiants de nodes qu'une cible de règle désigne. Le serveur est `root`."""
    if isinstance(cible, str):
        genre, _, valeur = cible.partition(":")
        if cible == "special:all" or genre == "policyServer":
            return set(tous)
        if cible == "special:all_exceptPolicyServers":
            return tous - {"root"}
        if cible == "special:all_policyServers":
            return {"root"}
        if genre == "group":
            return set(groupes.get(valeur, []))
        if genre == "node":
            return {valeur}
        return set()
    if isinstance(cible, list):
        return set().union(*(_noeuds_vises(c, groupes, tous) for c in cible))
    if "include" in cible:
        return _noeuds_vises(cible["include"], groupes, tous) - _noeuds_vises(
            cible.get("exclude", {"or": []}), groupes, tous
        )
    if "and" in cible:
        ensembles = [_noeuds_vises(c, groupes, tous) for c in cible["and"]]
        return set.intersection(*ensembles) if ensembles else set()
    return _noeuds_vises(cible.get("or", []), groupes, tous)


def _regles_qui_visent(host, noeuds: set[str]) -> list[str]:
    """Les règles actives hors système qui portent une directive active du travail
    et visent au moins un des nodes donnés (le serveur est `root`).

    Toute directive compte, sauf « Telnet interdit » : vérifier telnet sur une
    machine ne lui pose rien. Une règle ou une directive désactivée ne pose
    rien non plus : l'apprenant qui désactive au lieu de supprimer a réparé.
    """
    travail = {
        d["id"]
        for d in _api(host, "/directives")["directives"]
        if not d.get("system") and d.get("enabled", True) and d["displayName"].strip() != DIRECTIVE_AUDIT
    }
    groupes = {g["id"]: g["nodeIds"] for g in _api(host, "/groups")["groups"]}
    tous = set(_acceptes(host).values()) | {"root"}
    return sorted(
        r["displayName"]
        for r in _api(host, "/rules")["rules"]
        if not r.get("system")
        and r.get("enabled", True)
        and travail & set(r["directives"])
        and noeuds & _noeuds_vises(r["targets"], groupes, tous)
    )


def test_le_serveur_n_a_rien_recu(host, machines, runs_forces):
    acceptes = _acceptes(host)
    agents = {acceptes[n] for n in AGENTS if n in acceptes}
    assert _regles_qui_visent(host, agents), message(
        en="No active rule sets work on web-01.lab or web-02.lab yet. This check only makes sense "
        f"once your rule exists: it then verifies that {SERVEUR} gets none of it.",
        fr="Aucune règle active ne pose encore de travail sur web-01.lab ou web-02.lab. Ce contrôle "
        f"n'a de sens qu'une fois votre règle en place : il vérifie alors que {SERVEUR} n'en reçoit rien.",
    )
    regles = _regles_qui_visent(host, {"root"})
    assert not regles, message(
        en=f"These rules also target {SERVEUR}: {regles}. Which machines does your rule target? "
        "Its group must hold the two agents only.",
        fr=f"Ces règles visent aussi {SERVEUR} : {regles}. Quelles machines votre règle vise-t-elle ? "
        "Son groupe ne doit contenir que les deux agents.",
    )
    host.run("rudder agent run")
    trouves = []
    if _installe(host, PAQUET):
        trouves.append(PAQUET)
    if _compte(host):
        trouves.append(COMPTE)
    if _contenu(host) is not None:
        trouves.append(FICHIER)
    assert not trouves, message(
        en=f"{SERVEUR} received a part of the work: {trouves}. Which machines does your rule target? "
        "Fix that first, otherwise the agent puts everything back on the next run. Then clean the "
        "server by hand: Rudder does not remove what it has already set up.",
        fr=f"{SERVEUR} a reçu une partie du travail : {trouves}. Quelles machines votre règle vise-t-elle ? "
        "Corrigez d'abord ce point, sinon l'agent remet tout au run suivant. Nettoyez ensuite le "
        "serveur à la main : Rudder ne retire pas ce qu'il a déjà posé.",
    )


# ----------------------------------------------------------------------
# 5. Chaque agent publie son propre site.
# ----------------------------------------------------------------------
def test_chaque_agent_publie_son_site(machines, runs_forces):
    for nom, machine in machines.items():
        _exiger_le_site(nom, machine, SITES[nom])


# ----------------------------------------------------------------------
# 6. La propriété change : le fichier et la métrique suivent.
# ----------------------------------------------------------------------
def _propriete_du_node(host, uuid: str) -> Any:
    """La valeur posée sur le node lui-même, ou None (absente, ou portée par un groupe)."""
    node = _api(host, f"/nodes/{uuid}?include=properties")["nodes"][0]
    return next((p["value"] for p in node.get("properties", []) if p["name"] == SITE), None)


def _poser_le_site(host, machine, uuid: str, valeur: str, attendu: str) -> bool:
    """Change la propriété, attend que l'agent la reçoive, puis fait deux runs."""
    _api(host, f"/nodes/{uuid}", {"properties": [{"name": SITE, "value": valeur}]})
    for _ in range(30):
        machine.run("rudder agent update")
        if f'"{attendu}"' in machine.run(f"cat {PROPRIETES_RECUES}").stdout:
            machine.run("rudder agent run")
            machine.run("rudder agent run")
            return True
        time.sleep(4)
    return False


def _sites_du_fichier(contenu: str) -> list[str]:
    """Les sites que le fichier de la métrique déclare, ligne par ligne."""
    return re.findall(r'^collecte_site\{site="([^"]*)"\} 1$', contenu, re.M)


def test_le_fichier_suit_la_propriete(host, machines, runs_forces):
    # Contrôle éliminatoire : il lit le fichier, pas la métrique, pour ne
    # dépendre ni de l'exporteur ni du test du site publié. Un site écrit en
    # dur ne suit pas la nouvelle valeur, le contrôle ne peut donc pas passer
    # sur un lab neuf ni sur un fichier figé.
    nom = ATTENTE
    machine = machines[nom]
    uuid = machine.run(f"cat {UUID}").stdout.strip()
    origine = _propriete_du_node(host, uuid)
    try:
        recue = _poser_le_site(host, machine, uuid, AUTRE_SITE, AUTRE_SITE)
        contenu = _contenu(machine) or ""
        sites = _sites_du_fichier(contenu)
    finally:
        # Une valeur vide retire la propriété du node : celle d'un groupe revient.
        _poser_le_site(host, machine, uuid, origine or "", SITES[nom])
    assert recue, message(
        en=f"The test changed {SITE} on {nom}, but the node did not receive the new value within two "
        "minutes. Is a policy generation in error in the Status menu?",
        fr=f"Le test a changé {SITE} sur {nom}, mais le node n'a pas reçu la nouvelle valeur en deux "
        "minutes. Une génération est-elle en erreur dans le menu Status ?",
    )
    assert sites == [AUTRE_SITE], message(
        en=f"The test changed the property {SITE} of {nom} to {AUTRE_SITE!r}, and {FICHIER} did not "
        f"follow. Sites found in the file: {sites}. Where does the site in your file come from? "
        f"Content:\n{contenu}",
        fr=f"Le test a changé la propriété {SITE} de {nom} en {AUTRE_SITE!r}, et {FICHIER} n'a pas "
        f"suivi. Sites trouvés dans le fichier : {sites}. D'où vient le site écrit dans votre fichier ? "
        f"Contenu :\n{contenu}",
    )


# ----------------------------------------------------------------------
# 7. La directive en Audit : telnet reste installé.
# ----------------------------------------------------------------------
def _directive_audit(host) -> dict:
    directives = _api(host, "/directives")["directives"]
    directive = next((d for d in directives if d["displayName"].strip() == DIRECTIVE_AUDIT), None)
    noms = sorted(d["displayName"] for d in directives if not d.get("system"))
    assert directive, message(
        en=f"No directive is called {DIRECTIVE_AUDIT!r}. Your directives: {noms}.",
        fr=f"Aucune directive ne s'appelle {DIRECTIVE_AUDIT!r}. Vos directives : {noms}.",
    )
    mode = directive.get("policyMode")
    assert mode == "audit", message(
        en=f"The directive {DIRECTIVE_AUDIT!r} must be in Audit mode. Mode found: {mode}.",
        fr=f"La directive {DIRECTIVE_AUDIT!r} doit être en mode Audit. Mode trouvé : {mode}.",
    )
    return directive


def _attendre_les_etats(host, directive: str, accepte) -> dict[str, list[str]]:
    """Relit la conformité de la directive jusqu'à ce que chaque agent la passe."""
    etats: dict[str, list[str]] = {}
    for _ in range(15):
        etats = _etats_de_la_directive(host, directive)
        if all(accepte(etats.get(nom, [])) for nom in AGENTS):
            break
        time.sleep(2)
    return etats


def test_la_directive_en_audit_n_a_rien_change(host, machines, runs_forces):
    # Une directive rattachée à aucune règle n'est jouée nulle part : telnet
    # resterait installé sans qu'elle y soit pour rien. Les deux agents doivent
    # donc d'abord rendre un rapport d'Audit sur elle.
    directive = _directive_audit(host)
    etats = _attendre_les_etats(
        host, directive["id"], lambda e: bool(e) and all(s.startswith("audit") for s in e)
    )
    absents = [nom for nom in AGENTS if not etats.get(nom)]
    assert not absents, message(
        en=f"The directive {DIRECTIVE_AUDIT!r} is not applied to {absents}: no report reached the "
        f"server for them. Which rule uses it, and which machines does it target? States received: {etats}.",
        fr=f"La directive {DIRECTIVE_AUDIT!r} n'est pas appliquée sur {absents} : aucun rapport n'est "
        f"arrivé au serveur pour elles. Quelle règle l'utilise, et quelles machines vise-t-elle ? "
        f"États reçus : {etats}.",
    )
    hors_audit = {nom: e for nom, e in etats.items() if nom in AGENTS and not all(s.startswith("audit") for s in e)}
    assert not hors_audit, message(
        en=f"The directive {DIRECTIVE_AUDIT!r} was not checked in Audit mode on every agent. "
        f"States received: {hors_audit}.",
        fr=f"La directive {DIRECTIVE_AUDIT!r} n'a pas été vérifiée en mode Audit sur chaque agent. "
        f"États reçus : {hors_audit}.",
    )
    retires = [nom for nom, machine in machines.items() if not _installe(machine, TELNET)]
    assert not retires, message(
        en=f"{TELNET} was removed from {retires}. It had to stay installed: a tool still uses it. "
        "Rudder does not put it back: `dsoxlab reset` restores the starting point.",
        fr=f"{TELNET} a été retiré de {retires}. Il devait rester installé : un outil s'en sert encore. "
        "Rudder ne le remet pas : `dsoxlab reset` remet le point de départ.",
    )


# ----------------------------------------------------------------------
# 8. L'écart de telnet est arrivé au serveur, pour les deux agents.
# ----------------------------------------------------------------------
def _etats_de_la_directive(host, directive: str) -> dict[str, list[str]]:
    """{nom de machine: états des rapports} dans la conformité de la directive.

    Un node a un rapport par composant : le paquet, et le script lancé après
    une modification, qui reste `auditNotApplicable` quand il est vide.
    """
    vue = _api(host, f"/compliance/directives/{directive}?level=10")["directiveCompliance"]
    noms = {i: n for n, i in _acceptes(host).items()}
    etats: dict[str, list[str]] = {}
    for node in vue.get("nodes", []):
        nom = noms.get(node["id"], node.get("name", node["id"]))
        for regle in node.get("rules", []):
            for composant in regle.get("components", []):
                for valeur in composant.get("values", []):
                    etats.setdefault(nom, []).extend(r["status"] for r in valeur.get("reports", []))
    return {nom: sorted(set(e)) for nom, e in etats.items()}


def test_l_ecart_de_telnet_remonte_au_serveur(host, machines, runs_forces):
    directive = _directive_audit(host)
    etats = _attendre_les_etats(host, directive["id"], lambda e: "auditNonCompliant" in e)
    assert all("auditNonCompliant" in etats.get(nom, []) for nom in AGENTS), message(
        en=f"The server must show {TELNET} as non-compliant on both agents, checked in Audit. "
        f"States received: {etats}.",
        fr=f"Le serveur doit montrer {TELNET} non conforme sur les deux agents, vérifié en Audit. "
        f"États reçus : {etats}.",
    )


# ----------------------------------------------------------------------
# 9. La dérive : le fichier modifié, puis un seul run.
# ----------------------------------------------------------------------
def test_une_derive_est_reparee_au_run_suivant(machines, runs_forces):
    nom = AGENTS[0]
    machine = machines[nom]
    _exiger_le_site(nom, machine, SITES[nom])
    avant = _contenu(machine)
    machine.run(f"sed -i 's/{SITES[nom]}/{RETOUCHE}/' {FICHIER}")
    assert _sites_publies(machine, [RETOUCHE]) == [RETOUCHE], message(
        en=f"The test could not edit {FICHIER} on {nom}. Run the check again.",
        fr=f"Le test n'a pas réussi à modifier {FICHIER} sur {nom}. Relancez la correction.",
    )
    machine.run("rudder agent run")
    apres = _contenu(machine)
    assert apres == avant and _sites_publies(machine, [SITES[nom]]) == [SITES[nom]], message(
        en=f"The test edited {FICHIER} on {nom}, and the next run did not restore it. Content found:\n{apres}",
        fr=f"Le test a modifié {FICHIER} sur {nom}, et le run suivant ne l'a pas remis. Contenu trouvé :\n{apres}",
    )
