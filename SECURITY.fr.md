# Politique de sécurité

**Langue :** [English](./SECURITY.md) · [Français](./SECURITY.fr.md)

## Versions supportées

`rudder-dsoxlab-training` est en développement actif. Les correctifs de sécurité sont appliqués à
la dernière version de la branche `main`.

| Version | Supportée |
| --- | --- |
| dernière (`main`) | oui |
| plus anciennes | non |

## Signaler une vulnérabilité

**N'ouvrez pas d'issue publique pour une vulnérabilité de sécurité.**

Si vous pensez avoir trouvé une vulnérabilité, signalez-la en privé :

- De préférence : ouvrez un
  [avis de sécurité privé](https://github.com/stephrobert/rudder-dsoxlab-training/security/advisories/new)
  sur GitHub.
- Sinon : À REMPLIR, une adresse de contact des mainteneurs.

Merci d'inclure :

- une description de la vulnérabilité et de son impact,
- les étapes pour la reproduire (commande, environnement, `dsoxlab --version`),
- tout journal ou preuve de concept pertinent.

Nous vous tiendrons informé de l'avancement du correctif et vous créditerons
dans les notes de version si vous le souhaitez.

## Politique de divulgation

Nous pratiquons la divulgation coordonnée et nous engageons sur les délais
suivants, décomptés à partir de la réception de votre signalement :

| Étape | Délai visé |
| --- | --- |
| Accusé de réception de votre signalement | sous **48 heures** |
| Évaluation initiale et qualification de la sévérité | sous **5 jours** |
| Correctif publié, ou plan de remédiation écrit | sous **30 jours** |
| Divulgation publique de la vulnérabilité | sous **90 jours** |

Nous publions l'avis de sécurité dès qu'un correctif est disponible, ou au plus
tard à l'échéance des **90 jours**, selon ce qui arrive en premier. Si une
vulnérabilité est activement exploitée, nous pouvons la divulguer plus tôt pour
protéger les utilisateurs. Si un correctif complexe demande plus de temps, nous
vous prévenons avant l'échéance et convenons d'une nouvelle date avec vous,
plutôt que de la laisser expirer sans rien dire.

## Périmètre

Ce dépôt livre du **contenu de labs** : fichiers déclaratifs (`meta.yml`,
`lab.yaml`), énoncés en Markdown, fixtures, playbooks Ansible, tests `pytest` et
solutions de référence chiffrées. **Il n'exécute rien par lui-même** : les labs
sont joués par la CLI externe `dsoxlab`, qui vit dans son propre dépôt.

CodeQL n'analyse ni `labs/**/fixtures/**` ni `labs/**/solution/**` (voir
[`.github/codeql/config.yml`](.github/codeql/config.yml)). Ce que le dépôt livre
comme outillage **propre** (workflows, scripts de validation, tests pytest) reste
entièrement analysé.

Dans le périmètre :

- un matériau de lab dangereux ou malveillant, notamment un test, une fixture ou
  un playbook qui exécuterait sur le poste de l'apprenant autre chose que ce que
  son énoncé annonce, accéderait au réseau sans le dire, ou exfiltrerait des
  données ;
- la fuite d'un vrai secret, d'une clé privée, d'un mot de passe de coffre ou
  d'un jeton d'API commité par erreur, même s'il semble révoqué : il reste dans
  l'historique git ;
- une solution de référence livrée en clair, qui gâche le lab et reste dans
  l'historique ;
- une action référencée sans épinglage par SHA dans ce que le dépôt livre.

Hors périmètre :

- un lab qui met en place un système volontairement vulnérable : la faille est
  le sujet enseigné, et elle vit dans la machine ou le répertoire de travail du
  lab ;
- les vulnérabilités du moteur `dsoxlab` lui-même, qui relèvent de
  [son propre dépôt](https://github.com/stephrobert/dsoxlab) ;
- celles d'une dépendance tierce, à signaler à son projet ;
- un lab qui échoue ou note mal : c'est un défaut, ouvrez une issue publique.

## Ce que ce dépôt ne vous demandera jamais

Aucun lab n'exige de vrai secret, de compte personnel ni de moyen de paiement.
Si un énoncé vous en demande un, c'est un défaut du catalogue : signalez-le.
