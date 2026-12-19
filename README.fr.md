# Formation Rudder : configuration et conformité en continu

**Langue :** [English](./README.md) · [Français](./README.fr.md)

[![CI](https://github.com/stephrobert/rudder-dsoxlab-training/actions/workflows/ci.yml/badge.svg)](https://github.com/stephrobert/rudder-dsoxlab-training/actions/workflows/ci.yml)
[![OpenSSF Scorecard](https://img.shields.io/ossf-scorecard/github.com/stephrobert/rudder-dsoxlab-training?label=OpenSSF%20Scorecard)](https://securityscorecards.dev/viewer/?uri=github.com/stephrobert/rudder-dsoxlab-training)
[![Conformité Plumber](https://score.getplumber.io/github.com/stephrobert/rudder-dsoxlab-training.svg)](https://score.getplumber.io/github.com/stephrobert/rudder-dsoxlab-training)
[![SLSA 3](https://slsa.dev/images/gh-badge-level3.svg)](https://slsa.dev)
[![Licence : CC BY 4.0](https://img.shields.io/badge/Licence-CC%20BY%204.0-lightgrey.svg)](./LICENSE)

Les labs de la formation [Rudder](https://www.rudder.io/) de
[www.stephane-robert.info](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/installation/),
joués avec la CLI [`dsoxlab`](https://github.com/stephrobert/dsoxlab). Ils
s'adressent aux administrateurs Linux qui découvrent Rudder : savoir se servir
d'un terminal, d'APT et de systemd suffit pour commencer.

## Ce que c'est

À la fin, vous savez installer un serveur Rudder, y enregistrer des agents,
dépanner un agent muet, puis configurer plusieurs machines avec des règles :
paquets, services, comptes, clés SSH et fichiers dont une valeur change d'une
machine à l'autre. Vous savez aussi lire un taux de conformité et trouver ce
qu'il ne montre pas.

Chaque lab guidé contient un cours avec des exercices, puis un challenge sans
pas-à-pas. Suivez-les dans l'ordre du catalogue : chacun emploie ce que les
précédents ont appris. Chaque lab pose lui-même son état de départ, vous pouvez
donc aussi en rejouer un seul.

La version testée est Rudder 9.2.2, installée depuis le dépôt officiel de
l'éditeur sur Debian 13.

## Prérequis

- **Python 3.11+ et [`uv`](https://docs.astral.sh/uv/)**
- **`git`**
- **`dsoxlab`**, le moteur, installé en outil autonome (voir plus bas).
- **libvirt/KVM et `terraform`** : tous les labs se jouent sur des machines
  virtuelles, que `dsoxlab provision` crée sur votre poste.
- **6 Go de RAM libre**, 8 Go pour les labs qui écrivent des techniques, et
  jusqu'à 50 Go de disque.
- **Un accès à Internet**, pour l'image Debian et les paquets Rudder.

| Machine | Rôle | RAM | Disque |
|---|---|---|---|
| `rudder.lab` | serveur Rudder | 4 Go | 20 Go |
| `web-01.lab` | agent | 1 Go | 10 Go |
| `web-02.lab` | agent | 1 Go | 10 Go |
| `poste-rudder.lab` | machine jetable pour écrire et essayer des techniques, créée seulement par les labs qui en ont besoin | 2 Go | 10 Go |

`dsoxlab doctor` dit ce qui manque sur votre poste, et
`dsoxlab doctor --fix` propose de l'installer.

## Installation

`dsoxlab` est publié sur [PyPI](https://pypi.org/project/dsoxlab/).
Installez-le en outil autonome, pour qu'il reste hors de ce dépôt :

```bash
# 1. La CLI dsoxlab (outil externe, hors de ce dépôt)
uv tool install dsoxlab

# 2. Ce catalogue de labs
git clone https://github.com/stephrobert/rudder-dsoxlab-training.git
cd rudder-dsoxlab-training

# 3. Vérifier le poste
dsoxlab doctor
```

### Votre premier lab

```bash
dsoxlab instructor bootstrap                   # votre clé SSH, une seule fois
dsoxlab provision                              # créer le serveur et les deux agents
dsoxlab list-labs                              # le catalogue, dans l'ordre
dsoxlab run       rudder-installer-le-serveur  # préparer le lab et s'y connecter
dsoxlab course    rudder-installer-le-serveur  # lire le cours
dsoxlab challenge rudder-installer-le-serveur  # lire la mission
dsoxlab check     rudder-installer-le-serveur  # lancer les tests, noter
```

Lancez `run` avant `check` : c'est lui qui prépare les machines. Bloqué ?
`dsoxlab hint <id>` révèle un indice, dont le coût est déduit du score.

Quand vous avez terminé, `dsoxlab destroy` supprime toutes les machines.

### Garder à jour

```bash
uv tool upgrade dsoxlab        # le moteur, publié sur PyPI
git pull                       # le catalogue, depuis son dossier
```

Le moteur et le catalogue avancent indépendamment : un nouveau `dsoxlab` ne
demande jamais de recloner les labs, et de nouveaux labs ne demandent jamais de
mettre l'outil à jour, tant que la version du contrat correspond.

## Comment ça marche

### Le moteur, documenté là où il vit

Ce catalogue se joue avec `dsoxlab`, qui documente lui-même son contrat et ses
commandes. Ce README ne les répète pas, pour ne pas dériver quand le moteur
change (issue dsoxlab #201) :

- le contrat : `meta.yml`, `lab.yaml`, `lab.<langue>.yaml`, les runtimes et
  leurs champs : [contrat](https://github.com/stephrobert/dsoxlab/blob/main/docs/contract-v1.fr.md) ;
- les commandes et la vie d'un lab, de `run` à `check` :
  [commandes](https://github.com/stephrobert/dsoxlab/blob/main/docs/commands.fr.md) et [jouer un lab](https://github.com/stephrobert/dsoxlab/blob/main/docs/learner.fr.md) ;
- écrire un lab, et ce que contrôle `validate-structure` :
  [guide de l'auteur](https://github.com/stephrobert/dsoxlab/blob/main/docs/catalog-author.fr.md).

### Les runtimes

| Runtime | Ce que le lab demande |
|---|---|
| `vm` | les machines créées par `dsoxlab provision`, plus `poste-rudder.lab` pour les labs qui écrivent des techniques. La session s'ouvre en SSH sur l'une d'elles, et les tests interrogent le serveur, les agents ou la machine jetable. |

### Le modèle de validation

La validation **prouve l'état, elle ne fait pas confiance à l'apprenant**.
Chaque lab porte des tests `pytest` sous `challenge/tests/` qui lisent ce que
le système contient, jamais ce qu'un fichier contient ni quelles commandes ont
été tapées.

Et un lab est prouvé **dans les deux sens** : les tests doivent échouer avant
le travail et passer après. Un test vert avant le travail n'est pas un test,
c'est une hypothèse sur le setup.

Les solutions de référence sont dans `labs/<id>/challenge/solution.sh`,
**chiffrées par ansible-vault**. `scripts/valider-labs.py` joue chaque lab avec
la sienne : 0 au départ, 100 avec la solution, 0 après un `dsoxlab reset`. Le
résultat est enregistré dans `validation-labs.json`.

### Score, indices, avancement

`check` enregistre un score (tests réussis sur total, moins le coût des indices
révélés). Les indices sont **en base64** dans `challenge/hints.yaml`, pour qu'on
n'y accède pas en ouvrant le fichier, et leur coût croît avec leur précision.
L'historique vit dans une base SQLite **locale à ce dépôt**.

Une exécution qui n'a rien mesuré n'est ni une réussite ni un échec : si tous
les tests collectés skippent, `check` n'enregistre aucune note et dit pourquoi.
Un 0 accuserait le lab de ce qui manque au poste.

## Catalogue

Les labs sont dans `labs/`, dans l'ordre de `meta.yml`. Cette table est générée
depuis les `lab.yaml` par `python3 scripts/gen_catalog.py`.

<!-- LABS:START -->
### Rudder : les bases

Installer le serveur, enregistrer des agents, configurer et auditer un parc.

| Lab (id) | Titre | Niveau | Runtime | Guide compagnon |
|---|---|---|---|---|
| `rudder-installer-le-serveur` | Installer le serveur Rudder depuis le dépôt officiel | r1 | vm | [guide](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/installation/) |
| `rudder-enregistrer-un-agent` | Enregistrer un agent Rudder et lire son premier run | r1 | vm | [guide](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/agents/) |
| `rudder-diagnostiquer-un-agent-muet` | Dépanner un agent Rudder qui ne rend plus compte | r1 | vm | [guide](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/agents/) |
| `rudder-premiere-regle` | Appliquer une première règle : un paquet et son service sur le parc | r1 | vm | [guide](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/concepts/) |
| `rudder-cibler-par-groupe` | Cibler les bonnes machines : groupes dynamiques et propriétés | r1 | vm | [guide](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/groupes-proprietes/) |
| `rudder-regler-un-conflit-de-proprietes` | Trouver pourquoi une règle n'arrive pas : propriétés et groupes | r1 | vm | [guide](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/groupes-proprietes/) |
| `rudder-gerer-des-utilisateurs` | Gérer des comptes utilisateurs sur un groupe de machines | r1 | vm | [guide](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/premier-cas-usage/) |
| `rudder-deployer-un-fichier-modele` | Déployer un fichier de configuration dont une valeur change selon la machine | r1 | vm | [guide](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/fichiers-modeles/) |
| `rudder-challenge-configurer-le-parc` | Challenge : faire d'un serveur nu le portail interne avec Rudder | r1 | vm | [guide](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/challenge-configurer-le-parc/) |
| `rudder-auditer-sans-appliquer` | Vérifier une machine sans la modifier : Audit et Enforce | r1 | vm | [guide](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/audit-enforce/) |
| `rudder-diagnostiquer-une-non-conformite` | Trouver pourquoi une règle est sous 100 % | r1 | vm | [guide](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/compliance/) |
| `rudder-epreuve-bases` | Épreuve : les bases de Rudder | r1 | vm | [guide](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/epreuves/equiper-le-parc-en-collecteurs/) |

### Rudder avancé

Écrire ses propres techniques et étendre le serveur.

| Lab (id) | Titre | Niveau | Runtime | Guide compagnon |
|---|---|---|---|---|
| `rudder-interroger-l-api` | Piloter Rudder par son API REST avec curl et jq | r2 | vm | [guide](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/api-rest/) |
| `rudder-accepter-par-un-hook` | Accepter une machine Rudder avec un hook | r2 | vm | [guide](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/accepter-par-un-hook/) |
| `rudder-automatiser-en-python` | Automatiser Rudder en Python avec requests | r2 | vm | [guide](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/api-python/) |
| `rudder-sauvegarder-restaurer` | Remettre une règle supprimée et sauvegarder le serveur Rudder | r2 | vm | [guide](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/exploiter-serveur/) |
| `rudder-monter-de-version` | Monter un serveur Rudder et ses agents de la 9.2.1 à la 9.2.2 | r2 | vm | [guide](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/monter-version-serveur/) |
| `rudder-ecrire-une-technique` | Écrire une technique Rudder en YAML avec rudderc | r2 | vm | [guide](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/techniques-yaml/) |
| `rudder-verifier-et-tester-une-technique` | Vérifier et tester une technique Rudder avec rudderc | r2 | vm | [guide](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/techniques-rudderc/) |
| `rudder-deposer-une-technique` | Déposer une technique sur le serveur Rudder par l'API | r2 | vm | [guide](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/techniques-deposer/) |
| `rudder-developper-une-technique` | Livrer une technique Rudder par un pipeline CI | r2 | vm | [guide](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/techniques-pipeline-ci/) |
| `rudder-epreuve-avance` | Épreuve : Rudder avancé | r2 | vm | [guide](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/epreuves/regler-postgresql-par-une-technique/) |

_22 labs, table générée par `scripts/gen_catalog.py`._
<!-- LABS:END -->

## Contribuer

Lisez [`CONTRIBUTING.fr.md`](./CONTRIBUTING.fr.md). En bref : un lab est prouvé
**dans les deux sens** avant d'être fusionné, `dsoxlab validate-structure` est
vert, et l'énoncé existe en anglais et en français.

Tout ce qui s'affiche est bilingue. Un document traduit d'un seul côté est
signalé par le validateur, et non laissé à la bonne volonté.

## Licence

Voir [`LICENSE`](./LICENSE).
