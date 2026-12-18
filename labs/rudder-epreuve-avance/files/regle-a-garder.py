#!/usr/bin/env python3
"""Note une règle et exporte son archive, avant que le setup la supprime.

Usage : regle-a-garder.py REGLE DOSSIER.
Joué en root sur le serveur, par `ansible.builtin.script`, avec le jeton
système. Écrit dans DOSSIER (créé en 0700) :

- `regle.json` : l'identifiant de la règle, ses directives et ses cibles,
  que seul le contrôle lit ;
- `regle.zip` : l'archive de la règle seule (`include=none`), que le setup
  copie ensuite sur la machine jetable. L'importer ramène la règle avec son
  identifiant d'origine.

Dernière ligne de la sortie : `changed=2`.
"""

from __future__ import annotations

import io
import json
import os
import ssl
import sys
import urllib.request
import zipfile

API = "https://localhost/rudder/api/latest"
JETON = "/var/rudder/run/api-token-header"


def _requete(chemin: str) -> bytes:
    with open(JETON, encoding="utf-8") as f:
        nom, _, valeur = f.read().strip().partition(":")
    requete = urllib.request.Request(f"{API}{chemin}")
    requete.add_header(nom.strip(), valeur.strip())
    contexte = ssl.create_default_context()
    contexte.check_hostname = False
    contexte.verify_mode = ssl.CERT_NONE
    with urllib.request.urlopen(requete, context=contexte, timeout=60) as reponse:
        return reponse.read()


def main() -> int:
    nom, dossier = sys.argv[1], sys.argv[2]
    regles = json.loads(_requete("/rules"))["data"]["rules"]
    regle = next((r for r in regles if r["displayName"] == nom), None)
    if regle is None:
        raise SystemExit(f"aucune règle ne s'appelle {nom!r}")
    os.makedirs(dossier, mode=0o700, exist_ok=True)
    os.chmod(dossier, 0o700)
    with open(f"{dossier}/regle.json", "w", encoding="utf-8") as f:
        json.dump({k: regle[k] for k in ("id", "displayName", "directives", "targets")}, f)
    archive = _requete(f"/archives/export?rules={regle['id']}&include=none")
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        entrees = z.namelist()
        porte = any(regle["id"].encode() in z.read(e) for e in entrees if not e.endswith("/"))
    if not porte:
        raise SystemExit(f"l'archive exportée ne contient pas la règle : {entrees}")
    with open(f"{dossier}/regle.zip", "wb") as f:
        f.write(archive)
    print(f"règle notée : {nom} ({regle['id']}), archive de {len(archive)} octets")
    print("changed=2")
    return 0


if __name__ == "__main__":
    sys.exit(main())
