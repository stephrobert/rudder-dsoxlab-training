# Challenge : La règle qui n'arrive pas

## La situation

La règle `Journaux du datacenter` installe `rsyslog`, le service qui gère les
journaux, sur les machines du groupe `Datacenter Nord`. `web-01.lab` et
`web-02.lab` en font partie toutes les deux. Pourtant, `rsyslog` est installé
sur `web-02.lab`, et pas sur `web-01.lab`.

Vos collègues ont déjà relancé l'agent plusieurs fois sur `web-01.lab` : son
run n'affiche aucune erreur. La règle est activée, et la directive est juste.

Profitez de l'intervention pour une seconde demande : `web-01.lab` vient
d'être installée dans la baie B12, et c'est la machine elle-même qui doit le
déclarer.

L'interface s'ouvre à `https://10.10.150.11/rudder`, avec le compte `admin`
et le mot de passe `Admin-Rudder-Lab`.

Si vous suivez ce lab dans l'espace de formation (TUI), la session est déjà
ouverte sur `rudder.lab`. Sinon, lancez le lab :
`dsoxlab run rudder-regler-un-conflit-de-proprietes`. Depuis cette session,
`ssh web-01.lab` et `ssh web-02.lab` vous connectent aux agents. Votre compte
a les droits `sudo` sur les trois machines.

## Ce que vous devez obtenir

1. La propriété `rack`, de valeur `B12`, sur `web-01.lab`. Elle vient de
   l'inventaire de la machine : ne la posez pas dans l'interface.
2. Un groupe **dynamique** nommé `Baie B12`, dont le critère porte sur cette
   propriété. Il contient `web-01.lab`, et aucune autre machine.
3. Un groupe **dynamique** nommé `Paiement Nord`, qui cite les groupes
   `Datacenter Nord` et `Equipe paiement`.
4. `web-01.lab` appartient à l'équipe paiement et doit envoyer ses journaux
   chez elle : la machine hérite de la propriété `log_server` avec la valeur
   `logs-paiement.lab`.
5. La règle `Journaux du datacenter` est appliquée sur `web-01.lab` :
   `rsyslog` y est installé et son service est actif.

N'installez rien à la main : c'est Rudder qui doit le faire.

## Les repères

D'autres machines dépendent des groupes `Datacenter Nord` et
`Equipe paiement` : ne changez ni leurs critères, ni leurs propriétés. La
propriété `log_server` ne doit être posée nulle part ailleurs, ni sur une
machine, ni sur un autre groupe. Ne modifiez pas non plus la règle.

## Comment vous saurez que ça marche

Les tests lisent les propriétés, les groupes et la règle dans l'API du
serveur. Ils forcent un run sur `web-01.lab`, puis y cherchent `rsyslog`.

```bash
dsoxlab check rudder-regler-un-conflit-de-proprietes
```
