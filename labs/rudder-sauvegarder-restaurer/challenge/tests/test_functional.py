"""test_functional.py : rudder-sauvegarder-restaurer

Ces tests lisent l'état réel. La règle supprimée est retrouvée dans le journal
des événements de Rudder (table `eventlog`), qui garde son identifiant, sa
directive et ses cibles : c'est la référence de la restauration. Le fichier de
web-01.lab est lu après un run forcé. La sauvegarde est relue fichier par
fichier, et la copie chiffrée est déchiffrée sur web-01.lab, dans un trousseau
vide, pour qu'aucun mot de passe gardé en mémoire ne réponde à sa place.

Aucun n'est vrai au départ : la règle manque, le fichier dérive, aucune
sauvegarde, aucune copie, aucune réponse. Le test des changements suivants
exige d'abord la restauration, sans quoi il passerait sur un lab neuf.
"""

from __future__ import annotations

import json
import re
import time
import xml.etree.ElementTree as ET
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from conftest import lab_host, message

AGENT = "web-01.lab"
REGLE = "Consignes d'exploitation"
COMPTE = "script-nocturne"
FICHIER = "/etc/consignes-exploitation.txt"
VOULU = "Consignes d'exploitation\nAstreinte : equipe-ops\nMaintenance : mardi de 22 h a 23 h"
BANNIERE = "Bannière de connexion"
MESSAGE = "Message d'équipe"
DESCRIPTION = "Texte validé par l'équipe d'exploitation"
REPONSE = "/root/reponse-suppression.txt"
DOSSIER = "/root/sauvegarde-rudder"
FICHIERS = ("VERSION", "apache-rudder.conf", "base.dump", "etc.tar.gz", "depot-et-cles.tar.gz", "annuaire.ldif")
COPIE = "/home/ansible/sauvegarde-rudder.tar.gpg"
MOT_DE_PASSE = "Sauvegarde-Rudder-Lab"
DEPOT = "/var/rudder/configuration-repository"
API = "https://localhost/rudder/api/latest"
JETON = "/var/rudder/run/api-token-header"


@pytest.fixture(scope="module")
def agent() -> Any:
    return lab_host(AGENT)


def _api(host, chemin: str) -> dict:
    # Juste après le redémarrage des services, l'API répond quelques secondes
    # par une page « 401 Unauthorized » : on lui laisse deux minutes.
    for _ in range(24):
        res = host.run(f"curl -k -s -H @{JETON} '{API}{chemin}'")
        if res.rc == 0:
            try:
                return json.loads(res.stdout)
            except ValueError:
                pass
        time.sleep(5)
    pytest.fail(
        message(
            en=f"The Rudder API does not answer on {chemin}. Is rudder-jetty running on rudder.lab? "
            "After a backup, restart the services and wait a minute.",
            fr=f"L'API de Rudder ne répond pas sur {chemin}. rudder-jetty tourne-t-il sur rudder.lab ? "
            "Après une sauvegarde, relancez les services et attendez une minute.",
        )
    )


def _regles(host) -> list[dict]:
    return _api(host, "/rules")["data"]["rules"]


def _sql(host, requete: str) -> str:
    res = host.run(f'sudo -u postgres psql rudder -tAc "{requete}"')
    assert res.rc == 0, message(
        en=f"The Rudder database does not answer: {res.stderr.strip()}",
        fr=f"La base de Rudder ne répond pas : {res.stderr.strip()}",
    )
    return res.stdout.strip()


@pytest.fixture(scope="module")
def suppression(host) -> dict[str, Any]:
    """La dernière suppression de la règle par le compte du script.

    Rend l'identifiant de la règle, ses directives, ses groupes et l'heure UTC,
    tels que le journal les a gardés au moment de la suppression.
    """
    # Requêtes faites de constantes du test et d'un entier lu dans la base.
    ligne = _sql(
        host,
        "select id, to_char(creationdate at time zone 'UTC', 'YYYY-MM-DD HH24:MI:SS') "  # noqa: S608
        f"from eventlog where eventtype = 'RuleDeleted' and principal = '{COMPTE}' "
        "order by id desc limit 1",
    )
    assert ligne, message(
        en=f"The event log holds no deletion by {COMPTE}: the lab is not ready. Run `dsoxlab reset`.",
        fr=f"Le journal ne contient aucune suppression par {COMPTE} : le lab n'est pas prêt. "
        "Jouez `dsoxlab reset`.",
    )
    numero, heure = ligne.split("|")
    # Le XML vient de la base de Rudder, écrit par Rudder lui-même.
    donnees = _sql(host, f"select data from eventlog where id = {int(numero)}")  # noqa: S608
    regle = ET.fromstring(donnees).find(".//rule")  # noqa: S314
    assert regle is not None, "eventlog sans <rule>"
    return {
        "id": regle.findtext("id"),
        "nom": regle.findtext("displayName"),
        "directives": {e.text for e in regle.findall("directiveIds/id")},
        "groupes": set(re.findall(r"group:[\w-]+", "".join(regle.find("targets").itertext()))),
        "heure": datetime.strptime(heure, "%Y-%m-%d %H:%M:%S").replace(tzinfo=UTC),
    }


