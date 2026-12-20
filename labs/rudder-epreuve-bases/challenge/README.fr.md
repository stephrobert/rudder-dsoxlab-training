# Épreuve : les bases de Rudder

## La situation

L'équipe d'exploitation veut suivre la charge de ses deux serveurs web. Chacun
doit faire tourner l'exporteur de métriques de Prometheus, qui répond sur le
port 9100. L'équipe de supervision a besoin d'un compte sur ces machines.

Chaque serveur publie aussi le site où il est hébergé, sous la forme d'une
métrique. Ce site est porté par une propriété du node dans Rudder, et jamais
écrit en dur dans un fichier.

`web-02.lab` vient d'être installé. Son agent a envoyé son inventaire au
serveur et attend d'être accepté.

Enfin, les deux serveurs ont encore le client `telnet`. L'équipe sécurité veut
voir dans Rudder où il est installé, mais un outil s'en sert encore : il ne
doit pas être retiré pour l'instant.

Le serveur fait tourner Rudder 9.2.2. Son interface s'ouvre à
`https://10.10.150.11/rudder`, avec le compte `admin`
et le mot de passe `Admin-Rudder-Lab`.

Si vous suivez ce lab dans l'espace de formation (TUI), la session est déjà
ouverte sur `rudder.lab`. Sinon, lancez le lab :
`dsoxlab run rudder-epreuve-bases`. Depuis cette session, `ssh web-01.lab` et
`ssh web-02.lab` vous connectent aux agents. Votre compte a les droits `sudo`
sur les trois machines.

## Ce que vous devez obtenir

1. `web-02.lab` est accepté par le serveur.
2. Un groupe Rudder dynamique nommé `Collecteurs` contient `web-01.lab` et
   `web-02.lab`, sans le serveur. Son critère porte sur la propriété `role`.
3. Sur les deux agents, le paquet `prometheus-node-exporter` est installé et
   son service tourne. Le compte `supervision` existe.
4. Sur chaque agent, l'exporteur publie la métrique `collecte_site` avec le
   site que porte la propriété `site` de ce node.
5. Une directive nommée `Telnet interdit` vérifie que le paquet
   `inetutils-telnet` est absent des deux agents, en mode Audit. Le paquet
   reste installé, et le serveur montre l'écart.
6. Si quelqu'un modifie le fichier de la métrique, le run suivant le remet.
7. Si le site change dans la propriété d'un node, le fichier de la métrique de
   ce node suit, sans autre intervention de votre part.
8. `rudder.lab` n'a ni l'exporteur, ni le compte, ni le fichier.

N'installez rien à la main : c'est Rudder qui doit le faire.

L'épreuve est réussie à partir de 80 % des contrôles de la correction.
Certains points sont éliminatoires : les points 1, 2, 5, 7 et 8, et le compte `supervision` du
point 3. S'il en manque un, l'épreuve échoue, quel que soit le score.

## Les repères

- Les propriétés à poser :

  | Node | `role` | `site` |
  | --- | --- | --- |
  | `web-01.lab` | `collecte` | `lyon` |
  | `web-02.lab` | `collecte` | `nantes` |

- L'exporteur lit les fichiers `.prom` du dossier
  `/var/lib/prometheus/node-exporter/`. Le fichier à écrire est
  `/var/lib/prometheus/node-exporter/site.prom`.
- Pour `web-01.lab`, ce fichier contient cette ligne :

  ```text
  collecte_site{site="lyon"} 1
  ```

- Juste après l'acceptation, la mise à jour des politiques de `web-02.lab` peut
  échouer pendant quelques minutes. Lancez deux runs avant de chercher une
  erreur.
- Le mot de passe de `supervision` peut rester verrouillé.

## Comment vous saurez que ça marche

Sur chaque agent, lisez les métriques de l'exporteur :

```bash
curl -s http://localhost:9100/metrics | grep collecte
```

Puis lancez la correction :

```bash
dsoxlab check rudder-epreuve-bases
```
