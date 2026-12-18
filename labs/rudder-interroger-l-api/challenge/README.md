# Challenge: Configure an API server without the web interface

## The situation

`web-02.lab` becomes an API server. It must receive the file
`/etc/service-api.conf`. The directive `Configuration API` describes this file,
and the dynamic group `Serveurs API` gathers the machines that carry the
property `role=api`. This group is empty, and no rule links the two yet.

The team wants everything done through the API, from the workstation
`web-01.lab`, with `curl` and `jq`. It has already set the property
`site=lyon` on `web-02.lab`: it must stay.

The interface opens at `https://10.10.150.11/rudder`, with the account `admin`
and the password `Admin-Rudder-Lab`. Use it only to create the API accounts.

If you follow this lab in the training space (TUI), the session is already
open on `web-01.lab`. Otherwise, start the lab:
`dsoxlab run rudder-interroger-l-api`. The name `rudder.lab` resolves there,
and `curl`, `jq` and `openssl` are installed. The server presents a
certificate for the name `rudder.lab`.

## What you must obtain

1. An API account `lecture-lab`, **read only**, with an **end date**.
2. Its token is stored in `/home/ansible/entete-lecture`, on one line
   `X-API-Token: <token>`. The file is in `0600`, and the token appears in no
   shell history.
3. `web-02.lab` carries the property `role=api`, and keeps `site=lyon`.
4. An enabled rule `Configuration des serveurs API` links the directive
   `Configuration API` to the group `Serveurs API`, and to nothing else.
5. After a run, `/etc/service-api.conf` is on `web-02.lab`, and not on
   `web-01.lab`.
6. The file `/home/ansible/conformite.json` holds the answer of the API to the
   compliance request for this rule, as the API returned it.

To write, create a second account with write access, for example
`ecriture-lab`. Its name is not checked.

## Landmarks

- `Full access` is preselected in the form that creates an account.
- A token pasted in the terminal, or passed through a variable, stays in the
  history. Paste it into the file with `vi`.
- A `success` from the API does not prove that the machine changed: read the
  object again, then start a run.
- To start over, `dsoxlab reset rudder-interroger-l-api` puts the fleet back in
  its starting state.

## How you will know it works

On `web-02.lab`, start a run and read the file:

```bash
ssh web-02.lab
sudo rudder agent run
cat /etc/service-api.conf
```

The tests read the accounts, the properties and the rule through the API, start
a run on each agent, then check your header file and your answer. Leave the
workstation session (`exit`) before the check: the shell writes its history
only when it exits.

```bash
dsoxlab check rudder-interroger-l-api
```
