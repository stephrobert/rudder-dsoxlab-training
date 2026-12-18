# Challenge : Livrer la version 1.1 du réglage du noyau

## La situation

La technique `noyau_lab` règle `vm.swappiness` sur web-02. Sa version 1.0 est
déposée sur le serveur. La directive « Noyau web-02 » l'emploie, dans la
règle du même nom, qui ne vise que web-02 : le noyau de web-02 tourne avec un
swappiness de 10.

Un collègue a écrit la version 1.1, qui active aussi le routage IPv4
(`net.ipv4.ip_forward`). Elle est commitée dans le dépôt `~/noyau_lab`, et
elle n'a jamais quitté la machine jetable.

Si vous suivez ce lab dans l'espace de formation (TUI), la session est déjà
ouverte sur `poste-rudder.lab`. Sinon, lancez le lab :
`dsoxlab run rudder-deposer-une-technique`. Votre compte a les droits `sudo`.

Le compte API `depot-lab` peut écrire. Son jeton est rangé dans
`~/.rudder-jeton`, sur une ligne `X-API-Token: …`. Le certificat du serveur
est dans `~/rudder.pem`.

## Ce que vous devez obtenir

1. le serveur liste `noyau_lab` en version 1.1 ;
2. la directive « Noyau web-02 » emploie la 1.1, avec `swappiness` à `10` et
   `routage` à `1` ;
3. après un run, le noyau de web-02 lit 10 pour `vm.swappiness` et 1 pour
   `net.ipv4.ip_forward` ;
4. web-01 n'a pas bougé : 60 et 0 ;
5. un écart posé à la main sur web-02 est réparé au run suivant.

Gardez la directive « Noyau web-02 » : ne la remplacez pas par une autre.

## Les repères

- L'API se joint depuis la machine jetable par
  `curl --cacert ~/rudder.pem -H @$HOME/.rudder-jeton https://rudder.lab/rudder/api/latest/…`.
- Lire le noyau d'une machine :
  `ssh web-02.lab /usr/sbin/sysctl -n vm.swappiness net.ipv4.ip_forward`.
  Sans `sudo`, `sysctl` n'est pas dans le `PATH`, d'où le chemin complet.
- Lancer un run tout de suite : `ssh web-02.lab sudo rudder agent run`.

## Comment vous saurez que ça marche

```bash
dsoxlab check rudder-deposer-une-technique
```

Les tests lisent la technique et la directive par l'API du serveur. Ils
lancent ensuite un run sur web-02 et lisent son noyau, puis un run sur web-01.
Enfin, ils remettent web-02 à 60 et 0, fichier compris, et regardent si le
run suivant rétablit les valeurs de la 1.1.
