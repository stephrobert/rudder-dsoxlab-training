# Automate Rudder in Python with requests

A script that creates an object through the API works once. Run again, it
creates a duplicate or fails. A script you can run again at any time first
reads what exists, compares it with what it wants, and writes only when there
is a gap. You will set up a Python environment, call the API with `requests`,
handle errors, then write a function that brings a group to the wanted state
and prove it in the server log.

Related page: [Automate Rudder in Python](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/api-python/).
Keep it open: it details every function of the script.

## 🔧 Before you start

If you follow this course in the training space (TUI), the lab is already
started. Otherwise, start it:

```bash
dsoxlab run rudder-automatiser-en-python
```

You are connected to `web-01.lab`, with the `ansible` account. The name
`rudder.lab` resolves there, and `python3`, `curl` and `openssl` are installed.
The web interface opens at `https://10.10.150.11/rudder`, with the account
`admin` and the password `Admin-Rudder-Lab`.

The course runs in a folder of its own. Create it and move into it:

```bash
mkdir ~/rudder-cours
cd ~/rudder-cours
```

## 🐍 Exercise 1: create the virtual environment

A virtual environment keeps the script's libraries apart from the system ones.
Create it:

```bash
python3 -m venv venv
```

**Your turn:** does the command succeed? Read the output and `echo $?`.

**Answer:** no. The exit code is 1, and the message says why:

```text
The virtual environment was not created successfully because ensurepip is not
available.  On Debian/Ubuntu systems, you need to install the python3-venv
package using the following command.

    apt install python3.13-venv
```

Debian ships the `venv` module without `pip`. Install the package, then run the
same command again: it completes the `venv` folder left by the failure.

```bash
sudo apt install -y python3-venv
python3 -m venv venv
venv/bin/pip install requests==2.34.2
```

The last line from `pip` reads:

```text
Successfully installed certifi-2026.11.20 charset_normalizer-3.5.3 idna-3.22 requests-2.34.2 urllib3-2.8.1
```

`requests` pulls four dependencies. The version is pinned: the script will
behave the same way next night and in six months.

## 🔑 Exercise 2: the token and the certificate

In the interface, open **Users & access**, then **API accounts**. Create an
account `cours-python` with `Full access`, and an end date one week away. Copy
the token.

The script will read the token from an environment variable. Store it without
displaying it or sending it to the history:

```bash
read -rs RUDDER_TOKEN
export RUDDER_TOKEN
```

`read -rs` waits for a line without displaying it. Paste the token, then Enter.

**Your turn:** how do you check that the variable holds the token, without
displaying it?

**Answer:** display its length:

```bash
echo ${#RUDDER_TOKEN}
```

A Rudder token is 32 characters long. Another number means a character is
missing or a space was pasted along.

Copy the server certificate, which `requests` will use to check the server:

```bash
scp rudder.lab:/opt/rudder/etc/ssl/server.cert rudder.pem
```

The previous lab shows how to compare its fingerprint with the server's.

## 🚫 Exercise 3: an HTTP error raises nothing

Write `groupes.py`:

```python
"""Reads the list of groups."""
import os

import requests

API = "https://rudder.lab/rudder/api/24"
HEADERS = {"X-API-Token": os.environ["RUDDER_TOKEN"]}

r = requests.get(f"{API}/groups", headers=HEADERS, verify="rudder.pem", timeout=10)
print("HTTP code:", r.status_code)
print("end of script")
```

Run it with a wrong token. The variable only applies to this command:

```bash
RUDDER_TOKEN=wrong venv/bin/python groupes.py
echo $?
```

**Your turn:** what is the exit code? What does a `cron` job running this script
every night conclude?

**Answer:** the script prints `HTTP code: 401`, then `end of script`, and exits
with 0. `requests` returns the response, whatever its code. The `cron` job
believes everything went fine.

Add, right after the call:

```python
r.raise_for_status()
```

Run again with the wrong token. The script stops on a traceback that ends with:

```text
requests.exceptions.HTTPError: 401 Client Error: Unauthorized for url: https://rudder.lab/rudder/api/24/groups
```

The exit code is 1, and `end of script` is no longer printed. Run again without
the prefix, with your real token: `HTTP code: 200`.

## ⚖️ Exercise 4: compare what exists with what you want

The server returns many more fields than you write: an id, dates, default
values. So you do not compare two whole objects. You check that every wanted
field is found in the real object. Write `contient.py`:

```python
def contains(real, wanted):
    if isinstance(wanted, dict):
        return isinstance(real, dict) and all(k in real and contains(real[k], v) for k, v in wanted.items())
    if isinstance(wanted, list) and isinstance(real, list):
        return all(any(contains(r, v) for r in real) for v in wanted)
    return real == wanted


real = {"id": "r1", "displayName": "Course rule", "enabled": True, "directives": ["d1", "d2"]}
print(contains(real, {"displayName": "Course rule", "directives": ["d1"]}))
print(contains(real, {"displayName": "Course rule", "directives": ["d3"]}))
print(contains(real, {"displayName": "Course rule", "enabled": False}))
```

**Your turn:** predict the three lines before running
`venv/bin/python contient.py`.

**Answer:** `True`, `False`, `False`. The first one is true although the rule
also carries `d2`: `contains` checks that what you want is there, not that
there is nothing else. A directive added by hand will not be seen. If "nothing
else" matters, test it separately.

## 🔁 Exercise 5: a group you can run again

Write `groupe.py`. It reads the groups, looks for the one with the wanted name,
then creates it, fixes it or leaves it. Two places are left for you to
complete, marked `…`:

