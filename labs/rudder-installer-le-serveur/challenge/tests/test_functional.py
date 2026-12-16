"""test_functional.py : rudder-installer-le-serveur

Ces tests lisent l'état de rudder.lab : paquets, dépôt, services, réponses
HTTPS, comptes et réseaux autorisés. Ils ne regardent jamais les commandes
tapées.

Aucun n'est vrai au départ : le setup purge Rudder, sa base et son dépôt.
Le test du réseau autorisé exige une entrée écrite comme un réseau
(`10.10.150.0/24`). L'entrée que l'installation pose d'elle-même,
`10.10.150.11/24`, est l'adresse du serveur suivie d'un masque : elle ne
compte pas.
"""

from __future__ import annotations

import ipaddress
import json
import re
import time
from pathlib import Path
from urllib.parse import urlsplit

import pytest
import yaml

from conftest import message

VERSIONS = yaml.safe_load(
    (Path(__file__).resolve().parents[4] / "shared" / "versions.yml").read_text(encoding="utf-8")
)
PAQUET = VERSIONS["rudder_paquet"]
DEPOT = "repository.rudder.io"
EMPREINTE = VERSIONS["rudder_cle_empreinte"]
RESEAU = ipaddress.ip_network(VERSIONS["rudder_reseau_agents"])
COMPTE = VERSIONS["rudder_admin_compte"]
MOT_DE_PASSE = VERSIONS["rudder_admin_mot_de_passe"]
API = "https://localhost/rudder/api/latest"
JETON = "/var/rudder/run/api-token-header"


def _api(host, chemin: str) -> dict:
    res = host.run(f"curl -k -s -H @{JETON} {API}{chemin}")
    assert res.rc == 0 and res.stdout.strip(), message(
        en=f"The Rudder API does not answer on {chemin}. Is rudder-jetty running?",
        fr=f"L'API de Rudder ne répond pas sur {chemin}. rudder-jetty tourne-t-il ?",
    )
    return json.loads(res.stdout)


# ----------------------------------------------------------------------
# 1. Le dépôt officiel, avec la clé du projet.
# ----------------------------------------------------------------------
def test_le_depot_officiel_est_declare_avec_sa_cle(host):
    sources = host.run("cat /etc/apt/sources.list.d/*.list /etc/apt/sources.list.d/*.sources")
    lignes = [
        ligne for ligne in sources.stdout.splitlines()
        if "repository.rudder.io/apt/9.2" in ligne and not ligne.lstrip().startswith("#")
    ]
    assert lignes, message(
        en="No APT source points to the official Rudder 9.2 repository (repository.rudder.io/apt/9.2).",
        fr="Aucune source APT ne désigne le dépôt officiel de Rudder 9.2 (repository.rudder.io/apt/9.2).",
    )
    trousseau = re.search(r"signed-by=(\S+?)\]", lignes[0])
    assert trousseau, message(
        en="The Rudder source line does not say which key signs the repository (signed-by=...).",
        fr="La ligne du dépôt Rudder ne dit pas quelle clé signe le dépôt (signed-by=...).",
    )
    cle = host.run(f"gpg --show-keys --with-colons {trousseau.group(1)}")
    assert f":{EMPREINTE}:" in cle.stdout, message(
        en=f"The keyring {trousseau.group(1)} does not hold the Rudder project key. "
        "Compare its fingerprint with the one the Rudder documentation publishes.",
        fr=f"Le trousseau {trousseau.group(1)} ne contient pas la clé du projet Rudder. "
        "Comparez son empreinte avec celle que publie la documentation de Rudder.",
    )


def test_rudder_server_est_installe_dans_la_version_attendue(host):
    paquet = host.package("rudder-server")
    assert paquet.is_installed, message(
        en="The rudder-server package is not installed.",
        fr="Le paquet rudder-server n'est pas installé.",
    )
    assert paquet.version == PAQUET, message(
        en=f"rudder-server is in version {paquet.version}, the lab targets {PAQUET}.",
        fr=f"rudder-server est en version {paquet.version}, le lab vise {PAQUET}.",
    )
    assert any(hote == DEPOT for hote in _hotes_de_la_version_installee(host)), message(
        en="The installed rudder-server does not come from repository.rudder.io: `apt policy rudder-server` shows where it comes from.",
        fr="Le rudder-server installé ne vient pas de repository.rudder.io : `apt policy rudder-server` montre d'où il vient.",
    )


def _hotes_de_la_version_installee(host) -> list[str]:
    """Les serveurs APT listés sous la version marquée *** par `apt-cache policy`."""
    hotes: list[str] = []
    dans_le_bloc = False
    for ligne in host.run("apt-cache policy rudder-server").stdout.splitlines():
        if ligne.startswith(" *** "):
            dans_le_bloc = True
        elif dans_le_bloc and ligne.startswith("        "):
            # `500 http://serveur/chemin suite/composant …` ; le fichier local
            # /var/lib/dpkg/status n'a pas de nom de serveur.
            hotes += [h for mot in ligne.split() if (h := urlsplit(mot).hostname)]
        elif dans_le_bloc:
            break
    return hotes


