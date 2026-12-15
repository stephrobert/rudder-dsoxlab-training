# Find out why a rule does not reach a machine

In the previous lab, you set a property by hand, in the interface. A machine
can also declare its own, and a group can give one to all its machines. This is
handy, but two groups can then contradict each other.

You will see both cases, and the failures that come with them:

- the **inventory**, the description that the agent sends to the server, can
  contain properties written by a small script;
- a property set on a **group** is passed on to each machine of the group. We
  say that the machine **inherits** it.

Related page: [Target the right machines: groups and properties](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/groupes-proprietes/).
Keep it open: if you cannot find a button, it shows the way.

## 🔧 Before you start

If you follow this course in the training workspace (TUI), the lab is already
started. Otherwise, start it:

```bash
dsoxlab run rudder-regler-un-conflit-de-proprietes
```

You are connected to `rudder.lab`. The whole course happens on `web-02.lab`:
move to that machine.

```bash
ssh web-02.lab
```

The web interface is at `https://10.10.150.11/rudder`, with the account
`admin` and the password `Admin-Rudder-Lab`.

The **Status** menu, at the top of the interface, already reports an error on
`web-01.lab`. That is the subject of the challenge: leave it for now. Leave the
existing groups and the existing rule as they are too.

## 🏷️ Exercise 1: let the machine declare a property

`web-02.lab` stands in the green room. Instead of writing it in the interface,
you will let the machine say so.

At each inventory, the agent runs the scripts of the `/var/rudder/hooks.d`
directory. Each script prints JSON, and each key of that JSON becomes a
property. Create the file `room` in this directory:

```bash
sudo nano /var/rudder/hooks.d/room
```

Here is its content. Replace the question marks: the property is called `room`,
and its value is `blue` (this is a deliberate mistake, you will fix it in
exercise 2).

```sh
#!/bin/sh
echo '{"???": "???"}'
```

The script must be executable. Give it that permission, then run it yourself
to read what it prints:

```bash
sudo chmod +x /var/rudder/hooks.d/room
/var/rudder/hooks.d/room
```

You must get:

```json
{"room": "blue"}
```

Now send an inventory to the server:

```bash
sudo rudder agent inventory
```

This is the line that matters:

```text
E| compliant     Inventory                 Inventory                                    The inventory has been successfully sent
```

**Question:** open the page of `web-02.lab` in the interface (**Node
management**, then **Nodes**), **Properties** tab. Compare the `room` line with
a property that you would have set by hand. What is different?

**Answer:** the line carries the **inventory** label, and it has no button to
change or delete it. The machine decides: to change the value, you have to
change the script.

## 🚨 Exercise 2: repair an inventory that no longer leaves

Make two changes on `web-02.lab`.

1. In the `room` script, replace `blue` with `green`.
2. Create a second script, `/var/rudder/hooks.d/floor`, with this content:

```sh
#!/bin/sh
echo '{"floor": "2"}'
```

Run the inventory again, with the same command as in exercise 1:

```text
E| error         Inventory                 Inventory                                    Could not execute the inventory
```

**Prediction:** the `room` script is correct. Which value does the server show
for `room` now? Reload the page of the machine.

**Answer:** still `blue`. A single faulty script blocks the whole inventory,
and the server keeps the old values.

The message of the agent does not say why. This command prepares the inventory
in a test directory, without sending it, and says a little more:

```bash
sudo /opt/rudder/bin/run-inventory --local=/tmp/essai
```

```text
[error] Hook scripts failed, aborting inventory
```

So the problem comes from the scripts. **Which one, and why?** Compare the two
files with `ls -l`:

```bash
ls -l /var/rudder/hooks.d/
```

**Answer:** `floor` is not executable, it lacks the `x` that `room` has. Fix it
as you did in exercise 1, then run the inventory again. A few seconds later,
the page of the machine shows `floor` at `2` and `room` at `green`.

**Question:** what if the script were executable, but its JSON badly written?

**Answer:** the inventory would fail in the same way. In that case,
`run-inventory` names the faulty script and mentions `invalid JSON`.

## ⚔️ Exercise 3: cause a conflict between two groups

`web-02.lab` goes through a proxy, a server that relays its network access. Two
colleagues, each on their own side, will give the address of this proxy to a
group.

