# Challenge : Installer un cache sur la bonne machine

## La situation

`web-02.lab` va servir de cache. Un collègue a déjà préparé la directive
`memcached`, qui veut ce paquet présent, mais il ne l'a rattachée à aucune
règle. Les deux agents ont le même système : il faut un moyen de désigner
`web-02.lab` sans écrire son nom dans le groupe.

D'autres caches arriveront plus tard. Il suffira alors de leur donner la même
propriété pour qu'ils reçoivent le paquet.

L'interface s'ouvre à `https://10.10.150.11/rudder`, avec le compte `admin`
et le mot de passe `Admin-Rudder-Lab`.

Si vous suivez ce lab dans l'espace de formation (TUI), la session est déjà
ouverte sur `rudder.lab`. Sinon, lancez le lab :
`dsoxlab run rudder-cibler-par-groupe`. Depuis cette session,
`ssh web-01.lab` et `ssh web-02.lab` vous connectent aux agents. Votre compte
a les droits `sudo` sur les trois machines.

## Ce que vous devez obtenir

1. La propriété `usage`, de valeur `cache`, sur `web-02.lab`. `web-01.lab`
   n'a pas cette propriété.
2. Un groupe **dynamique** nommé `Caches`, dont le critère porte sur cette
   propriété.
3. Ce groupe contient `web-02.lab`, et aucune autre machine.
4. Une règle activée, qui applique la directive `memcached` au groupe
   `Caches`. Le paquet est installé sur `web-02.lab` et son service
   `memcached` est actif.
5. `memcached` n'est installé ni sur `web-01.lab`, ni sur `rudder.lab`.

N'installez rien à la main : c'est Rudder qui doit le faire.

## Les repères

Ne modifiez pas la directive `memcached` : elle est juste. Le nom de la règle
est libre.

## Comment vous saurez que ça marche

Les tests lisent le groupe, la propriété et la règle dans l'API du serveur.
Ils forcent un run sur les trois machines, puis y cherchent le paquet.

```bash
dsoxlab check rudder-cibler-par-groupe
```
