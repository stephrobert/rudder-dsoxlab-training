# Exam: Rudder basics

This exam closes the first level of the Rudder course. It has no lesson and no
hint. On your own, you put together what you learned: accept a machine, target
it with a property and a group, bring it to the state you want, check without
applying, and let Rudder repair a drift.

You start with a Rudder server, one accepted agent and a second agent that
waits to be accepted. There is no group, no property, no directive and no rule
yet.

## Duration

Allow 90 minutes. The full check takes several more minutes.

## How it is graded

Ten tests read the state of the server and of both agents. Some of them undo
part of the work to see whether Rudder does it again: they edit a file and
change a property, then set the property back to its value.

You pass the exam with 80 % of the grading checks. Some checks are
eliminatory: the instructions name them. If one of them fails, you fail the
exam, whatever your score. The check gives the score, the verdict and the title
of each point you missed, for example "The server received nothing". It does
not say why that point failed.

The names of the rule and of the directives are your choice, except the name of
the directive in Audit mode, set by the instructions. The name of the group,
`Collecteurs`, and the property that fills it, `role`, are set too. The choice
of techniques is yours.

The instructions are in [challenge/README.md](challenge/README.md).
