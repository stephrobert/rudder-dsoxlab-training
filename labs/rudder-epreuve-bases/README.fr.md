# Épreuve : les bases de Rudder

Cette épreuve clôt le premier niveau de la formation Rudder. Elle n'a ni cours
ni indice. Vous réunissez seul ce que vous avez appris : accepter une machine,
la cibler par une propriété et un groupe, la faire converger vers un état
voulu, vérifier sans appliquer, et laisser Rudder réparer une dérive.

Vous partez d'un serveur Rudder, d'un agent accepté et d'un second agent qui
attend d'être accepté. Il n'y a encore ni groupe, ni propriété, ni directive,
ni règle.

## Durée

Comptez 90 minutes. La correction complète prend plusieurs minutes de plus.

## Comment c'est noté

Dix tests lisent l'état du serveur et des deux agents. Certains défont une
partie du travail pour voir si Rudder la refait : ils modifient un fichier et
changent une propriété, puis remettent la propriété à sa valeur.

L'épreuve est réussie à partir de 80 % des contrôles de la correction.
Certains contrôles sont éliminatoires : l'énoncé les nomme. S'il en manque un,
l'épreuve échoue, quel que soit le score. La correction donne la note, le
verdict et l'intitulé de chaque point manqué, par exemple « Le serveur n'a rien
reçu ». Elle ne dit pas pourquoi ce point a échoué.

Les noms de la règle et des directives sont libres, sauf celui de la directive
en mode Audit, imposé par l'énoncé. Le nom du groupe, `Collecteurs`, et la
propriété qui le remplit, `role`, sont imposés eux aussi. Le choix des
techniques est libre.

L'énoncé est dans [challenge/README.fr.md](challenge/README.fr.md).
