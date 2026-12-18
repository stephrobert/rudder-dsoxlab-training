"""test_functional.py : rudder-verifier-et-tester-une-technique

Le contrôle ne lit pas le dossier de travail : il clone le dépôt ~/annonce de
poste-rudder.lab dans un dossier neuf, donc seul ce qui est commité compte.
Avant chaque passage, il remet lighttpd à neuf : il retire tout fichier ajouté
dans conf-enabled, puis redémarre le service.

1. La technique se construit, avec l'id et le paramètre demandés.
2. Jouée avec une valeur tirée au hasard, elle la fait annoncer par lighttpd.
3. Le cas de l'apprenant, tests/annonce.yml, passe sur sa technique.
4. Le même cas échoue sur deux techniques abîmées gardées par le contrôle :
   une qui écrit le fichier sans relancer lighttpd, une qui ne fait rien.
5. Après le cas de l'apprenant, le fichier n'existe plus et lighttpd annonce
   son nom d'origine.

Les contrôles 4 et 5 ne comptent que si le 3 passe : un cas cassé échoue
aussi sur les techniques abîmées, et ne laisse rien sur la machine.
"""

from __future__ import annotations

import random
import time
import uuid
from typing import Any

import pytest
import yaml

from conftest import lab_host, message

POSTE = "poste-rudder.lab"
DEPOT = "/home/ansible/annonce"
BIBLIOTHEQUE = "/opt/rudder-lib/tree"
DOSSIER_CONF = "/etc/lighttpd/conf-enabled"
FICHIER = f"{DOSSIER_CONF}/90-nom.conf"
CONF_ORIGINE = "99-unconfigured.conf"
ID_TECHNIQUE = "nom_annonce"
PARAMETRE = "nom_serveur"
CAS = "annonce"

_ENTETE = (
    "id: nom_annonce\n"
    "name: Technique abîmée\n"
    'version: "1.0"\n'
    "params:\n"
    "  - name: nom_serveur\n"
    "items:\n"
)

# Écrit le bon fichier, avec les bons droits, mais ne relance pas lighttpd.
SANS_RELANCE = _ENTETE + (
    "  - name: Écrire le nom annoncé\n"
    "    method: file_content\n"
    "    params:\n"
    f"      path: {FICHIER}\n"
    "      lines: 'server.tag = \"${nom_serveur}\"'\n"
    '      enforce: "true"\n'
    "  - name: Rendre le fichier lisible\n"
    "    method: permissions\n"
    "    params:\n"
    f"      path: {FICHIER}\n"
    '      mode: "644"\n'
    "      owner: root\n"
    "      group: root\n"
)

# Ne touche à rien : lighttpd est déjà installé.
QUI_NE_FAIT_RIEN = _ENTETE + (
    "  - name: lighttpd est installé\n"
    "    method: package_present\n"
    "    params:\n"
    "      name: lighttpd\n"
)


