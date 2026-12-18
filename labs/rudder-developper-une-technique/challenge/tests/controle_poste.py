#!/usr/bin/env python3
"""controle_poste.py : la partie du contrôle jouée en root sur poste-rudder.lab.

test_functional.py l'envoie à chaque passage et lit sa sortie JSON (dernière
ligne). Il parle à la forge avec le jeton de l'apprenant, et au serveur avec
les jetons rangés par le setup dans /root/.lab-controle/ (controle en
écriture, lecture en lecture seule, depot pour la recherche dans
l'historique). Aucun jeton n'est jamais écrit sur la sortie.

Actions :
- livraison V : lit `livraison` sur un clone neuf, retrouve le dernier commit
  qui a modifié memcached_lab/technique.yml ou memcached_lab/resources/,
  compare son contenu construit à celui que sert le serveur en version V,
  cherche un pipeline réussi sur ce commit ou un suivant, puis rejoue check et
  test sur la pointe de `livraison` et sur deux techniques abîmées ;
- copie : recrée le dépôt apprenant/controle-lab, copie de apprenant/techniques
  (branches et étiquettes), avec le secret RUDDER_DEPOT en écriture ;
- branche-puis-main N1 N2 : contrôle 5 ;
- meme-numero N : contrôle 6 ;
- lecture-seule N : contrôle 7 ;
- nettoyer : supprime la copie ;
- jeton : contrôle 8.
"""

from __future__ import annotations

import io
import json
import os
import re
import shutil
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile

FORGE = "http://localhost:3000"
API_FORGE = f"{FORGE}/api/v1"
DEPOT = "apprenant/techniques"
COPIE = "apprenant/controle-lab"
# Nom de la variable secrète de la forge que lit le job de dépôt.
VARIABLE_FORGE = "RUDDER_DEPOT"
TECHNIQUE = "memcached_lab"
AUTRE = "motd_lab"
RUDDER = "https://rudder.lab/rudder/api/latest"
RUDDERC = "/usr/local/bin/rudderc"
BIBLIOTHEQUE = "/opt/rudder-lib/tree"
JETONS = "/root/.lab-controle"
TRAVAIL = "/root/.lab-controle/travail"
SESSION = "/home/ansible"


def _lire(chemin: str) -> str:
    with open(chemin, encoding="utf-8") as f:
        return f.read().strip()


def _forge(methode: str, chemin: str, corps: dict | None = None) -> tuple[int, object]:
    donnees = json.dumps(corps).encode() if corps is not None else None
    requete = urllib.request.Request(f"{API_FORGE}{chemin}", data=donnees, method=methode)
    requete.add_header("Authorization", f"token {_lire('/etc/forgejo/jeton-apprenant')}")
    requete.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(requete, timeout=30) as reponse:
            texte = reponse.read().decode()
            return reponse.status, json.loads(texte) if texte.strip().startswith(("{", "[")) else texte
    except urllib.error.HTTPError as erreur:
        return erreur.code, erreur.read().decode(errors="replace")


def _rudder(chemin: str, jeton: str = "controle") -> bytes:
    requete = urllib.request.Request(f"{RUDDER}{chemin}")
    requete.add_header("X-API-Token", _lire(f"{JETONS}/{jeton}"))
    contexte = ssl.create_default_context()
    contexte.check_hostname = False
    contexte.verify_mode = ssl.CERT_NONE
    with urllib.request.urlopen(requete, timeout=60, context=contexte) as reponse:
        return reponse.read()


def _env_git() -> dict[str, str]:
    env = dict(os.environ)
    env.update({
        "GIT_CONFIG_COUNT": "2",
        "GIT_CONFIG_KEY_0": "http.extraHeader",
        "GIT_CONFIG_VALUE_0": f"Authorization: token {_lire('/etc/forgejo/jeton-apprenant')}",
        "GIT_CONFIG_KEY_1": "safe.directory",
        "GIT_CONFIG_VALUE_1": "*",
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_AUTHOR_NAME": "Contrôle du lab", "GIT_AUTHOR_EMAIL": "controle@poste-rudder.lab",
        "GIT_COMMITTER_NAME": "Contrôle du lab", "GIT_COMMITTER_EMAIL": "controle@poste-rudder.lab",
    })
    return env


def _git(dossier: str, *args: str, verifier: bool = True) -> str:
    res = subprocess.run(["git", "-C", dossier, *args], check=False, capture_output=True, text=True, env=_env_git())
    if verifier and res.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} : {res.stderr.strip()[-300:]}")
    return res.stdout.strip()


