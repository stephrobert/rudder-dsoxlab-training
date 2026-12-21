"""test_functional.py : rudder-monter-de-version

L'heure de chaque montée se lit dans /var/log/dpkg.log : une ligne
`upgrade <paquet>:amd64 9.2.1-debian13 9.2.2-debian13`. Le setup laisse,
juste avant, une ligne de descente (9.2.2 vers 9.2.1) : c'est le début de
l'essai. Les sauvegardes se datent par leurs fichiers, les runs par la date
du dernier run que l'API donne pour chaque node.

Aucun n'est vrai au départ : aucune sauvegarde, paquets en 9.2.1, aucune
montée depuis la descente. Chaque test exige d'abord la montée qu'il date.
"""

from __future__ import annotations

import json
import time
from typing import Any

import pytest

from conftest import lab_host, message

SERVEUR = "rudder.lab"
AGENTS = ("web-01.lab", "web-02.lab")
ANCIENNE = "9.2.1-debian13"
NOUVELLE = "9.2.2-debian13"
FICHIERS = ("VERSION", "apache-rudder.conf", "base.dump", "etc.tar.gz", "depot-et-cles.tar.gz", "annuaire.ldif")
API = "https://localhost/rudder/api/24"
JETON = "/var/rudder/run/api-token-header"


@pytest.fixture(scope="module")
def agents() -> list[Any]:
    return [lab_host(nom) for nom in AGENTS]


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


def _epoque(machine, texte: str) -> int:
    return int(machine.run(f"date -d '{texte}' +%s").stdout.strip())


def _changement(machine, paquet: str, de: str, vers: str) -> int | None:
    """Heure (epoch) du dernier passage de `paquet` de `de` à `vers`, d'après dpkg."""
    ligne = machine.run(
        f"grep -h ' upgrade {paquet}:amd64 {de} {vers}$' /var/log/dpkg.log | tail -n 1"
    ).stdout.strip()
    return _epoque(machine, ligne[:19]) if ligne else None


def _montee(machine, paquet: str) -> int:
    """Heure de la montée faite depuis la descente du setup. Échoue sinon."""
    montee = _changement(machine, paquet, ANCIENNE, NOUVELLE)
    descente = _changement(machine, paquet, NOUVELLE, ANCIENNE) or 0
    if montee is None or montee < descente:
        pytest.fail(
            message(
                en=f"{paquet} has not been upgraded from {ANCIENNE} to {NOUVELLE} on "
                f"{machine.backend.hostname} since the start of the lab.",
                fr=f"{paquet} n'a pas été monté de {ANCIENNE} à {NOUVELLE} sur "
                f"{machine.backend.hostname} depuis le début du lab.",
            )
        )
    return montee


def _sauvegarde(host, dossier: str, version: str) -> tuple[int, int]:
    """Contrôle une sauvegarde complète ; rend l'heure de son plus ancien et de son plus récent fichier."""
    manquants = [f for f in FICHIERS if not host.file(f"{dossier}/{f}").is_file or host.file(f"{dossier}/{f}").size == 0]
    assert not manquants, message(
        en=f"{dossier} lacks these files, or they are empty: {', '.join(manquants)}. A complete "
        "backup holds the six files of the lesson.",
        fr=f"{dossier} n'a pas ces fichiers, ou ils sont vides : {', '.join(manquants)}. Une "
        "sauvegarde complète contient les six fichiers de la leçon.",
    )
    assert version in host.file(f"{dossier}/VERSION").content_string, message(
        en=f"{dossier}/VERSION does not give {version}. Write it with `dpkg -l rudder-server` on "
        "the server you back up.",
        fr=f"{dossier}/VERSION ne donne pas {version}. Écrivez-le avec `dpkg -l rudder-server` sur "
        "le serveur que vous sauvegardez.",
    )
    lisible = host.run(
        f"cd {dossier} && tar -tzf depot-et-cles.tar.gz > /dev/null && tar -tzf etc.tar.gz > /dev/null "
        "&& pg_restore -l base.dump > /dev/null && head -n 1 annuaire.ldif | grep -q '^dn:'"
    )
    assert lisible.rc == 0, message(
        en=f"A file of {dossier} does not read back (tar -tzf, pg_restore -l, or annuaire.ldif "
        f"not starting with dn:). {lisible.stderr[-300:]}",
        fr=f"Un fichier de {dossier} ne se relit pas (tar -tzf, pg_restore -l, ou annuaire.ldif "
        f"qui ne commence pas par dn:). {lisible.stderr[-300:]}",
    )
    dates = [int(d) for d in host.run(f"stat -c %Y {dossier}/*").stdout.split()]
    return min(dates), max(dates)


def _dernier_run(serveur, node: str) -> int | None:
    nodes = _api(serveur, f"/nodes/{node}?include=full")["nodes"]
    date = (nodes or [{}])[0].get("lastRunDate")
    return _epoque(serveur, date) if date else None