class Banc:
    """Un clone neuf du dépôt, et les passages de `rudderc test` qu'on y joue."""

    def __init__(self, poste: Any) -> None:
        self.poste = poste
        self.clone = f"/tmp/controle-{uuid.uuid4().hex[:8]}"
        self.erreur_clone = ""
        res = poste.run(
            f"runuser -u ansible -- git clone -q {DEPOT} {self.clone}"
            f" && chmod -R go-w {self.clone}"
        )
        if res.rc != 0:
            self.erreur_clone = (res.stderr or res.stdout).strip()
        self.technique_apprenant = self.lire("technique.yml")

    def executer(self, commande: str) -> tuple[int, str]:
        """Rend (code, sortie) d'une commande, quel que soit son code.

        testinfra prend un code 255 pour une coupure SSH et lève : le code
        passe donc par la sortie.
        """
        res = self.poste.run(f"{{ {commande} ; }} 2>&1; echo \"__rc=$?\"")
        texte, _, code = res.stdout.rpartition("__rc=")
        return (int(code.strip()) if code.strip().isdigit() else -1), texte

    def lire(self, chemin: str) -> str | None:
        res = self.poste.run(f"cat {self.clone}/{chemin}")
        return res.stdout if res.rc == 0 else None

    def ecrire(self, chemin: str, contenu: str) -> None:
        self.poste.run(f"mkdir -p $(dirname {self.clone}/{chemin})")
        self.poste.run(f"cat > {self.clone}/{chemin} <<'FIN_CONTROLE'\n{contenu}FIN_CONTROLE")

    def construire(self) -> tuple[int, str]:
        return self.executer(f"umask 022; cd {self.clone} && rudderc build -l {BIBLIOTHEQUE}")

    def tester(self, cas: str) -> tuple[int, str]:
        code, sortie = self.executer(
            f"umask 022; cd {self.clone} && rudderc test -l {BIBLIOTHEQUE} {cas}"
        )
        return code, sortie[-1500:]

    def nom_annonce(self) -> str:
        """L'en-tête Server de lighttpd. Attend qu'il réponde après un redémarrage."""
        valeur = ""
        for _ in range(15):
            valeur = self.poste.run(
                "curl -s -o /dev/null -w '%header{server}' http://localhost/"
            ).stdout.strip()
            if valeur:
                return valeur
            time.sleep(1)
        return valeur

    def fichiers_ajoutes(self) -> list[str]:
        res = self.poste.run(f"ls -1A {DOSSIER_CONF}")
        return [f for f in res.stdout.split() if f != CONF_ORIGINE]

    def remettre_a_neuf(self) -> None:
        """Retire les fichiers ajoutés et redémarre lighttpd.

        systemd refuse plus de 5 démarrages en 10 secondes, et le contrôle en
        enchaîne : `reset-failed` remet ce compteur à zéro. lighttpd tombe
        aussi s'il reçoit un rechargement juste après son démarrage : on lui
        laisse 2 secondes une fois qu'il répond.
        """
        self.poste.run(
            f"find {DOSSIER_CONF} -mindepth 1 ! -name {CONF_ORIGINE} -delete;"
            " systemctl reset-failed lighttpd; systemctl restart lighttpd"
        )
        self.nom_annonce()
        time.sleep(2)

    def retirer(self) -> None:
        self.remettre_a_neuf()
        self.poste.run(f"rm -rf {self.clone}")


@pytest.fixture(scope="module")
def banc() -> Any:
    b = Banc(lab_host(POSTE))
    yield b
    b.retirer()


@pytest.fixture(scope="module")
def resultats(banc: Banc) -> dict[str, Any]:
    """Tous les passages, joués une seule fois pour tous les tests."""
    valeur = f"controle-{random.randint(1000, 9999)}"  # noqa: S311 - une valeur de test
    r: dict[str, Any] = {"valeur": valeur}
    if banc.erreur_clone or banc.technique_apprenant is None:
        return r
    banc.remettre_a_neuf()
    r["origine"] = banc.nom_annonce()

    # 2. La promesse, avec une valeur choisie par le contrôle.
    banc.ecrire(
        "tests/controle.yml",
        f"params:\n  {PARAMETRE}: '{valeur}'\ncheck:\n  - sh: 'true'\n",
    )
    r["promesse"] = banc.tester("controle")
    r["annonce_promesse"] = banc.nom_annonce()

    # 3 et 5. Le cas de l'apprenant, sur sa technique.
    banc.remettre_a_neuf()
    r["cas_apprenant"] = banc.tester(CAS)
    time.sleep(1)
    r["apres_ajoutes"] = banc.fichiers_ajoutes()
    r["apres_annonce"] = banc.nom_annonce()

    # 4. Le même cas sur les deux techniques abîmées.
    for nom, technique in (("sans_relance", SANS_RELANCE), ("rien", QUI_NE_FAIT_RIEN)):
        banc.remettre_a_neuf()
        banc.ecrire("technique.yml", technique)
        r[nom] = banc.tester(CAS)
    banc.ecrire("technique.yml", banc.technique_apprenant)
    return r


def _exiger_technique(banc: Banc) -> None:
    assert not banc.erreur_clone, message(
        en=f"Could not clone {DEPOT} on poste-rudder.lab: {banc.erreur_clone}",
        fr=f"Impossible de cloner {DEPOT} sur poste-rudder.lab : {banc.erreur_clone}",
    )
    assert banc.technique_apprenant is not None, message(
        en="No technique.yml is committed in ~/annonce.",
        fr="Aucun technique.yml n'est commité dans ~/annonce.",
    )


def _exiger_cas_vert(banc: Banc, resultats: dict[str, Any]) -> None:
    _exiger_technique(banc)
    code, _ = resultats["cas_apprenant"]
    assert code == 0, message(
        en="tests/annonce.yml does not pass on your technique yet. Fix that first: this check depends on it.",
        fr="tests/annonce.yml ne passe pas encore sur votre technique. Corrigez d'abord ce point : ce contrôle en dépend.",
    )


