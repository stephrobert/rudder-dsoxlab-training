#!/usr/bin/env python3
"""controle_poste.py : la partie du contrôle jouée en root sur poste-rudder.lab.

test_functional.py l'envoie et lit sa sortie JSON (dernière ligne).

Action unique, `cas-de-test` : copie ~/pg_connexions de l'apprenant, puis joue
`rudderc test` deux fois, PostgreSQL retiré du poste avant chaque passage :

1. sur sa technique, telle quelle : le cas de test doit passer ;
2. sur une technique abîmée, où `${connexions}` est remplacé par le double de
   la valeur que donne le cas de test : il doit échouer.

PostgreSQL est retiré avant chaque passage, pour que le second ne profite pas
de ce que le premier a installé, et une dernière fois à la fin.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

SOURCE = "/home/ansible/pg_connexions"
TRAVAIL = "/root/.lab-controle/travail"
RUDDERC = "/usr/local/bin/rudderc"
BIBLIOTHEQUE = "/opt/rudder-lib/tree"
PARAMETRE = "connexions"


def _retirer_postgresql() -> None:
    paquets = subprocess.run(
        ["dpkg-query", "-W", "-f", "${Package} ${db:Status-Abbrev}\n"], check=False, capture_output=True, text=True
    ).stdout.splitlines()
    installes = [p.split()[0] for p in paquets if p.startswith("postgresql") and len(p.split()) > 1
                 and p.split()[1].startswith("i")]
    if shutil.which("pg_lsclusters"):
        for ligne in subprocess.run(["pg_lsclusters", "-h"], check=False, capture_output=True, text=True).stdout.splitlines():
            champs = ligne.split()
            if len(champs) >= 2:
                subprocess.run(["pg_dropcluster", "--stop", champs[0], champs[1]], check=False, capture_output=True)
    if installes:
        subprocess.run(["apt-get", "purge", "-y", "-q", *installes], check=False, capture_output=True,
                       env={**os.environ, "DEBIAN_FRONTEND": "noninteractive"})
    for dossier in ("/etc/postgresql", "/etc/postgresql-common", "/var/lib/postgresql"):
        shutil.rmtree(dossier, ignore_errors=True)


def _tester(dossier: str) -> dict:
    _retirer_postgresql()
    bibliotheque = tempfile.mkdtemp(prefix="lib-", dir=TRAVAIL)
    shutil.rmtree(bibliotheque)
    shutil.copytree(BIBLIOTHEQUE, bibliotheque)
    res = subprocess.run([RUDDERC, "-d", dossier, "test", "-l", bibliotheque], check=False, capture_output=True, text=True)
    return {"rc": res.returncode, "sortie": (res.stdout + res.stderr)[-500:]}


def _autre_valeur(tests: str) -> str:
    m = re.search(rf"^\s+{PARAMETRE}:\s*[\"']?([^\"'\s]+)", tests, re.MULTILINE)
    if m and m.group(1).isdigit():
        return str(int(m.group(1)) * 2)
    return (m.group(1) if m else "50") + "0"


def cas_de_test() -> dict:
    r: dict = {}
    if not os.path.isfile(f"{SOURCE}/technique.yml"):
        r["absent"] = True
        return r
    shutil.rmtree(TRAVAIL, ignore_errors=True)
    os.makedirs(TRAVAIL, mode=0o700)
    dossier = f"{TRAVAIL}/pg_connexions"
    shutil.copytree(SOURCE, dossier, ignore=shutil.ignore_patterns("target", ".git"))
    tests = ""
    if os.path.isdir(f"{dossier}/tests"):
        for nom in sorted(os.listdir(f"{dossier}/tests")):
            if nom.endswith((".yml", ".yaml")):
                with open(f"{dossier}/tests/{nom}", encoding="utf-8") as f:
                    tests += f.read() + "\n"
    r["tests"] = bool(tests.strip())
    with open(f"{dossier}/technique.yml", encoding="utf-8") as f:
        juste = f.read()
    r["emploie_le_parametre"] = "${" + PARAMETRE + "}" in juste
    r["juste"] = _tester(dossier)
    if r["emploie_le_parametre"]:
        with open(f"{dossier}/technique.yml", "w", encoding="utf-8") as f:
            f.write(juste.replace("${" + PARAMETRE + "}", _autre_valeur(tests)))
        r["abimee"] = _tester(dossier)
    _retirer_postgresql()
    shutil.rmtree(TRAVAIL, ignore_errors=True)
    return r


def main() -> int:
    if sys.argv[1:] != ["cas-de-test"]:
        print(json.dumps({"erreur": f"action inconnue : {sys.argv[1:]}"}))
        return 0
    try:
        resultat = cas_de_test()
    except (OSError, subprocess.SubprocessError, ValueError, KeyError) as e:
        resultat = {"erreur": f"{type(e).__name__}: {e}"}
    print(json.dumps(resultat))
    return 0


if __name__ == "__main__":
    sys.exit(main())