def _exiger_la_regle(host, suppression) -> dict:
    """La règle restaurée, lue par l'API. Échoue en nommant ce qui manque."""
    regle = next((r for r in _regles(host) if r["id"] == suppression["id"]), None)
    if regle is None:
        homonyme = next((r for r in _regles(host) if r["displayName"] == REGLE), None)
        assert homonyme is None, message(
            en=f"A rule {REGLE!r} exists, but with a new id ({homonyme['id'] if homonyme else ''}). "
            f"It was created again, not restored: the deleted rule had the id {suppression['id']}. "
            "Delete this copy and restore the rule from Configurations > Change logs.",
            fr=f"Une règle {REGLE!r} existe, mais avec un nouvel identifiant "
            f"({homonyme['id'] if homonyme else ''}). Elle a été recréée, pas restaurée : la règle "
            f"supprimée avait l'identifiant {suppression['id']}. Supprimez cette copie et restaurez la "
            "règle depuis Configurations > Change logs.",
        )
        pytest.fail(
            message(
                en=f"The rule {REGLE!r} is still missing. Find its deletion in Configurations > Change logs, "
                "then restore its previous state.",
                fr=f"La règle {REGLE!r} manque toujours. Retrouvez sa suppression dans Configurations > "
                "Change logs, puis restaurez son état d'avant.",
            )
        )
    return regle


# ----------------------------------------------------------------------
# 1. La règle revient, avec l'identifiant qu'elle avait.
# ----------------------------------------------------------------------
def test_la_regle_revient_avec_son_identifiant(host, suppression):
    regle = _exiger_la_regle(host, suppression)
    assert regle["displayName"] == suppression["nom"], message(
        en=f"The rule {suppression['id']} is back, but named {regle['displayName']!r} "
        f"instead of {suppression['nom']!r}.",
        fr=f"La règle {suppression['id']} est revenue, mais s'appelle {regle['displayName']!r} "
        f"au lieu de {suppression['nom']!r}.",
    )
    assert regle.get("enabled"), message(
        en=f"The rule {REGLE!r} is back but disabled. It was enabled before its deletion.",
        fr=f"La règle {REGLE!r} est revenue mais désactivée. Elle était active avant sa suppression.",
    )


# ----------------------------------------------------------------------
# 2. Elle garde sa directive et son groupe.
# ----------------------------------------------------------------------
def test_la_regle_garde_sa_directive_et_son_groupe(host, suppression):
    regle = _exiger_la_regle(host, suppression)
    assert set(regle.get("directives") or []) == suppression["directives"], message(
        en=f"The rule {REGLE!r} is back without the directive it had. The narrowest restore, "
        "from Change logs, brings it back with its directive.",
        fr=f"La règle {REGLE!r} est revenue sans la directive qu'elle avait. La restauration la "
        "plus étroite, depuis Change logs, la ramène avec sa directive.",
    )
    groupes = set(re.findall(r"group:[\w-]+", json.dumps(regle.get("targets") or [])))
    assert groupes == suppression["groupes"], message(
        en=f"The rule {REGLE!r} is back, but does not target the group it had before.",
        fr=f"La règle {REGLE!r} est revenue, mais ne vise plus le groupe qu'elle avait avant.",
    )


