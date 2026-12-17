# Exam: Rudder basics

## The situation

The operations team wants to follow the load of its two web servers. Each one
must run the Prometheus metrics exporter, which answers on port 9100. The
monitoring team needs an account on these machines.

Each server also publishes the site where it is hosted, as a metric. This site
is carried by a node property in Rudder, and never written by hand in a file.

`web-02.lab` was just installed. Its agent sent its inventory to the server and
waits to be accepted.

Last, both servers still have the `telnet` client. The security team wants to
see in Rudder where it is installed, but a tool still uses it: it must not be
removed for now.

The server runs Rudder 9.2.2. Its interface opens at
`https://10.10.150.11/rudder`, with the account `admin`
and the password `Admin-Rudder-Lab`.

If you follow this lab in the training space (TUI), the session is already open
on `rudder.lab`. Otherwise, start the lab: `dsoxlab run rudder-epreuve-bases`.
From this session, `ssh web-01.lab` and `ssh web-02.lab` connect you to the
agents. Your account has `sudo` rights on the three machines.

## What you must get

1. `web-02.lab` is accepted by the server.
2. A dynamic Rudder group named `Collecteurs` contains `web-01.lab` and
   `web-02.lab`, without the server. Its criterion uses the property `role`.
3. On both agents, the package `prometheus-node-exporter` is installed and its
   service runs. The account `supervision` exists.
4. On each agent, the exporter publishes the metric `collecte_site` with the
   site carried by the property `site` of this node.
5. A directive named `Telnet interdit` checks that the package
   `inetutils-telnet` is absent from both agents, in Audit mode. The package
   stays installed, and the server shows the gap.
6. If someone edits the metric file, the next run puts it back.
7. If the site changes in the property of a node, the metric of this node
   follows, with no other action from you.
8. `rudder.lab` has neither the exporter, nor the account, nor the file.

Do not install anything by hand: Rudder must do it.

You pass the exam with 80 % of the checks of the grading. Some points are
eliminating: points 1, 2, 5, 7 and 8, and the account `supervision` of
point 3. If one of them is missing, you fail the exam, whatever your score.

## Landmarks

- The properties to set:

  | Node | `role` | `site` |
  | --- | --- | --- |
  | `web-01.lab` | `collecte` | `lyon` |
  | `web-02.lab` | `collecte` | `nantes` |

- The exporter reads the `.prom` files of the folder
  `/var/lib/prometheus/node-exporter/`. The file to write is
  `/var/lib/prometheus/node-exporter/site.prom`.
- For `web-01.lab`, this file contains this line:

  ```text
  collecte_site{site="lyon"} 1
  ```

- Right after the acceptance, the policy update of `web-02.lab` can fail for a
  few minutes. Run the agent twice before you look for an error.
- The password of `supervision` can stay locked.

## How you will know it works

On each agent, read the metrics of the exporter:

```bash
curl -s http://localhost:9100/metrics | grep collecte
```

Then run the check:

```bash
dsoxlab check rudder-epreuve-bases
```
