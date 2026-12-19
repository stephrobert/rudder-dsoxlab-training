# Rudder training: continuous configuration and compliance

**Language:** [English](./README.md) · [Français](./README.fr.md)

[![CI](https://github.com/stephrobert/rudder-dsoxlab-training/actions/workflows/ci.yml/badge.svg)](https://github.com/stephrobert/rudder-dsoxlab-training/actions/workflows/ci.yml)
[![OpenSSF Scorecard](https://img.shields.io/ossf-scorecard/github.com/stephrobert/rudder-dsoxlab-training?label=OpenSSF%20Scorecard)](https://securityscorecards.dev/viewer/?uri=github.com/stephrobert/rudder-dsoxlab-training)
[![Plumber compliance](https://score.getplumber.io/github.com/stephrobert/rudder-dsoxlab-training.svg)](https://score.getplumber.io/github.com/stephrobert/rudder-dsoxlab-training)
[![SLSA 3](https://slsa.dev/images/gh-badge-level3.svg)](https://slsa.dev)
[![License: CC BY 4.0](https://img.shields.io/badge/License-CC%20BY%204.0-lightgrey.svg)](./LICENSE)

The labs of the [Rudder](https://www.rudder.io/) course on
[www.stephane-robert.info](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/installation/)
(in French), played with the [`dsoxlab`](https://github.com/stephrobert/dsoxlab)
CLI. They are written for Linux administrators who are new to Rudder: knowing
your way around a terminal, APT and systemd is enough to start.

## What it is

By the end, you can install a Rudder server, enroll agents, troubleshoot an
agent that went silent, then configure several machines with rules: packages,
services, accounts, SSH keys, and files in which one value changes from one
machine to the next. You can also read a compliance rate and find what it does
not show.

Each guided lab holds a course with exercises, then a challenge with no
step-by-step. Follow them in catalog order: each one uses what the previous ones
taught. Every lab sets its own starting state, so you can also replay a single
one.

The tested version is Rudder 9.2.2, installed from the vendor's official
repository on Debian 13.

## Requirements

- **Python 3.11+ and [`uv`](https://docs.astral.sh/uv/)**
- **`git`**
- **`dsoxlab`**, the engine, installed as a standalone tool (see below).
- **libvirt/KVM and `terraform`**: every lab runs on virtual machines, which
  `dsoxlab provision` creates on your computer.
- **6 GB of free RAM**, 8 GB for the labs that write techniques, and up to
  50 GB of disk.
- **Internet access**, for the Debian image and the Rudder packages.

| Machine | Role | RAM | Disk |
|---|---|---|---|
| `rudder.lab` | Rudder server | 4 GB | 20 GB |
| `web-01.lab` | agent | 1 GB | 10 GB |
| `web-02.lab` | agent | 1 GB | 10 GB |
| `poste-rudder.lab` | disposable machine to write and try techniques, created only by the labs that need it | 2 GB | 10 GB |

`dsoxlab doctor` tells you what is missing on your computer, and
`dsoxlab doctor --fix` offers to install it.

## Install

`dsoxlab` is published on [PyPI](https://pypi.org/project/dsoxlab/). Install it
as a standalone tool, so it stays out of this repository:

```bash
# 1. The dsoxlab CLI (external tool, stays out of this repo)
uv tool install dsoxlab

# 2. This lab catalog
git clone https://github.com/stephrobert/rudder-dsoxlab-training.git
cd rudder-dsoxlab-training

# 3. Check your computer
dsoxlab doctor
```

### Your first lab

```bash
dsoxlab instructor bootstrap                   # your SSH key, once
dsoxlab provision                              # create the server and the two agents
dsoxlab list-labs                              # the catalog, in order
dsoxlab run       rudder-installer-le-serveur  # prepare the lab and connect
dsoxlab course    rudder-installer-le-serveur  # read the course
dsoxlab challenge rudder-installer-le-serveur  # read the mission
dsoxlab check     rudder-installer-le-serveur  # run the tests, get a score
```

Launch `run` before `check`: it is what prepares the machines. Stuck?
`dsoxlab hint <id>` reveals a hint, whose cost is taken off the score.

When you are done, `dsoxlab destroy` removes all the machines.

### Keeping it up to date

```bash
uv tool upgrade dsoxlab        # the engine, published on PyPI
git pull                       # the catalog, from its directory
```

The engine and the catalog move independently: a new `dsoxlab` never requires
re-cloning the labs, and new labs never require upgrading the tool, as long as
the contract version matches.

## How it works

### The engine, documented where it lives

This catalog is played by `dsoxlab`, which documents its own contract and
commands. This README does not repeat them, so that it cannot drift when the
engine changes (dsoxlab issue #201):

- the contract: `meta.yml`, `lab.yaml`, `lab.<lang>.yaml`, the runtimes and
  their fields: [contract](https://github.com/stephrobert/dsoxlab/blob/main/docs/contract-v1.md);
- the commands and the life of a lab, from `run` to `check`:
  [commands](https://github.com/stephrobert/dsoxlab/blob/main/docs/commands.md) and [playing a lab](https://github.com/stephrobert/dsoxlab/blob/main/docs/learner.md);
- writing a lab, and what `validate-structure` checks:
  [catalog author guide](https://github.com/stephrobert/dsoxlab/blob/main/docs/catalog-author.md).

### Runtimes

| Runtime | What the lab asks for |
|---|---|
| `vm` | the machines created by `dsoxlab provision`, plus `poste-rudder.lab` for the labs that write techniques. The session opens over SSH on one of them, and the tests query the server, the agents or the disposable machine. |

### The validation model

Validation **proves the state, it does not trust the learner**. Each lab ships
`pytest` tests under `challenge/tests/` that read what the system holds, never
what a file contains or which commands were typed.

And a lab is proven **in both directions**: the tests must fail before the work
and pass after it. A test that is green before the work is not a test, it is an
assumption about the setup.

The reference solutions live in `labs/<id>/challenge/solution.sh`, **encrypted
with ansible-vault**. `scripts/valider-labs.py` plays each lab with its own: 0 at
the start, 100 with the solution, 0 after a `dsoxlab reset`. The result is
recorded in `validation-labs.json`.

### Scoring, hints, progress

`check` records a score (tests passed out of total, minus the cost of any hints
revealed). Hints are **base64-encoded** in `challenge/hints.yaml`, so that
opening the file does not give them away, and their cost grows with their
precision. History lives in a SQLite database **local to this repository**.

A run that measured nothing is neither a pass nor a failure: if every collected
test skips, `check` records no score and says why. A score of 0 would accuse the
lab of what is missing from the machine.

## Catalog

The labs live under `labs/`, in `meta.yml` order. This table is generated from
the `lab.yaml` files by `python3 scripts/gen_catalog.py`.

<!-- LABS:START -->
### Rudder: the basics

Install the server, enroll agents, configure and audit a fleet.

| Lab (id) | Title | Level | Runtime | Companion guide |
|---|---|---|---|---|
| `rudder-installer-le-serveur` | Install the Rudder server from the official repository | r1 | vm | [guide (FR)](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/installation/) |
| `rudder-enregistrer-un-agent` | Enroll a Rudder agent and read its first run | r1 | vm | [guide (FR)](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/agents/) |
| `rudder-diagnostiquer-un-agent-muet` | Troubleshoot a Rudder agent that no longer reports | r1 | vm | [guide (FR)](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/agents/) |
| `rudder-premiere-regle` | Apply a first rule: a package and its service on the fleet | r1 | vm | [guide (FR)](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/concepts/) |
| `rudder-cibler-par-groupe` | Target the right machines: dynamic groups and node properties | r1 | vm | [guide (FR)](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/groupes-proprietes/) |
| `rudder-regler-un-conflit-de-proprietes` | Find out why a rule does not arrive: properties, inventory and groups | r1 | vm | [guide (FR)](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/groupes-proprietes/) |
| `rudder-gerer-des-utilisateurs` | Manage user accounts on a group of machines | r1 | vm | [guide (FR)](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/premier-cas-usage/) |
| `rudder-deployer-un-fichier-modele` | Deploy a configuration file whose value changes from one machine to the next | r1 | vm | [guide (FR)](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/fichiers-modeles/) |
| `rudder-challenge-configurer-le-parc` | Challenge: turn a bare server into the internal portal with Rudder | r1 | vm | [guide (FR)](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/challenge-configurer-le-parc/) |
| `rudder-auditer-sans-appliquer` | Check a machine without changing it: Audit and Enforce | r1 | vm | [guide (FR)](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/audit-enforce/) |
| `rudder-diagnostiquer-une-non-conformite` | Find out why a rule is below 100% | r1 | vm | [guide (FR)](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/compliance/) |
| `rudder-epreuve-bases` | Exam: Rudder basics | r1 | vm | [guide (FR)](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/epreuves/equiper-le-parc-en-collecteurs/) |

### Advanced Rudder

Write your own techniques and extend the server.

| Lab (id) | Title | Level | Runtime | Companion guide |
|---|---|---|---|---|
| `rudder-interroger-l-api` | Drive Rudder through its REST API with curl and jq | r2 | vm | [guide (FR)](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/api-rest/) |
| `rudder-accepter-par-un-hook` | Accept a Rudder machine with a hook | r2 | vm | [guide (FR)](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/accepter-par-un-hook/) |
| `rudder-automatiser-en-python` | Automate Rudder in Python with requests | r2 | vm | [guide (FR)](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/api-python/) |
| `rudder-sauvegarder-restaurer` | Bring back a deleted rule and back up the Rudder server | r2 | vm | [guide (FR)](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/exploiter-serveur/) |
| `rudder-monter-de-version` | Upgrade a Rudder server and its agents from 9.2.1 to 9.2.2 | r2 | vm | [guide (FR)](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/monter-version-serveur/) |
| `rudder-ecrire-une-technique` | Write a Rudder technique in YAML with rudderc | r2 | vm | [guide (FR)](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/techniques-yaml/) |
| `rudder-verifier-et-tester-une-technique` | Check and test a Rudder technique with rudderc | r2 | vm | [guide (FR)](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/techniques-rudderc/) |
| `rudder-deposer-une-technique` | Deposit a technique on the Rudder server through the API | r2 | vm | [guide (FR)](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/techniques-deposer/) |
| `rudder-developper-une-technique` | Deliver a Rudder technique through a CI pipeline | r2 | vm | [guide (FR)](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/techniques-pipeline-ci/) |
| `rudder-epreuve-avance` | Exam: advanced Rudder | r2 | vm | [guide (FR)](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/epreuves/regler-postgresql-par-une-technique/) |

_22 labs, table generated by `scripts/gen_catalog.py`._
<!-- LABS:END -->

## Contributing

Read [`CONTRIBUTING.md`](./CONTRIBUTING.md). In short: a lab is proven **in both
directions** before it is merged, `dsoxlab validate-structure` is green, and the
statement exists in English and in French.

Anything user-facing is bilingual. A document translated on one side only is
reported by the validator, not left to goodwill.

## License

See [`LICENSE`](./LICENSE).
