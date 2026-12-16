# Challenge : faire d'un serveur nu le portail interne avec Rudder

Ce lab n'a pas de cours. Vous réunissez seul ce que vous avez appris dans les
quatre leçons du module : les propriétés et les groupes, les paquets, les
comptes, les fichiers modèles.

Vous partez d'un serveur Rudder et de deux agents déjà acceptés. Il n'y a
encore ni groupe, ni directive, ni règle.

## Ce que vous allez démontrer

- Désigner une machine par ce qu'elle porte, et non par son nom.
- Amener cette machine à l'état voulu sans toucher aux autres.
- Écrire une valeur à un seul endroit et la faire arriver jusqu'au service.
- Laisser Rudder réparer ce que quelqu'un a défait.

## Comment c'est noté

Sept tests lisent l'état des machines. Ils modifient aussi une propriété, un
fichier et un compte pour voir si Rudder suit, puis remettent la propriété à sa
valeur. Comptez plusieurs minutes pour la correction complète.

Les noms de la règle et des directives sont libres, comme le choix des
techniques.

L'énoncé est dans [challenge/README.fr.md](challenge/README.fr.md).
