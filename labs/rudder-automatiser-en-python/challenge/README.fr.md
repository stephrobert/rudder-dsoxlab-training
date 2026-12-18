# Challenge : Un script Python qu'on peut relancer à tout moment

## La situation

`web-02.lab` devient un serveur de cache. Il doit recevoir le fichier
`/etc/cache.conf`, qui contient la seule ligne `taille=512`. L'équipe ne veut
plus créer ces objets à la main : elle veut un script Python qu'elle peut
relancer quand elle le souhaite, par exemple chaque nuit. Le script doit finir
le travail quel que soit l'état où il trouve le serveur, et ne rien écrire
quand tout est déjà en place.

Elle veut aussi un rapport qui dit, pour chaque machine, si elle a joué sa
politique.

L'interface s'ouvre à `https://10.10.150.11/rudder`, avec le compte `admin`
et le mot de passe `Admin-Rudder-Lab`. Elle sert à créer le compte API, et à
lire une directive si vous en avez besoin.

Si vous suivez ce lab dans l'espace de formation (TUI), la session est déjà
ouverte sur `web-01.lab`. Sinon, lancez le lab :
`dsoxlab run rudder-automatiser-en-python`. Le nom `rudder.lab` s'y résout, et
le serveur présente un certificat à ce nom. Si vous avez suivi le cours,
`python3-venv` est installé. Sinon, installez-le comme dans l'exercice 1 du
cours.

## Ce que vous devez obtenir

Tout se trouve dans le dossier `/home/ansible/cache-python` de `web-01.lab`,
avec un environnement virtuel `venv` qui contient `requests`, et le certificat
du serveur dans `rudder.pem`. Les deux scripts se lancent depuis ce dossier,
par `venv/bin/python`, avec le jeton dans la variable `RUDDER_TOKEN`.

1. `cache.py` amène trois objets à l'état voulu :
   - un groupe dynamique `Serveurs de cache`, qui contient `web-02.lab` seule ;
   - une directive `Configuration cache`, de la technique `File content`, qui
     écrit `taille=512` dans `/etc/cache.conf` ;
   - une règle `Cache des serveurs`, active, qui relie cette directive à ce
     groupe, et à rien d'autre.
2. Relancé quand tout est en place, `cache.py` réussit et n'envoie **aucune
   écriture** au serveur.
3. Si quelqu'un change le contenu de la directive, `cache.py` le remet, sans
   changer l'identifiant de la directive.
4. Si quelqu'un supprime la règle, `cache.py` la recrée et garde le groupe et la
   directive existants.
5. Si quelqu'un ajoute une autre directive à la règle, `cache.py` la retire :
   la règle contient cette directive, et rien d'autre. La règle garde son
   identifiant.
6. Avec un faux jeton, `cache.py` s'arrête avec un code de retour différent de
   0, et ne crée rien.
7. Après un run, `/etc/cache.conf` est sur `web-02.lab`, et pas sur `web-01.lab`.
8. `rapport.py` affiche une ligne par machine, avec son nom et son état :
   `à jour`, `rien à rapporter`, `politique pas encore jouée` ou `en erreur`.
   Il nomme aussi les règles qui touchent chaque machine.
9. Aucun jeton n'est écrit dans les scripts, ni dans l'historique du shell.

## Les repères

- Créez dans l'interface un compte API en écriture, par exemple
  `cache-python`. Son nom n'est pas contrôlé.
- Les tests lancent vos scripts avec leur propre jeton, dans `RUDDER_TOKEN`. Un
  script qui lit le jeton ailleurs échoue.
- Une directive `File content` créée avec le seul chemin et le seul contenu est
  acceptée par l'API, mais l'agent ne pose pas le fichier. Partez du jeu complet
  de ses paramètres, lu sur une directive créée dans l'interface.
- Avec `level=2`, `/nodes/compliance` donne en plus les règles de chaque
  machine.
- Si vous recommencez de zéro, `dsoxlab reset rudder-automatiser-en-python`
  remet le parc dans l'état de départ.

## Comment vous saurez que ça marche

Lancez `cache.py` deux fois. Sur `rudder.lab`, le journal
`/var/log/rudder/apache2/access.log` ne doit montrer aucune nouvelle ligne
`PUT`, `POST` ou `DELETE` après la seconde fois. Il se lit avec `sudo` : après
sa rotation, il appartient à `root:adm`, en `0640`. Puis, sur `web-02.lab` :

```bash
ssh web-02.lab
sudo rudder agent update
sudo rudder agent run
cat /etc/cache.conf
```

Les tests créent leur propre compte API, lancent vos deux scripts, changent la
directive, ajoutent une directive à la règle, suppriment la règle, essaient un
faux jeton, puis lancent un run sur chaque agent. Quittez la session du poste (`exit`) avant la correction : le
shell n'écrit son historique qu'à la sortie.

```bash
dsoxlab check rudder-automatiser-en-python
```