# ----------------------------------------------------------------------
# 2. Les services, puis l'interface et l'API en HTTPS.
# ----------------------------------------------------------------------
@pytest.mark.parametrize(
    "service",
    ["rudder-jetty", "rudder-slapd", "rudder-relayd", "rudder-cf-serverd", "apache2", "postgresql"],
)
def test_les_services_du_serveur_tournent(host, service):
    # Chaque run de l'agent recharge rudder-cf-serverd : l'unité s'arrête,
    # puis systemd la relance une dizaine de secondes plus tard. On laisse
    # 30 s à un service en cours de relance ; un service arrêté le reste.
    unite = host.service(service)
    for _ in range(10):
        if unite.is_running:
            break
        time.sleep(3)
    assert unite.is_running and unite.is_enabled, message(
        en=f"{service} must run and start at boot: `systemctl status {service}` says why it does not.",
        fr=f"{service} doit tourner et démarrer au boot : `systemctl status {service}` dit pourquoi ce n'est pas le cas.",
    )


def test_l_interface_et_l_api_repondent_en_https(host):
    adresse = host.run("hostname -I").stdout.split()[0]
    page = host.run(f"curl -k -s -o /dev/null -w '%{{http_code}}' https://{adresse}/rudder/")
    assert page.stdout.strip() == "200", message(
        en=f"The interface does not answer on https://{adresse}/rudder/ (HTTP code {page.stdout.strip() or 'none'}).",
        fr=f"L'interface ne répond pas sur https://{adresse}/rudder/ (code HTTP {page.stdout.strip() or 'aucun'}).",
    )
    etat = host.run(f"curl -k -s -H @{JETON} https://{adresse}/rudder/api/latest/system/status")
    assert '"result":"success"' in etat.stdout.replace(" ", ""), message(
        en="The interface answers, but not the API on port 443: is rudder-jetty fully started?",
        fr="L'interface répond, mais pas l'API en 443 : rudder-jetty a-t-il fini de démarrer ?",
    )


# ----------------------------------------------------------------------
# 3. Le compte d'administration.
# ----------------------------------------------------------------------
def test_le_compte_admin_se_connecte(host):
    comptes = host.run("cat /opt/rudder/etc/rudder-users.xml").stdout
    assert re.search(rf'<user\s+name="{COMPTE}"', comptes), message(
        en=f"No account named {COMPTE} in /opt/rudder/etc/rudder-users.xml.",
        fr=f"Aucun compte nommé {COMPTE} dans /opt/rudder/etc/rudder-users.xml.",
    )
    jar = "/tmp/.connexion-rudder"
    host.run(f"curl -k -s -c {jar} -b {jar} -o /dev/null https://localhost/rudder/index.html")
    reponse = host.run(
        f"curl -k -s -c {jar} -b {jar} -o /dev/null -w '%{{redirect_url}}' "
        f"--data-urlencode username={COMPTE} --data-urlencode password={MOT_DE_PASSE} "
        "https://localhost/rudder/j_spring_security_check"
    )
    host.run(f"rm -f {jar}")
    assert "/secure/" in reponse.stdout, message(
        en=f"The {COMPTE} account exists, but the password given in the challenge does not open a session. "
        "If you have just changed the file, rudder-jetty only reads it at startup.",
        fr=f"Le compte {COMPTE} existe, mais le mot de passe donné dans l'énoncé n'ouvre pas de session. "
        "Si vous venez de modifier le fichier, rudder-jetty ne le relit qu'à son démarrage.",
    )


# ----------------------------------------------------------------------
# 4. Le réseau des agents : déclaré, puis appliqué.
# ----------------------------------------------------------------------
def _reseaux_declares(host) -> list[str]:
    reponse = _api(host, "/settings/allowed_networks")
    serveurs = {s["id"]: s["allowed_networks"] for s in reponse["data"]["allowed_networks"]}
    return serveurs.get("root", [])


def test_le_reseau_des_agents_est_autorise(host):
    declares = _reseaux_declares(host)
    valides = []
    for entree in declares:
        try:
            valides.append(ipaddress.ip_network(entree, strict=True))
        except ValueError:
            continue
    assert RESEAU in valides, message(
        en=f"Allowed networks: {declares}. The agents' network {RESEAU} is not among them, written as a "
        "network. An entry like 10.10.150.11/24 is a host address followed by a mask.",
        fr=f"Réseaux autorisés : {declares}. Le réseau des agents {RESEAU} n'y figure pas, écrit comme un "
        "réseau. Une entrée comme 10.10.150.11/24 est l'adresse d'une machine suivie d'un masque.",
    )


def test_le_serveur_applique_le_reseau_autorise(host):
    fichier = host.file("/opt/rudder/etc/rudder-networks-24.conf")
    assert fichier.exists and f"Require ip {RESEAU}" in fichier.content_string, message(
        en=f"{RESEAU} is not yet applied by Apache (/opt/rudder/etc/rudder-networks-24.conf). "
        "The server applies its allowed networks at its next agent run.",
        fr=f"{RESEAU} n'est pas encore appliqué par Apache (/opt/rudder/etc/rudder-networks-24.conf). "
        "Le serveur applique ses réseaux autorisés à son prochain agent run.",
    )
