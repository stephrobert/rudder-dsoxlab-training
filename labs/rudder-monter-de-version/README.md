# Upgrade Rudder, server and agents

With `apt`, the source decides which version you can install. As long as it
points to a precise version, `apt install` succeeds without upgrading anything.
You will read the installed version and the source of each machine, see that
trap on an agent, simulate the server upgrade without changing anything, then
find in the `dpkg` log what was really installed.

Related page: [Upgrade Rudder](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/monter-version-serveur/).
Keep it open: it gives the full procedure, backup included.

## 🔧 Before you start

If you follow this course in the training space (TUI), the lab is already
started. Otherwise, start it:

```bash
dsoxlab run rudder-monter-de-version
```

You are connected to the server `rudder.lab`. From this session,
`ssh web-01.lab` and `ssh web-02.lab` connect you to the agents. Your account
has `sudo` rights on the three machines.

The fleet runs 9.2.1. Do not upgrade it during the course: the upgrade, with
its two backups, is the challenge. Every exercise leaves the machines on 9.2.1.

## 🔍 Exercise 1: read the installed version

Display the version of the three Rudder packages on the server:

```bash
dpkg-query -W rudder-server rudder-agent rudder-relay
```

All three are at `9.2.1-debian13`. Now read the Rudder `apt` source:

```bash
cat /etc/apt/sources.list.d/rudder.list
```

**Your turn:** which part of the line sets the version?

**Answer:** the path `apt/9.2.1/`. The full line is:

```text
deb [arch=amd64 signed-by=/etc/apt/keyrings/rudder_apt_key.gpg] http://repository.rudder.io/apt/9.2.1/ trixie main
```

That repository only holds 9.2.1, and `apt/9.2.2/` only holds 9.2.2. The
`apt/9.2/` repository follows the branch and offers the latest 9.2.x: the
target version would change without you at the next release.

## 📦 Exercise 2: what apt can install

`apt policy` compares the installed version with the one `apt` would install:

```bash
apt policy rudder-server
```

The first lines are:

```text
rudder-server:
  Installed: 9.2.1-debian13
  Candidate: 9.2.1-debian13
```

`Candidate` is the version `apt` would pick. It equals `Installed`: with this
source, there is nothing to upgrade.

## 🪤 Exercise 3: an apt install that upgrades nothing

Connect to an agent:

```bash
ssh web-01.lab
```

**Your turn:** run `sudo apt install rudder-agent`, then `echo $?`. Did the
command succeed? Did it upgrade the agent?

**Answer:** it succeeded, with code 0, and upgraded nothing:

```text
rudder-agent is already the newest version (9.2.1-debian13).
...
Summary:
  Upgrading: 0, Installing: 0, Removing: 0, Not Upgrading: 0
```

The agent source still points to `apt/9.2.1/`. A script that only reads the
exit code believes the agent is up to date. Only the installed version tells
the truth: `apt policy rudder-agent` still answers
`Installed: 9.2.1-debian13`.

Go back to the server with `exit`.

## 🧪 Exercise 4: simulate the upgrade without installing anything

Change the server source, as the upgrade will:

```bash
sudo sed -i 's#/apt/9.2.1/#/apt/9.2.2/#' /etc/apt/sources.list.d/rudder.list
sudo apt update
apt policy rudder-server
```

`Candidate` is now `9.2.2-debian13`. Simulate the installation with the `-s`
option: `apt` computes what it would do, without touching anything.

```bash
apt-get -s install rudder-server
```

**Your turn:** how many Rudder packages does the simulation upgrade, when you
asked for only one?

**Answer:** three. The output contains:

```text
3 upgraded, 0 newly installed, 0 to remove and 1 not upgraded.
Inst rudder-server [9.2.1-debian13] (9.2.2-debian13 Rudder:trixie [amd64]) []
Inst rudder-relay [9.2.1-debian13] (9.2.2-debian13 Rudder:trixie [amd64]) []
Inst rudder-agent [9.2.1-debian13] (9.2.2-debian13 Rudder:trixie [amd64])
```

`rudder-server` requires `rudder-relay` and `rudder-agent` of the same version.
The server upgrades its three packages together.

Put the source back on 9.2.1, and check that nothing would be upgraded anymore:

