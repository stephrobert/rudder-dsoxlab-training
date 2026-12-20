# Épreuve : Rudder avancé

Cette épreuve clôt le second niveau de la formation Rudder. Elle n'a ni cours
ni indice. Vous réunissez seul ce que vous avez appris : écrire une technique
et son cas de test, la déposer par l'API, piloter sa valeur par une propriété
du node, et remettre une règle supprimée sans en créer une nouvelle.

Vous partez d'un serveur Rudder, de deux agents acceptés et de la machine
jetable du module, avec `rudderc`, le certificat du serveur et un jeton d'API.
Les groupes existent. Il n'y a ni technique `pg_connexions`, ni propriété
`pg_connexions`, ni directive ou règle de votre part.

## Durée

Comptez deux heures. La correction complète prend plusieurs minutes de plus.

## Comment c'est noté

Six contrôles lisent l'état du serveur, des deux agents et de la machine
jetable. Certains défont une partie du travail pour voir si Rudder la refait :
ils changent une propriété, puis remettent sa valeur, et ils modifient un
fichier. Un autre joue votre cas de test sur votre technique, puis sur une
technique abîmée.

L'épreuve est réussie à partir de 80 % des contrôles de la correction.
Certains contrôles sont éliminatoires : l'énoncé les nomme. S'il en manque un,
l'épreuve échoue, quel que soit le score. La correction donne la note, le
verdict et l'intitulé de chaque point manqué. Elle ne dit pas pourquoi ce point
a échoué.

Les noms de la directive et de la règle sont libres. L'identifiant de la
technique, le nom de son paramètre, le fichier écrit et la propriété sont
imposés par l'énoncé.

L'énoncé est dans [challenge/README.fr.md](challenge/README.fr.md).
