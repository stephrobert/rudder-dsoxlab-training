# Install the Rudder server from the official repository

This course installs the Rudder server on `rudder.lab`, step by step. You
check the repository key before trusting it, you read which ports the server
opens, you create an account, you declare an allowed network and you
troubleshoot an interface that stopped answering.

The course uses its own values: the `formation` account and the
`192.168.50.0/24` network. The challenge asks for other values, which you set
on your own.

Related page: [Install Rudder](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/installation/) (in French).

## 🔧 Before you start

If you follow this course in the training workspace (TUI), the lab is already
started. Otherwise, start it:

```bash
dsoxlab run rudder-installer-le-serveur
```

You are logged in to `rudder.lab`, a Debian 13 machine without Rudder. Your
account has `sudo` rights. In the examples, this account is called
`ansible`: you will see that name in some paths, such as `/home/ansible`.

The web interface opens from your browser, at `https://10.10.150.11/rudder`.
The certificate is self-signed: the browser asks you once to accept the risk.

## 🔑 Exercise 1: check the repository key

Every Rudder package is signed. `apt` only trusts a repository if you give it
the key that signs it. That key still has to be the right one: you download
it, then compare its fingerprint with the one the project publishes.

Download the key into APT's keyring folder:

```bash
sudo wget -O /etc/apt/keyrings/rudder_apt_key.gpg https://repository.rudder.io/apt/rudder_apt_key.gpg
```

`-O` sets the destination file. The output ends with `saved [2303/2303]`.

Reading this key takes the `gpg` command. A minimal Debian does not have
it:

```text
bash: gpg: command not found
```

Install with `apt` the `gnupg` package, which provides it. Then display the
key without importing it anywhere:

```bash
gpg --show-keys /etc/apt/keyrings/rudder_apt_key.gpg
```

```text
gpg: directory '/home/ansible/.gnupg' created
gpg: keybox '/home/ansible/.gnupg/pubring.kbx' created
pub   rsa4096 2011-12-15 [SC]
      7C1698177904212DD58CB4D19322C330474A19E8
uid                      Rudder Project (release key) <security@rudder-project.org>
sub   rsa4096 2011-12-15 [E]

gpg: /home/ansible/.gnupg/trustdb.gpg: trustdb created
```

The `created` lines only show the first time you run `gpg`: it creates its
home folder.