Create two **dynamic** groups. Their criterion is of the same kind as in the
previous lab: object **Properties**, attribute **Name=Value**, comparator
**=**.

| Group | Value of the criterion |
|---|---|
| `Green room` | `room=green` |
| `Floor 2` | `floor=2` |

Each one must contain `web-02.lab`. Save them.

On the `Green room` group, open the **Properties** tab. In the **Add a new
property** line, type the name `proxy` and the value `proxy-room.lab`, then
click the green **+** button. The property is saved at once: the **Save**
button of the group is not needed here.

Then look at the **Properties** tab of the machine `web-02.lab`: `proxy` is
there, with the **inherited** label. The machine inherits it.

**Prediction:** you will also give `proxy` to the `Floor 2` group, with the
value `proxy-floor.lab`. Which of the two values will the machine keep? Add the
property, then look for the answer in three places:

1. the run of the agent, on `web-02.lab`, with `sudo rudder agent run`;
2. the **Status** menu, at the top of the interface;
3. the **Properties** tab of `web-02.lab`.

**Answer:**

1. the run shows no error. The agent knows nothing about it;
2. **Status** is red, and **Node configuration errors** goes from 1 to 2:
   `web-02.lab` has joined `web-01.lab`;
3. the `proxy` line carries a red triangle. Hover over it to read the cause:

```text
Inherited property error
ERROR: When trying to find overrides for group property 'proxy'
CAUSE: Several faulty groups are not in a proper inheritance relation, faulty groups are : … (Green room), … (Floor 2)
FIX: Define a new parent group for all these faulty groups and then manually define the order in which the overrides should be applied
```

So Rudder refuses to choose. The table still shows one of the two values, but
do not trust it: as long as the red triangle is there, Rudder does not use it.

**Question:** as long as this conflict lasts, what happens to a new rule that
targets `web-02.lab`?

**Answer:** it does not arrive. The server can no longer prepare the
configuration of this machine, and the agent keeps applying the old one. That
is why its run looks normal.

## 🪜 Exercise 4: put the two groups in order

The message from Rudder suggests the repair: one more group, which refers to
the two others in an order you choose. It is called a **sub-group**.

Create a **dynamic** group named `Proxy order`, with two criteria, in this
order. Keep **AND** between them:

| Object | Attribute | Comparator | Value |
|---|---|---|---|
| Groups | Group ID | = | `Green room` |
| Groups | Group ID | = | `Floor 2` |

There is no property to set on this group. Click **Search**, check that
`web-02.lab` is found, then save. Wait a few seconds and open the
**Properties** tab of the machine again.

**Question:** which value won?

**Answer:** `proxy-floor.lab`, the one from the group on the **last** line. The
red triangle is gone, and **Node configuration errors** is back to 1.

**Prediction:** go back to the criteria of `Proxy order` and swap the two
groups: `Floor 2` on the first line, `Green room` on the second. Which value do
you expect? Click **Search** again, save, and check on the machine.

**Answer:** `proxy-room.lab`. The last line always wins. So write the most
general group first, and the most specific one last.

## 🧹 Clean up

Delete the three groups of the course, with **Actions** then **Delete**:
`Proxy order` first, then `Green room` and `Floor 2`.

**Question:** why start with `Proxy order`?

**Answer:** it refers to the two others. If you delete `Floor 2` first, Rudder
warns you that another group uses it. `Proxy order` then ends up empty, and
**Status** reports an error on it.

Then remove the two scripts from `web-02.lab`:

```bash
sudo rm /var/rudder/hooks.d/room /var/rudder/hooks.d/floor
```

**Question:** the properties `room` and `floor` still appear in the interface,
with no button to delete them. How do you make them go away?

**Answer:** by sending a new inventory. The machine no longer declares them, so
the server forgets them:

```bash
sudo rudder agent inventory
```

Leave `web-02.lab` with `exit`. Two groups of your own must remain,
`Datacenter Nord` and `Equipe paiement`: they belong to the challenge.

## 🎯 The challenge

A rule does not reach `web-01.lab`, and the agent reports nothing. Find out
why:

```bash
dsoxlab challenge rudder-regler-un-conflit-de-proprietes
```