# ----------------------------------------------------------------------
# 3. Le fichier de web-01.lab est réparé par un run.
# ----------------------------------------------------------------------
def test_le_fichier_de_web_01_est_repare(agent):
    # Le contrôle abîme d'abord le fichier : une correction à la main, sans la
    # règle, ne tient pas jusqu'au run suivant. Seule la règle revenue le répare.
    abime = agent.run(f"printf 'Consignes d exploitation\\nAstreinte : personne\\n' > {FICHIER}")
    if abime.rc != 0:
        # Un fichier qu'on ne peut pas réécrire garderait une correction faite
        # à la main : le contrôle passerait sans que la règle soit revenue.
        pytest.fail(
            message(
                en=f"The check cannot rewrite {FICHIER} on web-01.lab. "
                "Leave the file writable: Rudder must be able to repair it.",
                fr=f"Le contrôle ne peut pas réécrire {FICHIER} sur web-01.lab. "
                "Laissez le fichier modifiable : Rudder doit pouvoir le réparer.",
            )
        )
    contenu = ""
    for _ in range(6):
        agent.run("rudder agent update")
        agent.run("rudder agent run")
        contenu = agent.run(f"cat {FICHIER}").stdout.strip()
        if contenu == VOULU:
            return
    pytest.fail(
        message(
            en=f"{FICHIER} on {AGENT} still drifts after six runs. Is the rule {REGLE!r} back, "
            f"enabled, with its directive? Content found:\n{contenu}",
            fr=f"{FICHIER} dérive toujours sur {AGENT} après six runs. La règle {REGLE!r} est-elle "
            f"revenue, active, avec sa directive ? Contenu trouvé :\n{contenu}",
        )
    )


# ----------------------------------------------------------------------
# 4. Ce qui a été fait après la suppression est toujours là.
# ----------------------------------------------------------------------
def test_les_changements_suivants_sont_intacts(host, suppression):
    _exiger_la_regle(host, suppression)
    regles = {r["displayName"]: r for r in _regles(host)}
    assert BANNIERE in regles, message(
        en=f"The rule {BANNIERE!r}, created after the deletion, is gone. A broad restore "
        "(Rollback, Policy Backup) erases what came later: run `dsoxlab reset` and restore "
        "only the deleted rule.",
        fr=f"La règle {BANNIERE!r}, créée après la suppression, a disparu. Une restauration "
        "large (Rollback, Policy Backup) efface ce qui a suivi : jouez `dsoxlab reset` et ne "
        "restaurez que la règle supprimée.",
    )
    description = (regles.get(MESSAGE) or {}).get("shortDescription", "")
    assert description == DESCRIPTION, message(
        en=f"The description of {MESSAGE!r}, changed after the deletion, was lost "
        f"(found: {description!r}). Run `dsoxlab reset` and restore only the deleted rule.",
        fr=f"La description de {MESSAGE!r}, changée après la suppression, a été perdue "
        f"(trouvée : {description!r}). Jouez `dsoxlab reset` et ne restaurez que la règle supprimée.",
    )


# ----------------------------------------------------------------------
# 5. La réponse nomme l'auteur et l'heure (ou le commit).
# ----------------------------------------------------------------------
def _champs(texte: str) -> dict[str, str]:
    champs = {}
    for ligne in texte.splitlines():
        if "=" in ligne:
            cle, valeur = ligne.split("=", 1)
            champs[cle.strip().lower()] = valeur.strip()
    return champs


def _heure_lue(valeur: str, reference: datetime) -> datetime | None:
    for forme in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%H:%M:%S", "%H:%M"):
        try:
            lue = datetime.strptime(valeur, forme).replace(tzinfo=UTC)
        except ValueError:
            continue
        if not forme.startswith("%Y"):
            lue = lue.replace(year=reference.year, month=reference.month, day=reference.day)
        return lue
    return None


