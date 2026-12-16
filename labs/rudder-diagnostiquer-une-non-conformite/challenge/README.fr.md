# Challenge : Ramener une règle à 100 %

## La situation

Un portail tourne sur `web-01.lab` et `web-02.lab`. Dans Rudder, la règle
`Outils du portail` prépare ces deux serveurs : elle pose deux fichiers et
installe l'outil `pv`, qui affiche l'avancement d'une copie.

La règle vient d'être mise en service, et elle est sous 100 %. Une dizaine de
minutes plus tard, elle baissera encore, sans que personne ait touché à Rudder.
Les deux baisses n'ont pas la même cause.

À vous de trouver les deux causes et de les corriger.

## Pour commencer

Si vous suivez ce lab dans l'espace de formation (TUI), la session est déjà
ouverte sur `rudder.lab`. Sinon, lancez le lab :
`dsoxlab run rudder-diagnostiquer-une-non-conformite`.

Sur `rudder.lab`, lancez ce script. Il met la règle en service et pose les deux
pannes :

```bash
~/challenge.sh
```

Attendez le message `Le challenge est prêt.` : il faut une à trois minutes. Ne
lisez pas le contenu du script, il donne les réponses.

L'interface s'ouvre à `https://10.10.150.11/rudder`, avec le compte `admin`
et le mot de passe `Admin-Rudder-Lab`. Depuis `rudder.lab`, `ssh web-01.lab` et
`ssh web-02.lab` vous connectent aux agents. Votre compte a les droits `sudo`
sur les trois machines.

## Ce que vous devez obtenir

1. `pv` est installé par Rudder sur les deux serveurs, quelle que soit sa
   version.
2. Les deux machines envoient de nouveau leurs rapports au serveur.
3. La règle `Outils du portail` est à 100 %.

## Les limites à respecter

- Corrigez les objets qui existent. Ne supprimez, ne détachez et ne désactivez
  ni la règle, ni une directive, ni une machine.
- Ne créez pas d'autre directive pour remplacer celle du paquet.
- Ne passez rien en Audit : Rudder doit continuer à corriger les deux serveurs.

## Les repères

- Vous pouvez chercher la première cause tout de suite. La seconde se voit dans
  l'interface au bout d'une dizaine de minutes.
- L'interface dit **où** est le problème. Le run, sur la machine, dit
  **pourquoi**.
- Un agent que vous venez de réparer peut afficher encore une erreur pendant
  environ cinq minutes, parce qu'il garde la trace de ses échecs.

## Comment vous saurez que ça marche

Dans l'interface, la règle est turquoise, à 100 %, sans aucune part grise. Sur
chaque agent, le run se termine par `Reports sent.` et n'affiche aucune ligne en
`error` :

```bash
sudo rudder agent run
```

Les tests forcent un run sur chaque agent, puis lisent la directive, le paquet
installé et les rapports que le serveur a reçus :

```bash
dsoxlab check rudder-diagnostiquer-une-non-conformite
```