```python
"""Brings the course group to the wanted state."""
import os
import sys

import requests

API = "https://rudder.lab/rudder/api/24"

session = requests.Session()
session.headers["X-API-Token"] = os.environ["RUDDER_TOKEN"]
session.verify = "rudder.pem"


def call(method, path, body=None):
    r = session.request(method, API + path, json=body, timeout=10)
    if not r.ok:
        sys.exit(f"{method} {path}: HTTP {r.status_code}")
    return r.json()["data"]


def contains(real, wanted):
    if isinstance(wanted, dict):
        return isinstance(real, dict) and all(k in real and contains(real[k], v) for k, v in wanted.items())
    if isinstance(wanted, list) and isinstance(real, list):
        return all(any(contains(r, v) for r in real) for v in wanted)
    return real == wanted


def ensure(kind, wanted):
    found = [o for o in call("GET", "/" + kind)[kind] if o["displayName"] == wanted["displayName"]]
    if not found:
        ident = call("PUT", "/" + kind, wanted)[kind][0]["id"]
        print(kind, ": created", ident)
        return ident
    ident = found[0]["id"]
    if …:
        print(kind, ": already compliant", ident)
    else:
        call("…", f"/{kind}/{ident}", wanted)
        print(kind, ": fixed", ident)
    return ident


ensure("groups", {
    "displayName": "Course group",
    "dynamic": True,
    "query": {"select": "node", "composition": "and", "where": [
        {"objectType": "node", "attribute": "nodeHostname", "comparator": "eq", "value": "web-01.lab"}]},
})
```

**Your turn:** which condition says that the object found is already
compliant? And which HTTP method changes an existing object, without changing
its id?

**Answer:** the condition is `contains(found[0], wanted)`, the function of
exercise 4. The method is `POST` on the id of the object: `PUT` on `/groups`
would create a second one. The two completed lines are therefore
`if contains(found[0], wanted):` and
`call("POST", f"/{kind}/{ident}", wanted)`.

Run it twice:

```bash
venv/bin/python groupe.py
venv/bin/python groupe.py
```

The first time prints `groups : created` followed by the id. The second prints
`groups : already compliant` with the same id. `sys.exit` with a message exits
with 1: with a wrong token, the script prints `GET /groups: HTTP 401` and stops
before writing anything.

"Already compliant" is what the script says. The server, for its part, logs
every call. Open a second terminal on `rudder.lab` (`ssh rudder.lab`) and count
the writes the API received:

```bash
sudo grep -c 'POST /rudder/api' /var/log/rudder/apache2/access.log
```

The log belongs to `root`. Before its first rotation, its mode is `0644`
(`root:root`). After it, its mode becomes `0640` (`root:adm`) and reading
without `sudo` is denied. With `sudo`, the command works in both cases. Note
the number.

Now simulate a gap. In `groupe.py`, replace `"dynamic": True` with
`"dynamic": False`, and run the script twice.

**Your turn:** what does each run say, and by how much does the counter grow
after each one?

**Answer:** the first run prints `groups : fixed`, and the counter grows by 1.
The last `POST` line of the log shows the call, with the client
`python-requests/2.34.2`:

```text
"POST /rudder/api/24/groups/<id> HTTP/1.1" 200 1248 "-" "python-requests/2.34.2"
```

The second run prints `groups : already compliant`, and the counter does not
move. Put `"dynamic": True` back and run once more, to return to the dynamic
group.

## 📊 Exercise 6: read the state of each machine

Write `etats.py`:

```python
"""Compliance of each machine, with its rules."""
import os

import requests

API = "https://rudder.lab/rudder/api/24"
HEADERS = {"X-API-Token": os.environ["RUDDER_TOKEN"]}

r = requests.get(f"{API}/nodes/compliance", params={"level": 2}, headers=HEADERS, verify="rudder.pem", timeout=10)
r.raise_for_status()
for n in r.json()["data"]["nodes"]:
    print(n["name"], …)
```

**Your turn:** complete the `print`. After the name, it must print the
compliance (field `compliance`), its detail (field `complianceDetails`), then
the number of rules followed by the word `rule(s)`. The field `rules` is
missing when no rule applies to the machine.

**Answer:**

```python
    print(n["name"], n["compliance"], n["complianceDetails"], len(n.get("rules", [])), "rule(s)")
```

`n.get("rules", [])` returns an empty list when the field is missing, where
`n["rules"]` would raise an error.

Run it: `venv/bin/python etats.py`. Each machine prints `0.0 {} 0 rule(s)`.

**Your turn:** is a compliance of `0.0` a failing machine?

**Answer:** no. `complianceDetails` is empty and no rule touches the machine:
there is nothing to measure. The number alone is not enough. A report must read
the details to tell "nothing to report" from a machine in error, or from a
machine that has not run its policy yet.

## 🧹 Cleanup

In the interface, delete the group `Course group` (menu **Node management**,
then **Groups**) and the API account `cours-python`. On `web-01.lab`, forget
the token and remove the course folder:

```bash
unset RUDDER_TOKEN
cd
rm -r ~/rudder-cours
```

The `python3-venv` package stays installed: the challenge needs it. From your
workstation, check that the challenge is not started:

```bash
dsoxlab check rudder-automatiser-en-python
```

The score is 0.

## 🎯 The challenge

A cache server must receive its configuration file, through a script you can
run again every night. The statement details what is expected:

```bash
dsoxlab challenge rudder-automatiser-en-python
```