def test_la_reponse_nomme_l_auteur_et_l_heure(host, suppression):
    reponse = host.file(REPONSE)
    assert reponse.exists, message(
        en=f"{REPONSE} is missing on rudder.lab. Write in it `auteur=` and `heure=` (or `commit=`).",
        fr=f"{REPONSE} manque sur rudder.lab. Écrivez-y `auteur=` et `heure=` (ou `commit=`).",
    )
    champs = _champs(reponse.content_string)
    assert champs.get("auteur") == COMPTE, message(
        en=f"`auteur=` does not name who deleted the rule (found: {champs.get('auteur')!r}). "
        "Read the line « Rule … deleted » in Configurations > Change logs.",
        fr=f"`auteur=` ne nomme pas l'auteur de la suppression (trouvé : {champs.get('auteur')!r}). "
        "Lisez la ligne « Rule … deleted » dans Configurations > Change logs.",
    )
    if "heure" in champs:
        lue = _heure_lue(champs["heure"], suppression["heure"])
        assert lue is not None and abs(lue - suppression["heure"]) <= timedelta(minutes=1), message(
            en=f"`heure={champs['heure']}` is not the time of the deletion. Write it as shown in "
            "Change logs (UTC), in the form HH:MM.",
            fr=f"`heure={champs['heure']}` n'est pas l'heure de la suppression. Écrivez-la comme "
            "Change logs l'affiche (UTC), sous la forme HH:MM.",
        )
        return
    commit = champs.get("commit", "").lower()
    assert re.fullmatch(r"[0-9a-f]{7,40}", commit), message(
        en="The answer gives neither `heure=` nor a valid `commit=` (at least 7 hexadecimal characters).",
        fr="La réponse ne donne ni `heure=` ni un `commit=` valide (au moins 7 caractères hexadécimaux).",
    )
    journal = host.run(f"sudo -u rudder-webapp git -C {DEPOT} log --format='%H|%an|%s'").stdout
    voulus = [
        ligne.split("|")[0]
        for ligne in journal.splitlines()
        if ligne.split("|")[1:2] == [COMPTE] and suppression["id"] in ligne
    ]
    assert any(h.startswith(commit) for h in voulus), message(
        en=f"`commit={commit}` is not the commit of the deletion in {DEPOT}.",
        fr=f"`commit={commit}` n'est pas le commit de la suppression dans {DEPOT}.",
    )


# ----------------------------------------------------------------------
# 6. La sauvegarde contient les six fichiers, et chacun se relit.
# ----------------------------------------------------------------------
def _membres(host, archive: str) -> list[str]:
    res = host.run(f"tar -tzf {DOSSIER}/{archive}")
    assert res.rc == 0, message(
        en=f"{archive} cannot be read as a gzip tar archive: {res.stderr.strip()}",
        fr=f"{archive} ne se lit pas comme une archive tar compressée : {res.stderr.strip()}",
    )
    return res.stdout.splitlines()


def _contient(membres: list[str], suffixe: str) -> bool:
    return any(m.rstrip("/").endswith(suffixe) for m in membres)


def test_la_sauvegarde_est_complete(host, suppression):
    manquants = [f for f in FICHIERS if not host.file(f"{DOSSIER}/{f}").is_file]
    assert not manquants, message(
        en=f"{DOSSIER} lacks: {', '.join(manquants)}.",
        fr=f"Il manque dans {DOSSIER} : {', '.join(manquants)}.",
    )
    annuaire = host.run(f"tr -d '\\n ' < {DOSSIER}/annuaire.ldif").stdout
    assert f"ruleId={suppression['id']}" in annuaire, message(
        en="annuaire.ldif does not hold the restored rule: the backup was made before the "
        "restoration, or slapcat wrote nothing. Restore first, then back up.",
        fr="annuaire.ldif ne contient pas la règle restaurée : la sauvegarde a été faite avant la "
        "restauration, ou slapcat n'a rien écrit. Restaurez d'abord, sauvegardez ensuite.",
    )
    base = host.run(f"pg_restore -l {DOSSIER}/base.dump")
    assert base.rc == 0 and " TABLE " in base.stdout, message(
        en="base.dump cannot be read by `pg_restore -l`. Copy the base with `pg_dump -Fc rudder`.",
        fr="base.dump ne se relit pas avec `pg_restore -l`. Copiez la base avec `pg_dump -Fc rudder`.",
    )
    depot = _membres(host, "depot-et-cles.tar.gz")
    for suffixe in (f"rules/{suppression['id']}.xml", "ppkeys/localhost.priv"):
        assert _contient(depot, suffixe), message(
            en=f"depot-et-cles.tar.gz holds no {suffixe}. It must hold configuration-repository/ "
            "and cfengine-community/ppkeys/.",
            fr=f"depot-et-cles.tar.gz ne contient pas {suffixe}. Il doit contenir "
            "configuration-repository/ et cfengine-community/ppkeys/.",
        )
    reglages = _membres(host, "etc.tar.gz")
    for suffixe in ("etc/rudder-users.xml", "etc/rudder-passwords.conf"):
        assert _contient(reglages, suffixe), message(
            en=f"etc.tar.gz holds no {suffixe}: archive the whole /opt/rudder/etc.",
            fr=f"etc.tar.gz ne contient pas {suffixe} : archivez tout /opt/rudder/etc.",
        )
    assert not host.file(f"{DOSSIER}/apache-rudder.conf").is_symlink and "VirtualHost" in host.file(
        f"{DOSSIER}/apache-rudder.conf"
    ).content_string, message(
        en="apache-rudder.conf is not a copy of /etc/apache2/sites-available/rudder.conf.",
        fr="apache-rudder.conf n'est pas une copie de /etc/apache2/sites-available/rudder.conf.",
    )
    version = host.run("dpkg-query -W -f '${Version}' rudder-server").stdout.strip()
    assert version and version in host.file(f"{DOSSIER}/VERSION").content_string, message(
        en=f"VERSION does not give the Rudder version ({version}). Write it with `dpkg -l rudder-server`.",
        fr=f"VERSION ne donne pas la version de Rudder ({version}). Écrivez-la avec `dpkg -l rudder-server`.",
    )


