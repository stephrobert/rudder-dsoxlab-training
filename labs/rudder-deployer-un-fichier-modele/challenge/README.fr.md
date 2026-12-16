# Challenge : Annoncer le bon datacenter sur chaque serveur nginx

## La situation

L'entreprise a des serveurs nginx dans deux datacenters, Paris et Lyon. Quand un
client signale un problème, l'équipe veut savoir tout de suite quel datacenter a
répondu. Chaque serveur nginx doit donc l'annoncer dans ses réponses, avec
l'en-tête `X-Datacenter`.

Le fichier est presque le même partout. Seul le nom du datacenter change. Vous
ne voulez pas écrire un fichier par machine : d'autres serveurs suivront.

L'interface s'ouvre à `https://10.10.150.11/rudder`, avec le compte `admin`
et le mot de passe `Admin-Rudder-Lab`.

Si vous suivez ce lab dans l'espace de formation (TUI), la session est déjà
ouverte sur `rudder.lab`. Sinon, lancez le lab :
`dsoxlab run rudder-deployer-un-fichier-modele`. Depuis cette session,
`ssh web-01.lab` et `ssh web-02.lab` vous connectent aux agents. Votre compte
a les droits `sudo` sur les trois machines.

## Ce que vous devez obtenir

1. Sur chaque agent, le fichier `/etc/nginx/conf.d/datacenter.conf` contient la
   valeur portée par cette machine. Une seule directive écrit ce fichier sur
   les deux agents.
2. Sur chaque agent, nginx annonce cette valeur dans ses réponses.
3. Si quelqu'un modifie le fichier à la main, le run suivant le remet.
4. Quand un run change le fichier, nginx relit sa configuration sans que
   personne s'en occupe.
5. Le fichier n'existe pas sur `rudder.lab`, qui n'est pas un serveur nginx.
6. La règle est conforme à 100 %.

## Les repères

- Le groupe Rudder `Serveurs nginx` existe déjà et contient les deux agents. Ne
  le modifiez pas.
- Chaque agent porte déjà la propriété `datacenter`. Ne changez pas sa valeur.
- Pour Paris, le fichier contient cette ligne :

  ```text
  add_header X-Datacenter "paris";
  ```

- Le choix de la technique est libre, comme le nom de la règle et de la
  directive.

## Comment vous saurez que ça marche

Sur un agent, regardez les en-têtes de la réponse :

```bash
curl -I http://localhost
```

Les tests forcent des runs sur les deux agents, puis lisent le fichier, la
réponse de nginx et la règle dans l'API. Ils modifient aussi le fichier d'un
agent pour voir si Rudder le remet :

```bash
dsoxlab check rudder-deployer-un-fichier-modele
```
