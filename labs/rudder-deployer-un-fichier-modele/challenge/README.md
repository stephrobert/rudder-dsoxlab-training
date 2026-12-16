# Challenge: Announce the right datacenter on each nginx server

## The situation

The company has nginx servers in two datacenters, Paris and Lyon. When a
customer reports a problem, the team wants to know at once which datacenter
answered. Each nginx server must therefore announce it in its answers, with the
`X-Datacenter` header.

The file is almost the same everywhere. Only the name of the datacenter
changes. You do not want to write one file per machine: other servers will
follow.

The interface opens at `https://10.10.150.11/rudder`, with the `admin`
account and the `Admin-Rudder-Lab` password.

If you follow this lab in the training workspace (TUI), the session is
already open on `rudder.lab`. Otherwise, start the lab:
`dsoxlab run rudder-deployer-un-fichier-modele`. From that session,
`ssh web-01.lab` and `ssh web-02.lab` connect you to the agents. Your account
has `sudo` rights on all three machines.

## What you must obtain

1. On each agent, the file `/etc/nginx/conf.d/datacenter.conf` contains the
   value carried by that machine. A single directive writes this file on both
   agents.
2. On each agent, nginx announces that value in its answers.
3. If someone edits the file by hand, the next run restores it.
4. When a run changes the file, nginx reads its configuration again without
   anyone taking care of it.
5. The file does not exist on `rudder.lab`, which is not an nginx server.
6. The rule is 100 % compliant.

## Landmarks

- The Rudder group `Serveurs nginx` (nginx servers) already exists and contains
  both agents. Do not change it.
- Each agent already carries the property `datacenter`. Do not change its
  value.
- For Paris, the file contains this line:

  ```text
  add_header X-Datacenter "paris";
  ```

- The technique is your choice, and so are the names of the rule and of the
  directive.

## How you will know it works

On an agent, look at the headers of the answer:

```bash
curl -I http://localhost
```

The tests force runs on both agents, then read the file, the answer of nginx
and the rule in the API. They also edit the file on one agent to see whether
Rudder restores it:

```bash
dsoxlab check rudder-deployer-un-fichier-modele
```