def _cloner(depot: str, branche: str | None = None) -> str:
    dossier = tempfile.mkdtemp(prefix="clone-", dir=TRAVAIL)
    args = ["clone", "-q"]
    if branche:
        args += ["-b", branche]
    res = subprocess.run(["git", *args, f"{FORGE}/{depot}.git", dossier], check=False, capture_output=True, text=True,
                         env=_env_git())
    if res.returncode != 0:
        raise RuntimeError(f"clone de {depot} ({branche}) : {res.stderr.strip()[-300:]}")
    return dossier


def _version(texte: str) -> str:
    trouve = re.search(r"^version:\s*['\"]?([0-9][0-9.]*)['\"]?\s*$", texte, re.M)
    return trouve.group(1) if trouve else ""


def _poser_version(chemin: str, version: str, suffixe: str | None = None) -> None:
    with open(chemin, encoding="utf-8") as f:
        texte = f.read()
    texte = re.sub(r"^version:.*$", f'version: "{version}"', texte, count=1, flags=re.M)
    if suffixe:
        def nommer(m: re.Match[str]) -> str:
            nom = m.group(1).strip().strip("'\"").replace('"', "'")
            return f'name: "{nom} ({suffixe})"'
        texte = re.sub(r"^name:\s*(.*)$", nommer, texte, count=1, flags=re.M)
    with open(chemin, "w", encoding="utf-8") as f:
        f.write(texte)


