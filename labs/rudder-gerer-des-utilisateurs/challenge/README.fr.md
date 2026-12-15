# Challenge : Ouvrir un compte à une nouvelle collègue

## La situation

Léa rejoint l'équipe support. Elle doit pouvoir se connecter aux serveurs de
sauvegarde et y lire les journaux du système. Elle n'a rien à faire sur les
serveurs web.

Aujourd'hui, il n'y a qu'un serveur de sauvegarde, `web-02.lab`. D'autres
suivront : le compte doit donc venir de Rudder, pas d'une commande tapée à la
main.

L'interface s'ouvre à `https://10.10.150.11/rudder`, avec le compte `admin`
et le mot de passe `Admin-Rudder-Lab`.

Si vous suivez ce lab dans l'espace de formation (TUI), la session est déjà
ouverte sur `rudder.lab`. Sinon, lancez le lab :
`dsoxlab run rudder-gerer-des-utilisateurs`. Depuis cette session,
`ssh web-01.lab` et `ssh web-02.lab` vous connectent aux agents. Votre compte
a les droits `sudo` sur les trois machines.

## Ce que vous devez obtenir

1. Sur `web-02.lab`, le compte `lea` existe. Son groupe principal est
   `support`.
2. Ni le compte `lea` ni le groupe Unix `support` n'existent sur `web-01.lab`.
3. `lea` est aussi membre du groupe `adm`, qui existe déjà sous Debian et
   donne le droit de lire les journaux.
4. `lea` se connecte avec sa clé SSH, et son mot de passe est verrouillé.
5. Si quelqu'un supprime le compte `lea` à la main, le run suivant le recrée.
6. Si le compte et le groupe `support` disparaissent tous les deux, un seul run
   suffit pour remettre l'un et l'autre.
7. La règle est conforme à 100 %.

## Les repères

- Le groupe Rudder `Serveurs de sauvegarde` existe déjà, et il contient la
  bonne machine. Ne le modifiez pas.
- La clé publique de Léa est dans le fichier `~/cles/lea.pub`, sur
  `rudder.lab`. Sa clé privée est à côté, dans `~/cles/lea` : elle vous sert à
  essayer la connexion.
- Les noms des directives et de la règle sont libres. Choisissez-les bien : le
  point 6 en dépend.

## Comment vous saurez que ça marche

Les tests forcent des runs, puis regardent les comptes sur les deux agents et
la règle dans l'API. Ils suppriment aussi le compte `lea`, puis le compte et
son groupe, pour voir si Rudder les remet. Fermez vos connexions ouvertes avec
le compte `lea` avant de lancer la commande :

```bash
dsoxlab check rudder-gerer-des-utilisateurs
```