The [Rudder installation documentation](https://docs.rudder.io/reference/9.2/installation/server/debian.html)
publishes the expected fingerprint, in groups of four characters:
`7C16 9817 7904 212D D58C B4D1 9322 C330 474A 19E8`.

**Question:** fill in. The last four characters of the fingerprint you read
are `____`. Those of the published fingerprint are `____`. Is it the right
key?

**Answer:** `19E8` on both sides, and the other groups match too. The key is
the project's key. If a single character differed, you would delete the file
and stop there.

## 📦 Exercise 2: declare the repository

Before declaring the repository, ask `apt` what it knows about the
`rudder-server` package:

```bash
apt policy rudder-server
```

**Prediction:** what does this command show on a Debian machine that does
not have the Rudder repository yet?

**Answer:** nothing but a warning. Debian does not ship this package.

```text
WARNING: apt does not have a stable CLI interface. Use with caution in scripts.
```

Declare the repository of the 9.2 branch. The line says three things: which
key signs the repository (`signed-by=`), its address, and the Debian release
(`trixie` for Debian 13). `tee` writes into a file owned by root:

```bash
echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/rudder_apt_key.gpg] http://repository.rudder.io/apt/9.2/ trixie main" | sudo tee /etc/apt/sources.list.d/rudder.list
```

Read the indexes again, then ask `apt` the same question:

```bash
sudo apt update
```

In the output, two lines come from the new repository:

```text
Get:7 http://repository.rudder.io/apt/9.2 trixie InRelease [10.7 kB]
Get:8 http://repository.rudder.io/apt/9.2 trixie/main amd64 Packages [2081 B]
```

Run `apt policy rudder-server` again.

**Question:** which version is offered (`Candidate`), and from which address?

**Answer:**

```text
rudder-server:
  Installed: (none)
  Candidate: 9.2.2-debian13
  Version table:
     9.2.2-debian13 500
        500 http://repository.rudder.io/apt/9.2 trixie/main amd64 Packages
```

Version `9.2.2-debian13`, from `repository.rudder.io`. `Installed: (none)`:
nothing is installed yet.

### What if the key is missing?

Move the key out of its folder, for a test:

```bash
sudo mv /etc/apt/keyrings/rudder_apt_key.gpg /tmp/
```

**Prediction:** will `sudo apt update` stop with an error?

Run it, then display its return code with `echo $?`.

**Answer:** no. The command runs to the end and returns `0`. But the output
holds an error and a warning:

```text
Err:7 http://repository.rudder.io/apt/9.2 trixie InRelease
  Sub-process /usr/bin/sqv returned an error code (1), error message is: Error: Failed to parse keyring "/etc/apt/keyrings/rudder_apt_key.gpg" (...)
Warning: An error occurred during the signature verification. The repository is not updated and the previous index files will be used. (...)
```

`apt` could not check the signature: it keeps the old indexes of the
repository instead of updating them. A script that only looks at the return
code sees nothing. You have to read the output.

Put the key back. You know the command: the same `mv`, the other way round.
Then run `sudo apt update` again: the `Err:7` line is gone.

## ⬇️ Exercise 3: install a precise version

`apt install rudder-server` would install the latest version of the
repository. The day a 9.2.3 comes out, two servers installed a week apart
would no longer be identical. So you write the wanted version after the
package name, with an `=`.

**Fill in:** the command that installs exactly the candidate version read in
exercise 2.

```bash
sudo apt install rudder-server=______________
```

**Answer:** `sudo apt install rudder-server=9.2.2-debian13`. `apt` says what
it is going to do before asking for confirmation:

```text
0 upgraded, 78 newly installed, 0 to remove and 0 not upgraded.
After this operation, 936 MB of additional disk space will be used.
```

78 packages: Java for the interface, PostgreSQL for the reports, OpenLDAP for
the inventory, Apache in front. The installation takes one or two minutes.
It ends with:

```text
 INFO All postinstall scripts ran successfully
```

Run `apt policy rudder-server` again.

**Question:** what changed?

**Answer:** `Installed: 9.2.2-debian13`, and a `***` line marks the installed
version. Under it, `100 /var/lib/dpkg/status` says that the package is
present on the machine.

```text
 *** 9.2.2-debian13 500
        500 http://repository.rudder.io/apt/9.2 trixie/main amd64 Packages
        100 /var/lib/dpkg/status
```

## 🔌 Exercise 4: what the server opens

The server is made of several services. List the Rudder ones:

```bash
systemctl list-units --type=service "rudder*"
```

```text
  UNIT                      LOAD   ACTIVE SUB     DESCRIPTION
  rudder-agent.service      loaded active exited  Rudder agent umbrella service
  rudder-cf-execd.service   loaded active running CFEngine Execution Scheduler
  rudder-cf-serverd.service loaded active running CFEngine file server
  rudder-jetty.service      loaded active running Jetty Web Application Server
  rudder-relayd.service     loaded active running Rudder Relay Daemon
  rudder-server.service     loaded active exited  Rudder server umbrella service
  rudder-slapd.service      loaded active running Rudder OpenLDAP Server Daemon
```

`rudder-server` and `rudder-agent` are `exited`: they only group the others.
The server also has its own agent, which maintains it like any machine of the
fleet.

**Prediction:** before listing the ports, write down the ones you expect from
a Rudder server, and say which ones must be reachable from the network.

Check with `ss`. `-t` keeps TCP, `-l` the listening ports, `-n` shows the
numbers, `-p` the program. `sudo` is needed to see the program:

```bash
sudo ss -tlnp
```

```text
State  Recv-Q Send-Q      Local Address:Port Peer Address:PortProcess
LISTEN 0      200             127.0.0.1:5432      0.0.0.0:*    users:(("postgres",pid=61340,fd=7))
LISTEN 0      20              127.0.0.1:25        0.0.0.0:*    users:(("exim4",pid=9194,fd=5))
LISTEN 0      2048            127.0.0.1:389       0.0.0.0:*    users:(("slapd",pid=67958,fd=7))
LISTEN 0      128               0.0.0.0:22        0.0.0.0:*    users:(("sshd",pid=829,fd=6))
LISTEN 0      128             127.0.0.1:3030      0.0.0.0:*    users:(("rudder-relayd",pid=63936,fd=9))
LISTEN 0      128                     *:5309            *:*    users:(("cf-serverd",pid=68272,fd=5))
LISTEN 0      50     [::ffff:127.0.0.1]:8080            *:*    users:(("java",pid=68153,fd=18))
LISTEN 0      511                     *:80              *:*    users:(("apache2",pid=68515,fd=4),(...))
LISTEN 0      511                     *:443             *:*    users:(("apache2",pid=68515,fd=6),(...))
```

The `systemd-resolve` lines (ports 53 and 5355) and the IPv6 duplicates are
left out here.

**Question:** which ports only listen on `127.0.0.1`? What do you conclude?

**Answer:** 5432 (PostgreSQL), 389 (OpenLDAP), 3030 (rudder-relayd), 8080
(Java, the Rudder application) and 25 (exim4). These are internal services:
nobody reaches them from the network. Apache, on 443, receives the requests
and hands them to the application on 8080.

The Rudder documentation gives the flows to open in a firewall:

| From | To | Port | For |
| --- | --- | --- | --- |
| Browser, API client | server | 443/tcp | web interface and API |
| Agent | server | 443/tcp | send inventories and reports, fetch files |
| Agent | server | 5309/tcp | fetch its policies (Linux agents) |
| Server | agent | 5309/tcp | optional: trigger a remote run |

**Question:** Rudder also has an "HTTPS-only" mode, where agents no longer
use 5309. Through which port does the agent fetch its policies then?

**Answer:** through 443, like the rest. This mode is not on by default, and
this lab does not turn it on: here, Linux agents fetch their policies on 5309,
which must therefore stay open to them. Apache's port 80 appears in no flow
of the table.

Last check, does the interface answer? `curl` queries the home page. `-k`
accepts the self-signed certificate, `-s` hides the progress bar,
`-o /dev/null` discards the page, and `-w` only prints the HTTP code:

```bash
curl -k -s -o /dev/null -w "%{http_code}\n" https://localhost/rudder/
```

```text
200
```

A `503` means that the interface is still starting, or that it failed to
start. `apt` does not report that failure. If the `503` lasts more than a
minute, run `sudo systemctl restart rudder-jetty`, then test again.

## 👤 Exercise 5: create an account

The interface accounts are described in `/opt/rudder/etc/rudder-users.xml`.

**Prediction:** how many accounts did the installation create?

Read its last five lines with `sudo tail -n 5` (only root can read the
file).

**Answer:** none. The only `<user>` line is an example, between `<!--` and
`-->`, so in a comment:

```text
--><authentication hash="argon2id" case-sensitivity="true">
  <!--
    <user name="NAME" password="REPLACE_BY_HASH" permissions="ROLE" tenants="*" />
  -->
</authentication>
```

**Question:** why does the installation create no account?

**Answer:** an account created by the package would have a password known to
everyone, or shown in an installation log. Nobody can log in until the
administrator has chosen a password.

The `rudder server` command groups the server operations. Run it without an
argument to see its subcommands, then read the help of the one that creates
an account:

```bash
sudo rudder server create-user --help
```

```text
    -u: specify the user name ("admin" by default)

    -p: specify the user password (use with care as it is stored in history). Set the value to "" to use $ADMIN_PASSWORD from the environment instead
```

Create the `formation` account. Write the command yourself, with the name
option. Do not use `-p`: the password would stay in the shell history. Pick a
password you will remember.

**Prediction:** the Rudder documentation says that the command asks for the
password twice. How many times does it ask?

**Answer:** `sudo rudder server create-user -u formation`. It asks only
**once**, without confirmation. So check what you type:

```text
Password: User 'formation' added, restarting the Rudder server
```

Take `restarting` literally: the command restarts `rudder-jetty` so that it
reads the account file again. During that restart, the interface does not
answer. Allow up to about thirty seconds.

If the command prints `Job for rudder-jetty.service failed`, your account does
exist: only the restart failed, which sometimes happens with this version. Do
not run `create-user` again, restart the service:

```bash
sudo systemctl restart rudder-jetty
```

Open `https://10.10.150.11/rudder` and log in with `formation`. On the first
login, Rudder shows a license wizard: choose **I will configure my license
later**. You land on the dashboard.

## 🌐 Exercise 6: allow a network

An agent can only talk to the server if it is in an **allowed network**.
Outside those networks, the server refuses its inventory and its reports: the
agent does not even show up among the machines to accept.

In the interface, open **Settings** (the gear), **General settings** tab,
**Allowed networks** section. The section text gives the expected format:
`NetworkIP/mask`, for example `42.42.0.0/16`.

Type `192.168.50` in the **Add a network** field.

**Question:** what does the **+** button next to the field do?

**Answer:** nothing. It stays greyed out: `192.168.50` is not a complete
network address with its mask. No message says so.

Complete the entry to allow the network `192.168.50.0` with mask
`255.255.255.0`, click **+**, then **Save changes**. A `Success` message
confirms the change.

**Prediction:** Apache applies the allowed networks through the file
`/opt/rudder/etc/rudder-networks-24.conf`. Is the new network already in it?

Read the file with `sudo cat`.

**Answer:** no. It holds other `Require ip` lines, but not
`192.168.50.0/24` yet. The interface recorded the setting. The server's agent
applies it at its next run, within five minutes at most.

Do not wait, start that run yourself:

```bash
sudo rudder agent run
```

The output lists everything the server's agent checks. Look for the line
about that file:

```text
E| repaired      rudder-service-apache     Apache configuration      Allowed networks | Insert content into /opt/rudder/etc/rudder-networks-24.conf  was repaired
```

`repaired`: the agent found the file different from what it should be, and
fixed it. Read the file again: the last line is now
`Require ip 192.168.50.0/24`.

If the `Insert content` line says `was correct` and the network is still
missing, the server had not finished preparing its new policies when the run
started. Wait a few seconds and run it again.

## 🩺 Exercise 7: the interface no longer answers

The web interface and the API run inside `rudder-jetty`. Stop it to see what
an outage looks like from outside:

```bash
sudo systemctl stop rudder-jetty
```

**Prediction:** does port 443 still answer? If so, with which code?

Run the `curl` command of exercise 4 again.

**Answer:** `503`, "service unavailable". Apache still runs and holds port
443. It is Apache that answers: it no longer finds the application behind it.

**Question:** which command confirms that `rudder-jetty` is stopped? Run it.

**Answer:** `systemctl status rudder-jetty`. The `Active` line says
`inactive (dead)`:

```text
○ rudder-jetty.service - Jetty Web Application Server
     Loaded: loaded (/usr/lib/systemd/system/rudder-jetty.service; enabled; preset: enabled)
     Active: inactive (dead) since (...)
```

Restart the service, then check that `curl` returns `200`. Startup takes
up to about thirty seconds: a `503` right after is not an error.

Without you, the outage would not have lasted: at every run, the server's
agent checks that `rudder-jetty` is running, and restarts it if it is
stopped.

## 🧹 Clean up

Remove what the course added. The server itself stays installed: the
challenge starts from there.

1. The network: in **Settings**, **Allowed networks**, click **−** next to
   `192.168.50.0/24`, then **Save changes**. Run `sudo rudder agent run` to
   apply it.
2. The account: Rudder has no command to delete an account. Open the file
   with `sudo nano /opt/rudder/etc/rudder-users.xml`, delete the
   `<user name="formation" ... />` line, save. The comment at the top of the
   file says it: after a change, `rudder-jetty` must be restarted to read
   the list again. Do it.

Check: `formation` can no longer log in.

## 🎯 The challenge

The instructions are in `challenge/README.md`. You create the server's
administration account and allow the agents' network, with the values it
gives.

```bash
dsoxlab check rudder-installer-le-serveur
```
