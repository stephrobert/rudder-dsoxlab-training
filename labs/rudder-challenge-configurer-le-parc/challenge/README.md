# Challenge: turn a bare server into the internal portal with Rudder

## The situation

The company is opening an internal portal. Apache will serve it on
`web-01.lab`. Nadia will look after it and needs an account on that machine.

The portal also sends visitors to the help site. The address of that site
depends on the branch office, and it will change. You want to edit it in a
single place, in Rudder, and never in a file.

`web-02.lab` has nothing to do with the portal. That machine must receive
nothing.

The interface opens at `https://10.10.150.11/rudder`, with the `admin`
account and the `Admin-Rudder-Lab` password.

If you follow this lab in the training workspace (TUI), the session is
already open on `rudder.lab`. Otherwise, start the lab:
`dsoxlab run rudder-challenge-configurer-le-parc`. From that session,
`ssh web-01.lab` and `ssh web-02.lab` connect you to the agents. Your account
has `sudo` rights on all three machines.

## What you must obtain

1. A dynamic Rudder group called `Portail interne` (internal portal) contains
   `web-01.lab`, and no other machine. Its criterion uses the property
   `fonction`.
2. On `web-01.lab`, the `apache2` package is installed and its service is
   running.
3. On `web-01.lab`, the account `nadia` exists. Its primary group is `portail`.
4. On `web-01.lab`, a visit to `/aide` is redirected to the address carried by
   the property `site_aide`.
5. `web-02.lab` has neither Apache, nor the account, nor the file. `rudder.lab`
   has neither the account nor the file.
6. If someone edits the file or deletes the account, the next run restores them
   and Apache answers correctly again.
7. If the address changes in the property, the file and the answer of Apache
   change too, without any other action from you.

Install nothing by hand: Rudder must do it.

## Landmarks

- The two properties to set:

  | Property | Value |
  | --- | --- |
  | `fonction` | `portail-interne` |
  | `site_aide` | `https://aide-lyon.example.com/` |

- The file to write is `/etc/apache2/conf-enabled/aide.conf`. Apache reads every
  `.conf` file of that folder when it starts.
- For this address, the file contains this line:

  ```text
  Redirect "/aide" "https://aide-lyon.example.com/"
  ```

- Depending on the order of your directives, a command can fail on the first run
  and succeed on the next one. Do two runs before you look for a mistake.
- The password of `nadia` can stay locked. No SSH key is required.
- The help site does not really exist. Only the answer of Apache matters.

## How you will know it works

On `web-01.lab`, request the page and read the `Location` line of the answer:

```bash
curl -I http://localhost/aide
```

Then run the check:

```bash
dsoxlab check rudder-challenge-configurer-le-parc
```
