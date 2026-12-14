# Security policy

**Language:** [English](./SECURITY.md) · [Français](./SECURITY.fr.md)

## Supported versions

`rudder-dsoxlab-training` is under active development. Security fixes are applied to the latest
version of the `main` branch.

| Version | Supported |
| --- | --- |
| latest (`main`) | yes |
| older | no |

## Reporting a vulnerability

**Do not open a public issue for a security vulnerability.**

If you believe you have found one, report it privately:

- Preferred: open a
  [private security advisory](https://github.com/stephrobert/rudder-dsoxlab-training/security/advisories/new)
  on GitHub.
- Otherwise: TO FILL IN, a contact address of the maintainers.

Please include:

- a description of the vulnerability and its impact,
- the steps to reproduce it (command, environment, `dsoxlab --version`),
- any relevant logs or proof of concept.

We will keep you posted on the fix and credit you in the release notes if you
wish.

## Disclosure policy

We practise coordinated disclosure and commit to the following timelines,
counted from the moment we receive your report:

| Step | Target |
| --- | --- |
| Acknowledging your report | within **48 hours** |
| Initial assessment and severity triage | within **5 days** |
| Fix released, or a written remediation plan | within **30 days** |
| Public disclosure of the vulnerability | within **90 days** |

We publish the advisory as soon as a fix is available, or at the **90-day** mark
at the latest, whichever comes first. If a vulnerability is being actively
exploited, we may disclose sooner to protect users. If a complex fix needs more
time, we tell you before the deadline and agree a new date with you, rather than
letting it lapse in silence.

## Scope

This repository ships **lab content**: declarative files (`meta.yml`,
`lab.yaml`), briefs in Markdown, fixtures, Ansible playbooks, `pytest` tests and
encrypted reference solutions. **It executes nothing by itself**: the labs are
played by the external `dsoxlab` CLI, which lives in its own repository.

CodeQL analyses neither `labs/**/fixtures/**` nor `labs/**/solution/**` (see
[`.github/codeql/config.yml`](.github/codeql/config.yml)). What the repository
ships as **its own** tooling (workflows, validation scripts, pytest tests) stays
fully analysed.

In scope:

- dangerous or malicious lab material, notably a test, a fixture or a playbook
  that runs something on the learner's machine beyond what its brief announces,
  reaches the network without saying so, or exfiltrates data;
- a leak of a real secret, a private key, a vault password or an API token
  committed by mistake, even if it looks revoked: it stays in the git history;
- a reference solution shipped in clear text, which spoils the lab and stays in
  the history;
- an action referenced without pinning by SHA in what the repository ships.

Out of scope:

- a lab that deliberately sets up a vulnerable system: the flaw is the subject
  being taught, and it lives inside the lab's own machine or working directory;
- vulnerabilities of the `dsoxlab` engine itself, which belong to
  [its own repository](https://github.com/stephrobert/dsoxlab);
- those of any third-party dependency, to be reported to its project;
- a lab that fails or grades wrongly: that is a defect, open a public issue.

## What this repository will never ask you

No lab requires a real secret, a personal account or a payment method. If a
brief asks you for one, that is a defect of the catalog: report it.