# ----------------------------------------------------------------------
# 7. Seul root lit la sauvegarde.
# ----------------------------------------------------------------------
def test_seul_root_lit_la_sauvegarde(host):
    assert host.file(DOSSIER).is_directory, message(
        en=f"{DOSSIER} is missing.",
        fr=f"{DOSSIER} manque.",
    )
    chemins = host.run(
        f"find {DOSSIER} /root/sauvegarde-rudder.tar /root/sauvegarde-rudder.tar.gpg "
        "-maxdepth 1 -printf '%u %m %p\\n' 2>/dev/null"
    ).stdout.splitlines()
    ouverts = [
        ligne.split(" ", 2)[2]
        for ligne in chemins
        if ligne.split(" ")[0] != "root" or int(ligne.split(" ")[1], 8) & 0o077
    ]
    assert not ouverts, message(
        en="These files can be read by an account other than root: "
        f"{', '.join(ouverts)}. Set `umask 077` before creating them.",
        fr="Ces fichiers sont lisibles par un autre compte que root : "
        f"{', '.join(ouverts)}. Réglez `umask 077` avant de les créer.",
    )


# ----------------------------------------------------------------------
# 8. La copie chiffrée s'ouvre sur web-01.lab avec le mot de passe.
# ----------------------------------------------------------------------
def test_la_copie_chiffree_s_ouvre_sur_web_01(agent, suppression):
    assert agent.file(COPIE).is_file, message(
        en=f"{COPIE} is missing on {AGENT}. Copy the encrypted backup there.",
        fr=f"{COPIE} manque sur {AGENT}. Copiez-y la sauvegarde chiffrée.",
    )
    res = agent.run(
        "d=$(mktemp -d) && GNUPGHOME=$d gpg --batch --no-symkey-cache --pinentry-mode loopback "
        f"--passphrase {MOT_DE_PASSE} --decrypt {COPIE} 2>/dev/null | tar -tf -; "
        "s=$?; rm -rf $d; exit $s"
    )
    membres = res.stdout.splitlines()
    assert res.rc == 0 and membres, message(
        en=f"{COPIE} does not open with the password given in the statement, or is not a tar archive.",
        fr=f"{COPIE} ne s'ouvre pas avec le mot de passe donné dans l'énoncé, ou n'est pas une archive tar.",
    )
    manquants = [f for f in FICHIERS if f"sauvegarde-rudder/{f}" not in membres]
    assert not manquants, message(
        en=f"The encrypted copy lacks: {', '.join(manquants)}. Encrypt the archive of the whole "
        "sauvegarde-rudder/ folder.",
        fr=f"Il manque dans la copie chiffrée : {', '.join(manquants)}. Chiffrez l'archive de tout "
        "le dossier sauvegarde-rudder/.",
    )
    # La copie doit venir de la sauvegarde faite APRÈS la restauration : son
    # annuaire porte la règle revenue.
    annuaire = agent.run(
        "d=$(mktemp -d) && GNUPGHOME=$d gpg --batch --no-symkey-cache --pinentry-mode loopback "
        f"--passphrase {MOT_DE_PASSE} --decrypt {COPIE} 2>/dev/null "
        "| tar -xOf - sauvegarde-rudder/annuaire.ldif | tr -d '\\n '; rm -rf $d"
    ).stdout
    assert f"ruleId={suppression['id']}" in annuaire, message(
        en=f"The encrypted copy on {AGENT} does not hold the restored rule: it comes from a backup "
        "made before the restoration. Copy the backup made after it.",
        fr=f"La copie chiffrée de {AGENT} ne contient pas la règle restaurée : elle vient d'une "
        "sauvegarde faite avant la restauration. Copiez celle faite après.",
    )
