# Challenge : Configurer un serveur d'API sans passer par l'interface

## La situation

`web-02.lab` devient un serveur d'API. Il doit recevoir le fichier
`/etc/service-api.conf`. La directive `Configuration API` décrit ce fichier, et
le groupe dynamique `Serveurs API` réunit les machines qui portent la propriété
`role=api`. Ce groupe est vide, et aucune règle ne relie encore les deux.

L'équipe veut que tout se fasse par l'API, depuis le poste `web-01.lab`, avec
`curl` et `jq`. Elle a déjà posé la propriété `site=lyon` sur `web-02.lab` :
elle doit rester.

L'interface s'ouvre à `https://10.10.150.11/rudder`, avec le compte `admin`
et le mot de passe `Admin-Rudder-Lab`. Elle ne sert qu'à créer les comptes API.

Si vous suivez ce lab dans l'espace de formation (TUI), la session est déjà
ouverte sur `web-01.lab`. Sinon, lancez le lab :
`dsoxlab run rudder-interroger-l-api`. Le nom `rudder.lab` s'y résout, et
`curl`, `jq` et `openssl` sont installés. Le serveur présente un certificat au
nom `rudder.lab`.

## Ce que vous devez obtenir

1. Un compte API `lecture-lab`, en **lecture seule**, avec une **date de fin**.
2. Son jeton est rangé dans `/home/ansible/entete-lecture`, sur une ligne
   `X-API-Token: <jeton>`. Le fichier est en `0600`, et le jeton n'apparaît
   dans aucun historique du shell.
3. `web-02.lab` porte la propriété `role=api`, et garde `site=lyon`.
4. Une règle `Configuration des serveurs API`, active, relie la directive
   `Configuration API` au groupe `Serveurs API`, et à rien d'autre.
5. Après un run, `/etc/service-api.conf` est sur `web-02.lab`, et pas sur
   `web-01.lab`.
6. Le fichier `/home/ansible/conformite.json` contient la réponse de l'API à la
   demande de conformité de cette règle, telle que l'API l'a rendue.

Pour écrire, créez un second compte, en écriture, par exemple `ecriture-lab`.
Son nom n'est pas contrôlé.

## Les repères

- `Full access` est présélectionné dans le formulaire de création d'un compte.
- Un jeton collé dans le terminal, ou passé par une variable, reste dans
  l'historique. Collez-le dans le fichier avec `vi`.
- Un `success` de l'API ne prouve pas que la machine a changé : relisez l'objet,
  puis lancez un run.
- Si vous recommencez de zéro, `dsoxlab reset rudder-interroger-l-api` remet le
  parc dans l'état de départ.

## Comment vous saurez que ça marche

Sur `web-02.lab`, lancez un run et lisez le fichier :

```bash
ssh web-02.lab
sudo rudder agent run
cat /etc/service-api.conf
```

Les tests relisent les comptes, les propriétés et la règle par l'API, lancent un
run sur chaque agent, puis contrôlent votre fichier d'en-tête et votre réponse.
Quittez la session du poste (`exit`) avant la correction : le shell n'écrit son
historique qu'à la sortie.

```bash
dsoxlab check rudder-interroger-l-api
```