```bash
sudo sed -i 's#/apt/9.2.2/#/apt/9.2.1/#' /etc/apt/sources.list.d/rudder.list
sudo apt update
apt policy rudder-server
```

`Candidate` is back to `9.2.1-debian13`.

## 📜 Exercise 5: find what was installed

`dpkg` records every version change in `/var/log/dpkg.log`. Display the changes
of the Rudder packages:

```bash
grep ' upgrade rudder' /var/log/dpkg.log
```

The last lines look like:

```text
<date> <time> upgrade rudder-server:amd64 9.2.2-debian13 9.2.1-debian13
<date> <time> upgrade rudder-relay:amd64 9.2.2-debian13 9.2.1-debian13
<date> <time> upgrade rudder-agent:amd64 9.2.2-debian13 9.2.1-debian13
```

**Your turn:** these lines say `upgrade`. Did the server go up or down?

**Answer:** down. `dpkg` writes `upgrade` for any version change. The line
gives the old version, then the new one: here from `9.2.2` to `9.2.1`. The lab
setup put the fleet back on 9.2.1. After your upgrade, a new line will read
`9.2.1-debian13 9.2.2-debian13`.

## 🩺 Exercise 6: what the server health says

Check the server state:

```bash
sudo rudder server health
echo $?
```

The command prints `OK` and exits with 0.

**Your turn:** after an upgrade, does this `OK` prove that the agents send their
reports and that Rudder accepts them?

**Answer:** no. `health` checks the server services. Right after an upgrade, it
answers `OK` while reports may be refused. The proof is elsewhere: in the
interface, the page of each node gives the date of its last run, which must be
later than the upgrade.

## 🧹 Cleanup

Check that the server stayed on 9.2.1, with its original source:

```bash
dpkg-query -W rudder-server
grep -c 'apt/9.2.1/' /etc/apt/sources.list.d/rudder.list
```

The first command prints `9.2.1-debian13`, the second `1`. If not, put the
source back with the `sed` from exercise 4. From your workstation, check that
the challenge is not started:

```bash
dsoxlab check rudder-monter-de-version
```

The score is 0.

## 🎯 The challenge

The fleet must move to 9.2.2 today, without losing reports and with a backup
before and after the upgrade. The statement details what is expected:

```bash
dsoxlab challenge rudder-monter-de-version
```

## ↩️ After the challenge: going back to 9.2.1

An upgrade can go wrong. Once you have passed the challenge, practise bringing
the server back down. This part is not scored. It puts the server back on 9.2.1:
a `dsoxlab check` run afterwards will fail, which is expected.

On `rudder.lab`, put the source back on `apt/9.2.1/` with the `sed` from
exercise 4, then run `sudo apt update`.

**Prediction:** the source now only offers 9.2.1. What will
`sudo apt install rudder-server` do? Try it.

**Answer:** nothing. `apt` keeps the installed version when it is newer than the
one in the repository:

```text
rudder-server is already the newest version (9.2.2-debian13).
```

So you have to name the version you want. Simulate it first, on a single
package:

```bash
sudo apt-get -s install rudder-server=9.2.1-debian13
```

**Question:** why does `apt` refuse?

**Answer:** `rudder-server` 9.2.1 requires the two other packages in the same
version:

```text
 rudder-server : Depends: rudder-agent (= 9.2.1-debian13) but 9.2.2-debian13 is to be installed
                 Depends: rudder-relay (= 9.2.1-debian13) but 9.2.2-debian13 is to be installed
```

**Your turn:** write the `sudo apt install` command that brings the three
packages down together.

**Answer:**

```bash
sudo apt install rudder-server=9.2.1-debian13 rudder-agent=9.2.1-debian13 rudder-relay=9.2.1-debian13
```

Before confirming, read the summary: it must announce three packages going down,
and none removed.

```text
Summary:
  Upgrading: 0, Installing: 0, Downgrading: 3, Removing: 0, Not Upgrading: 0
```

Confirm. If a question is about `main.conf`, keep your file with `N`. Then run
`sudo rudder agent run` twice, and check the server:

```bash
dpkg-query -W rudder-server rudder-agent rudder-relay
sudo rudder server health
```

The three packages are in `9.2.1-debian13`, and the second command prints `OK`.
The agents stayed on 9.2.2.

To put the whole fleet back in the starting state of the lab, run from your
workstation:

```bash
dsoxlab reset rudder-monter-de-version
```