def test_la_technique_commitee_se_construit(banc: Banc) -> None:
    _exiger_technique(banc)
    code, sortie = banc.construire()
    assert code == 0, message(
        en=f"`rudderc build` fails on the committed technique:\n{sortie[-1500:]}",
        fr=f"`rudderc build` échoue sur la technique commitée :\n{sortie[-1500:]}",
    )
    technique = yaml.safe_load(banc.technique_apprenant or "") or {}
    assert technique.get("id") == ID_TECHNIQUE, message(
        en=f"The technique id is {technique.get('id')!r}, the brief asks for {ID_TECHNIQUE!r}.",
        fr=f"L'id de la technique vaut {technique.get('id')!r}, l'énoncé demande {ID_TECHNIQUE!r}.",
    )
    noms = [p.get("name") for p in technique.get("params") or [] if isinstance(p, dict)]
    assert PARAMETRE in noms, message(
        en=f"The technique declares no parameter named {PARAMETRE} (found: {noms}).",
        fr=f"La technique ne déclare aucun paramètre nommé {PARAMETRE} (trouvés : {noms}).",
    )


def test_lighttpd_annonce_la_valeur_choisie(banc: Banc, resultats: dict[str, Any]) -> None:
    _exiger_technique(banc)
    code, sortie = resultats["promesse"]
    assert code == 0, message(
        en=f"`rudderc test` fails with nom_serveur = {resultats['valeur']}:\n{sortie}",
        fr=f"`rudderc test` échoue avec nom_serveur = {resultats['valeur']} :\n{sortie}",
    )
    assert resultats["annonce_promesse"] == resultats["valeur"], message(
        en=(
            f"After a run with nom_serveur = {resultats['valeur']}, lighttpd announces "
            f"{resultats['annonce_promesse'] or 'nothing'} in its Server header. "
            "Ask the service, not the file."
        ),
        fr=(
            f"Après un passage avec nom_serveur = {resultats['valeur']}, lighttpd annonce "
            f"{resultats['annonce_promesse'] or 'rien'} dans son en-tête Server. "
            "Interrogez le service, pas le fichier."
        ),
    )


def test_votre_test_passe_sur_votre_technique(banc: Banc, resultats: dict[str, Any]) -> None:
    _exiger_technique(banc)
    code, sortie = resultats["cas_apprenant"]
    assert code == 0, message(
        en=f"`rudderc test {CAS}` fails on your technique, from a fresh lighttpd:\n{sortie}",
        fr=f"`rudderc test {CAS}` échoue sur votre technique, lighttpd remis à neuf :\n{sortie}",
    )


def test_votre_test_refuse_les_techniques_abimees(banc: Banc, resultats: dict[str, Any]) -> None:
    _exiger_cas_vert(banc, resultats)
    passent = []
    if resultats["sans_relance"][0] == 0:
        passent.append(
            (
                "one that writes the right file but never reloads lighttpd",
                "une qui écrit le bon fichier mais ne relance jamais lighttpd",
            )
        )
    if resultats["rien"][0] == 0:
        passent.append(("one that changes nothing", "une qui ne change rien"))
    assert not passent, message(
        en="tests/annonce.yml still passes on broken techniques: " + "; ".join(p[0] for p in passent) + ".",
        fr="tests/annonce.yml passe encore sur des techniques abîmées : " + " ; ".join(p[1] for p in passent) + ".",
    )


def test_votre_test_rend_la_machine_comme_avant(banc: Banc, resultats: dict[str, Any]) -> None:
    _exiger_cas_vert(banc, resultats)
    restes = resultats["apres_ajoutes"]
    assert not restes, message(
        en=f"After tests/annonce.yml, {DOSSIER_CONF} still holds: {', '.join(restes)}.",
        fr=f"Après tests/annonce.yml, {DOSSIER_CONF} contient encore : {', '.join(restes)}.",
    )
    assert resultats["apres_annonce"] == resultats["origine"], message(
        en=(
            f"After tests/annonce.yml, lighttpd announces {resultats['apres_annonce'] or 'nothing'} "
            f"instead of {resultats['origine']}. The file is gone, but the service still runs with it."
        ),
        fr=(
            f"Après tests/annonce.yml, lighttpd annonce {resultats['apres_annonce'] or 'rien'} "
            f"au lieu de {resultats['origine']}. Le fichier est parti, mais le service tourne encore avec."
        ),
    )