# ----------------------------------------------------------------------
# 1. Une sauvegarde complète, faite en 9.2.1, avant la montée.
# ----------------------------------------------------------------------
def test_la_sauvegarde_9_2_1_precede_la_montee(host):
    dossier = "/root/sauvegarde-9.2.1"
    assert host.file(dossier).is_directory, message(
        en=f"{dossier} is missing on {SERVEUR}. Back up the 9.2.1 server there, before upgrading.",
        fr=f"{dossier} manque sur {SERVEUR}. Sauvegardez-y le serveur 9.2.1, avant la montée.",
    )
    _, plus_recent = _sauvegarde(host, dossier, ANCIENNE)
    montee = _montee(host, "rudder-server")
    assert plus_recent < montee, message(
        en=f"{dossier} was written after the upgrade of the server. The backup that brings you "
        "back is the one made before.",
        fr=f"{dossier} a été écrite après la montée du serveur. La sauvegarde qui vous ramène en "
        "arrière est celle d'avant.",
    )


# ----------------------------------------------------------------------
# 2. Le serveur est en 9.2.2, et répond à son contrôle de santé.
# ----------------------------------------------------------------------
def test_le_serveur_est_en_9_2_2(host):
    versions = {}
    for paquet in ("rudder-server", "rudder-agent", "rudder-relay"):
        versions[paquet] = host.run(f"dpkg-query -W -f '${{Version}}' {paquet}").stdout.strip()
    retard = {p: v for p, v in versions.items() if v != NOUVELLE}
    assert not retard, message(
        en=f"On {SERVEUR}, these packages are not in {NOUVELLE}: {retard}. Point the apt source to "
        "apt/9.2.2/, run `apt update`, then install rudder-server.",
        fr=f"Sur {SERVEUR}, ces paquets ne sont pas en {NOUVELLE} : {retard}. Pointez la source apt "
        "sur apt/9.2.2/, lancez `apt update`, puis installez rudder-server.",
    )
    sante = host.run("rudder server health")
    assert sante.rc == 0, message(
        en=f"`rudder server health` fails on {SERVEUR}:\n{sante.stdout}{sante.stderr}",
        fr=f"`rudder server health` échoue sur {SERVEUR} :\n{sante.stdout}{sante.stderr}",
    )


# ----------------------------------------------------------------------
# 3. Le serveur a joué un run depuis la montée.
# ----------------------------------------------------------------------
def test_le_serveur_a_joue_un_run_apres_la_montee(host):
    montee = _montee(host, "rudder-server")
    dernier = _dernier_run(host, "root")
    assert dernier is not None and dernier > montee, message(
        en=f"The last run of {SERVEUR} known to Rudder is older than the upgrade. Run "
        "`sudo rudder agent run` on the server right after upgrading it.",
        fr=f"Le dernier run de {SERVEUR} connu de Rudder est plus ancien que la montée. Lancez "
        "`sudo rudder agent run` sur le serveur juste après sa montée.",
    )


# ----------------------------------------------------------------------
# 4. Les deux agents sont en 9.2.2, et leurs rapports sont acceptés.
# ----------------------------------------------------------------------
def test_les_agents_sont_en_9_2_2_et_rapportent(host, agents):
    for agent, nom in zip(agents, AGENTS, strict=True):
        version = agent.run("dpkg-query -W -f '${Version}' rudder-agent").stdout.strip()
        assert version == NOUVELLE, message(
            en=f"rudder-agent is in {version} on {nom}. Change its apt source too, then "
            "`apt update` and `apt install rudder-agent`.",
            fr=f"rudder-agent est en {version} sur {nom}. Changez aussi sa source apt, puis "
            "`apt update` et `apt install rudder-agent`.",
        )
        montee = _montee(agent, "rudder-agent")
        node = agent.run("cat /opt/rudder/etc/uuid.hive").stdout.strip()
        agent.run("rudder agent run")
        dernier = None
        for _ in range(12):
            dernier = _dernier_run(host, node)
            if dernier is not None and dernier > montee:
                break
            time.sleep(10)
        assert dernier is not None and dernier > montee, message(
            en=f"After a run of {nom}, Rudder still shows no report sent since its upgrade. Are "
            f"the reports refused? Read /var/log/rudder/apache2/error.log on {SERVEUR}.",
            fr=f"Après un run de {nom}, Rudder ne montre toujours aucun rapport depuis sa montée. "
            f"Les rapports sont-ils refusés ? Lisez /var/log/rudder/apache2/error.log sur {SERVEUR}.",
        )


# ----------------------------------------------------------------------
# 5. Une nouvelle sauvegarde complète, faite en 9.2.2.
# ----------------------------------------------------------------------
def test_une_sauvegarde_9_2_2_suit_la_montee(host):
    dossier = "/root/sauvegarde-9.2.2"
    assert host.file(dossier).is_directory, message(
        en=f"{dossier} is missing on {SERVEUR}. Back up the server there once it runs 9.2.2.",
        fr=f"{dossier} manque sur {SERVEUR}. Sauvegardez-y le serveur une fois en 9.2.2.",
    )
    plus_ancien, _ = _sauvegarde(host, dossier, NOUVELLE)
    montee = _montee(host, "rudder-server")
    assert plus_ancien > montee, message(
        en=f"{dossier} holds files written before the upgrade. Make a new backup after it.",
        fr=f"{dossier} contient des fichiers écrits avant la montée. Refaites une sauvegarde après.",
    )
