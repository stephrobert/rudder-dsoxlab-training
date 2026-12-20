# Exam: advanced Rudder

This exam closes the second level of the Rudder training. It has no course and
no hint. On your own, you bring together what you learned: write a technique
and its test case, deposit it through the API, drive its value with a node
property, and bring back a deleted rule without creating a new one.

You start from a Rudder server, two accepted agents and the disposable
machine of the module, with `rudderc`, the server certificate and an API
token. The groups exist. There is no `pg_connexions` technique, no
`pg_connexions` property, and no directive or rule of yours.

## Duration

Count two hours. The full grading takes a few more minutes.

## How it is graded

Six checks read the state of the server, of both agents and of the disposable
machine. Some undo part of the work to see whether Rudder does it again: they
change a property, then put its value back, and they modify a file. Another
one runs your test case on your technique, then on a damaged technique.

The exam is passed from 80 % of the grading checks. Some checks are
eliminatory: the statement names them. If one is missing, the exam fails,
whatever the score. The grading gives the score, the verdict and the title of
each point you missed. It does not say why that point failed.

The names of the directive and of the rule are free. The identifier of the
technique, the name of its parameter, the file written and the property are
set by the statement.

The statement is in [challenge/README.md](challenge/README.md).
