# Challenge : faire d'un serveur nu le portail interne avec Rudder

## La situation

L'entreprise ouvre un portail interne. Il sera servi par Apache sur
`web-01.lab`. Nadia s'en occupera et il lui faut un compte sur cette machine.

Le portail renvoie aussi vers le site d'aide. L'adresse de ce site dépend de
l'agence et elle changera. Vous voulez la modifier à un seul endroit, dans
Rudder, et jamais dans un fichier.

`web-02.lab` n'a rien à voir avec le portail. Cette machine ne doit rien
recevoir.

L'interface s'ouvre à `https://10.10.150.11/rudder`, avec le compte `admin`
et le mot de passe `Admin-Rudder-Lab`.

Si vous suivez ce lab dans l'espace de formation (TUI), la session est déjà
ouverte sur `rudder.lab`. Sinon, lancez le lab :
`dsoxlab run rudder-challenge-configurer-le-parc`. Depuis cette session,
`ssh web-01.lab` et `ssh web-02.lab` vous connectent aux agents. Votre compte
a les droits `sudo` sur les trois machines.

## Ce que vous devez obtenir

1. Un groupe Rudder dynamique nommé `Portail interne` contient `web-01.lab`, et
   aucune autre machine. Son critère porte sur la propriété `fonction`.
2. Sur `web-01.lab`, le paquet `apache2` est installé et son service tourne.
3. Sur `web-01.lab`, le compte `nadia` existe. Son groupe principal est
   `portail`.
4. Sur `web-01.lab`, une visite de `/aide` est renvoyée vers l'adresse que porte
   la propriété `site_aide`.
5. `web-02.lab` n'a ni Apache, ni le compte, ni le fichier. `rudder.lab` n'a ni
   le compte, ni le fichier.
6. Si quelqu'un modifie le fichier ou supprime le compte, le run suivant les
   remet et Apache répond de nouveau correctement.
7. Si l'adresse change dans la propriété, le fichier et la réponse d'Apache
   changent aussi, sans autre intervention de votre part.

N'installez rien à la main : c'est Rudder qui doit le faire.

## Les repères

- Les deux propriétés à poser :

  | Propriété | Valeur |
  | --- | --- |
  | `fonction` | `portail-interne` |
  | `site_aide` | `https://aide-lyon.example.com/` |

- Le fichier à écrire est `/etc/apache2/conf-enabled/aide.conf`. Apache lit tous
  les fichiers `.conf` de ce dossier à son démarrage.
- Pour cette adresse, le fichier contient cette ligne :

  ```text
  Redirect "/aide" "https://aide-lyon.example.com/"
  ```

- Selon l'ordre de vos directives, une commande peut échouer au premier run et
  réussir au suivant. Lancez deux runs avant de chercher une erreur.
- Le mot de passe de `nadia` peut rester verrouillé. Aucune clé SSH n'est
  demandée.
- Le site d'aide n'existe pas réellement. Seule la réponse d'Apache compte.

## Comment vous saurez que ça marche

Sur `web-01.lab`, demandez la page et lisez la ligne `Location` de la réponse :

```bash
curl -I http://localhost/aide
```

Puis lancez la correction :

```bash
dsoxlab check rudder-challenge-configurer-le-parc
```
