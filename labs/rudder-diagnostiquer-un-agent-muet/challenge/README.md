# Challenge: Troubleshoot a Rudder agent that no longer reports

## The situation

The fleet has three accepted nodes: `rudder.lab` (the server itself),
`web-01.lab` and `web-02.lab`. Since the start of the lab, the server
receives nothing from `web-01.lab`: the date of its last report no longer
moves.

The interface opens at `https://10.10.150.11/rudder`, with the account
`admin` and the password `Admin-Rudder-Lab`.

If you follow this lab in the training workspace (TUI), the session is
already open on `rudder.lab`. Otherwise, start the lab:
`dsoxlab run rudder-diagnostiquer-un-agent-muet`. From this session,
`ssh web-01.lab` connects you to `web-01.lab`. Your account has `sudo`
rights on the three machines.

## What you must obtain

1. The cause of the failure found and fixed, on the server or on the agent.
2. A run of `web-01.lab` that ends without an error line and sends its
   report.
3. This report received by the server.
4. The rest of the fleet untouched: `web-02.lab` and the server's own agent
   still report.

Do not delete `web-01.lab` from the server to enroll it again: find what
blocks it.

## Landmarks

Follow the chain of the course, link by link: is the agent running, does
it know its server, can it reach it, is it in an allowed network, does the
server still recognize it? The agent run often names the lead.

If you left a course failure on `web-02.lab`, finish the course cleanup
before running the tests.

## How you will know it works

The tests compare the key of `web-01.lab` with the one the server expects.
Then they force a run on `web-01.lab` and on `web-02.lab`, and ask the
server API for the date of the last report received.

```bash
dsoxlab check rudder-diagnostiquer-un-agent-muet
```