def _rudderc(dossier: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([RUDDERC, "-d", dossier, *args], check=False, capture_output=True, text=True)


def _bibliotheque() -> str:
    copie = tempfile.mkdtemp(prefix="lib-", dir=TRAVAIL)
    shutil.rmtree(copie)
    shutil.copytree(BIBLIOTHEQUE, copie)
    return copie


def _construire(dossier: str, sortie: str) -> str:
    res = _rudderc(dossier, "build", "-o", sortie, "-l", BIBLIOTHEQUE)
    return "" if res.returncode == 0 else (res.stdout + res.stderr)[-400:]


def _construire_le_serveur(technique: str, version: str) -> str | None:
    """Construit la version servie par le serveur ; None si elle est absente."""
    archive = _rudder(f"/archives/export?techniques={technique}/{version}")
    if not archive:
        return None
    dossier = tempfile.mkdtemp(prefix="serveur-", dir=TRAVAIL)
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        z.extractall(dossier)
    source = f"{dossier}/archive/techniques/ncf_techniques/{technique}/{version}"
    sortie = f"{dossier}/construit"
    erreur = _construire(source, sortie)
    if erreur:
        raise RuntimeError(f"construction de la {version} du serveur : {erreur}")
    return sortie


def _differences(a: str, b: str) -> str:
    res = subprocess.run(["diff", "-r", a, b], check=False, capture_output=True, text=True)
    return res.stdout[-600:]


def _runs(depot: str) -> list[dict]:
    runs: list[dict] = []
    for page in range(1, 6):
        code, corps = _forge("GET", f"/repos/{depot}/actions/runs?limit=50&page={page}")
        if code != 200 or not isinstance(corps, dict):
            break
        lot = corps.get("workflow_runs") or []
        runs += lot
        if len(lot) < 50:
            break
    return runs


def _attendre_run(depot: str, sha: str, delai: int = 420) -> dict:
    """Attend la fin du run de ce commit. {'statut': ..., 'jobs': [...]}"""
    debut = time.time()
    while time.time() - debut < delai:
        trouves = [r for r in _runs(depot) if r.get("commit_sha") == sha]
        if trouves and all(r["status"] in ("success", "failure", "cancelled", "skipped") for r in trouves):
            statut = "success" if all(r["status"] in ("success", "skipped") for r in trouves) else "failure"
            jobs = []
            for r in trouves:
                code, corps = _forge("GET", f"/repos/{depot}/actions/runs/{r['id']}/jobs")
                if code == 200 and isinstance(corps, list):
                    jobs += [{"nom": j["name"], "statut": j["status"]} for j in corps]
            return {"statut": statut, "jobs": jobs, "duree": round(time.time() - debut)}
        if not trouves and time.time() - debut > 60:
            return {"statut": "aucun", "jobs": [], "duree": round(time.time() - debut)}
        time.sleep(4)
    return {"statut": "trop-long", "jobs": [], "duree": delai}


def _autre_valeur(tests: str, parametre: str) -> str:
    """Une valeur valide, mais différente de celle que donne le test.

    Une valeur absurde (7 connexions) empêche memcached de démarrer : le test
    échouerait alors pour une autre raison que la bonne. Le double de la valeur
    du test reste valide et ne peut pas passer un contrôle qui la lit.
    """
    m = re.search(rf"^\s+{re.escape(parametre)}:\s*[\"']?([^\"'\s]+)", tests, re.MULTILINE)
    if m and m.group(1).isdigit():
        return str(int(m.group(1)) * 2)
    return (m.group(1) if m else "valeur") + "0"


# ----------------------------------------------------------------------
def livraison(version: str) -> dict:
    r: dict = {"version": version}
    clone = _cloner(DEPOT, "livraison")
    chemins = [f"{TECHNIQUE}/technique.yml", f"{TECHNIQUE}/resources"]
    commit = _git(clone, "log", "-1", "--format=%H", "--", *chemins)
    r["commit"] = commit
    if not commit:
        return r
    r["version_du_commit"] = _version(_git(clone, "show", f"{commit}:{TECHNIQUE}/technique.yml"))
    suivants = _git(clone, "rev-list", "--ancestry-path", f"{commit}..HEAD").split()
    candidats = set(suivants) | {commit}
    runs = [x for x in _runs(DEPOT) if x.get("commit_sha") in candidats and x.get("prettyref") == "livraison"]
    r["runs"] = sorted({x["status"] for x in runs})
    r["pipeline_reussi"] = any(x["status"] == "success" for x in runs)

    # Le contenu servi par le serveur dans cette version, contre celui du commit.
    ancien = tempfile.mkdtemp(prefix="commit-", dir=TRAVAIL)
    archive = subprocess.run(["git", "-C", clone, "archive", commit, TECHNIQUE], capture_output=True,
                             env=_env_git(), check=True).stdout
    subprocess.run(["tar", "-x", "-C", ancien], input=archive, check=True)
    depot_construit = f"{ancien}/.construit"
    r["erreur_construction"] = _construire(f"{ancien}/{TECHNIQUE}", depot_construit)
    serveur_construit = _construire_le_serveur(TECHNIQUE, version)
    r["serveur_a_la_version"] = serveur_construit is not None
    if serveur_construit and not r["erreur_construction"]:
        r["differences"] = _differences(serveur_construit, depot_construit)
        r["meme_contenu"] = r["differences"] == ""

    # Contrôle 3 : check et test sur la pointe de livraison, puis deux techniques abîmées.
    dossier = f"{clone}/{TECHNIQUE}"
    res = _rudderc(dossier, "check", "-l", BIBLIOTHEQUE)
    r["check"] = {"rc": res.returncode, "sortie": (res.stdout + res.stderr)[-500:]}
    res = _rudderc(dossier, "test", "-l", _bibliotheque())
    r["test"] = {"rc": res.returncode, "sortie": (res.stdout + res.stderr)[-500:]}
    with open(f"{dossier}/technique.yml", encoding="utf-8") as f:
        juste = f.read()
    r["abimees"] = {}
    tests = ""
    if os.path.isdir(f"{dossier}/tests"):
        for nom in sorted(os.listdir(f"{dossier}/tests")):
            with open(f"{dossier}/tests/{nom}", encoding="utf-8") as f:
                tests += f.read() + "\n"
    for parametre in sorted(set(re.findall(r"\$\{(\w+)\}", juste))):
        abimee = juste.replace("${" + parametre + "}", _autre_valeur(tests, parametre))
        with open(f"{dossier}/technique.yml", "w", encoding="utf-8") as f:
            f.write(abimee)
        res = _rudderc(dossier, "test", "-l", _bibliotheque())
        r["abimees"][parametre] = res.returncode
    with open(f"{dossier}/technique.yml", "w", encoding="utf-8") as f:
        f.write(juste)
    # Remettre memcached du poste dans l'état que donne la technique juste.
    _rudderc(dossier, "test", "-l", _bibliotheque())
    return r


def copie() -> dict:
    _forge("DELETE", f"/repos/{COPIE}")
    code, corps = _forge("POST", "/user/repos", {"name": COPIE.split("/")[1], "private": True})
    if code != 201:
        raise RuntimeError(f"création de la copie : HTTP {code} {str(corps)[:200]}")
    code, _ = _forge("PUT", f"/repos/{COPIE}/actions/secrets/{VARIABLE_FORGE}", {"data": _lire(f"{JETONS}/controle")})
    if code not in (201, 204):
        raise RuntimeError(f"secret de la copie : HTTP {code}")
    miroir = tempfile.mkdtemp(prefix="miroir-", dir=TRAVAIL)
    subprocess.run(["git", "clone", "-q", "--mirror", f"{FORGE}/{DEPOT}.git", miroir], check=True,
                   capture_output=True, env=_env_git())
    # Pousser la copie déclenche des pipelines : on attend qu'ils finissent.
    _git(miroir, "push", "-q", "--mirror", f"{FORGE}/{COPIE}.git")
    shas = {_git(miroir, "rev-parse", b) for b in ("livraison", "main")}
    for sha in shas:
        _attendre_run(COPIE, sha)
    return {"branches": _git(miroir, "branch", "--format=%(refname:short)").split()}


def _pousser(clone: str, branche: str, message: str) -> dict:
    _git(clone, "add", "-A")
    _git(clone, "commit", "-q", "-m", message)
    _git(clone, "push", "-q", "origin", f"HEAD:refs/heads/{branche}")
    return _attendre_run(COPIE, _git(clone, "rev-parse", "HEAD"))


def branche_puis_main(n1: str, n2: str) -> dict:
    clone = _cloner(COPIE, "livraison")
    _git(clone, "switch", "-q", "-c", "essai-controle")
    _poser_version(f"{clone}/{TECHNIQUE}/technique.yml", n1)
    r = {"branche": _pousser(clone, "essai-controle", f"Essai du contrôle {n1}")}
    _git(clone, "fetch", "-q", "origin", "main")
    _git(clone, "switch", "-q", "-c", "vers-main", "origin/main")
    shutil.rmtree(f"{clone}/{TECHNIQUE}")
    _git(clone, "checkout", "livraison", "--", TECHNIQUE)
    _poser_version(f"{clone}/{TECHNIQUE}/technique.yml", n2)
    r["main"] = _pousser(clone, "main", f"Essai du contrôle {n2}")
    return r


def meme_numero(n: str) -> dict:
    clone = _cloner(COPIE, "livraison")
    fichier = f"{clone}/{TECHNIQUE}/technique.yml"
    _poser_version(fichier, n, "contrôle a")
    construit_a = tempfile.mkdtemp(prefix="a-", dir=TRAVAIL) + "/c"
    _construire(f"{clone}/{TECHNIQUE}", construit_a)
    r = {"premier": _pousser(clone, "livraison", f"Contrôle : {n}")}
    serveur = _construire_le_serveur(TECHNIQUE, n)
    r["premier_sur_le_serveur"] = serveur is not None and _differences(serveur, construit_a) == ""
    _poser_version(fichier, n, "contrôle b")
    r["second"] = _pousser(clone, "livraison", f"Contrôle : {n} changée")
    serveur = _construire_le_serveur(TECHNIQUE, n)
    r["serveur_garde_le_premier"] = serveur is not None and _differences(serveur, construit_a) == ""
    return r


def lecture_seule(n: str) -> dict:
    code, _ = _forge("PUT", f"/repos/{COPIE}/actions/secrets/{VARIABLE_FORGE}", {"data": _lire(f"{JETONS}/lecture")})
    if code not in (201, 204):
        raise RuntimeError(f"secret en lecture seule : HTTP {code}")
    clone = _cloner(COPIE, "livraison")
    _poser_version(f"{clone}/{TECHNIQUE}/technique.yml", n, "contrôle c")
    r = {"run": _pousser(clone, "livraison", f"Contrôle : {n} en lecture seule")}
    r["sur_le_serveur"] = _construire_le_serveur(TECHNIQUE, n) is not None
    return r


def nettoyer() -> dict:
    code, _ = _forge("DELETE", f"/repos/{COPIE}")
    return {"suppression": code}


def jeton() -> dict:
    # Le jeton de ~/.rudder-jeton est celui que l'apprenant manipule (il en fait
    # le secret du cours) ; celui du secret RUDDER_DEPOT posé par le setup aussi.
    valeurs = [_lire(f"{JETONS}/depot")]
    session = f"{SESSION}/.rudder-jeton"
    if os.path.isfile(session):
        valeurs.append(_lire(session).split(":", 1)[-1].strip())
    valeurs = [v for v in valeurs if len(v) >= 16]
    trouve: list[str] = []
    miroir = tempfile.mkdtemp(prefix="historique-", dir=TRAVAIL)
    subprocess.run(["git", "clone", "-q", "--mirror", f"{FORGE}/{DEPOT}.git", miroir], check=True,
                   capture_output=True, env=_env_git())
    for nom, dossier in (("forge", miroir), ("~/techniques", f"{SESSION}/techniques")):
        if nom != "forge" and not os.path.isdir(f"{dossier}/.git"):
            continue
        res = subprocess.run(["git", "-C", dossier, "log", "-p", "--all"],
                             check=False, capture_output=True, text=True, env=_env_git())
        if any(v in res.stdout for v in valeurs):
            trouve.append(nom)
    return {"trouve_dans": trouve}


def main() -> int:
    os.makedirs(TRAVAIL, mode=0o700, exist_ok=True)
    action, args = sys.argv[1], sys.argv[2:]
    actions = {
        "livraison": lambda: livraison(args[0]),
        "copie": copie,
        "branche-puis-main": lambda: branche_puis_main(args[0], args[1]),
        "meme-numero": lambda: meme_numero(args[0]),
        "lecture-seule": lambda: lecture_seule(args[0]),
        "nettoyer": nettoyer,
        "jeton": jeton,
    }
    try:
        resultat = actions[action]()
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, IndexError) as erreur:
        resultat = {"erreur": f"{type(erreur).__name__}: {erreur}"}
    finally:
        shutil.rmtree(TRAVAIL, ignore_errors=True)
    print(json.dumps(resultat, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
