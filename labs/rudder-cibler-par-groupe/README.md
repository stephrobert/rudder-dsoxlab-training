# Target the right machines with Rudder groups

A rule applies to groups of machines. In the previous lab, you used a group
provided by Rudder, which held the whole fleet. Here you create your own:

- a **static** group keeps the list of machines found when you save it;
- a **dynamic** group keeps a question, for example "which machines run
  Debian?". Rudder updates the list when the answer changes.

`web-01.lab` and `web-02.lab` run the same system. To aim at only one of them,
you will need a third tool: the **property**, a label with a name and a value
that you set on a machine yourself.

Related page: [Target the right machines: groups and properties](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/groupes-proprietes/).
Keep it open: if you cannot find a button, it shows the way.

## 🔧 Before you start

If you follow this course in the training workspace (TUI), the lab is already
started. Otherwise, start it:

```bash
dsoxlab run rudder-cibler-par-groupe
```

The whole course happens in the web interface, at
`https://10.10.150.11/rudder`, with the account `admin` and the password
`Admin-Rudder-Lab`. The fleet has three machines: the server `rudder.lab`, and
the agents `web-01.lab` and `web-02.lab`.

The list of directives already contains `memcached`. It is there for the
challenge: leave it as it is.

## 📌 Exercise 1: create a static group

Open **Node management**, then **Groups**, and click **Create**. In the
window, fill in:

| Field | Value |
|---|---|
| Item to create | Group |
| Group type | Static |
| Name | `Static test` |

Confirm with **Create**. The group opens, empty. Now tell it which machines to
take:

1. open the **Criteria** tab;
2. click the **+** button: a line appears;
3. choose **Node summary**, then **Hostname**, then **=**;
4. type `web-01.lab` in the last field;
5. click **Search**.

The table at the bottom shows the machine it found:

```text
Showing 1 to 1 of 1 entry
```

Click **Save**, then confirm.

**Question:** the **Save** button stayed grey until a certain moment. Which
one?

**Answer:** until **Search**. Rudder makes you run the search before you can
save. Take the opportunity to read the list of machines every time.

## 🔎 Exercise 2: create a dynamic group

Create a second group, named `Debian test`, of type **Dynamic**. Its criterion
must keep the machines that run Debian: in **Node summary**, find the
attribute that holds the name of the system.

**Prediction:** the three machines of the fleet run Debian. How many machines
will the group contain? Click **Search**.

**Answer:** two, `web-01.lab` and `web-02.lab`. The attribute is
**Operating System Name**, and the value **Linux - Debian**. The server
`rudder.lab` meets the criterion, but a new group leaves it out.

Save the group.

**Question:** can this criterion be used to aim at `web-01.lab` alone?

**Answer:** no. Both agents run the same system: any criterion on Debian
takes both.

## 🖥️ Exercise 3: bring the server in, then take it out

The group `Debian test` must now contain `rudder.lab` as well. Do not change
the criterion: it is correct. In the **Criteria** tab, find the setting that
keeps the server out. Click **Search** again after changing it.

**Answer:** the **Include Rudder root** box, above the criteria. Once it is
ticked, the search returns three machines:

```text
Showing 1 to 3 of 3 entries
```

Untick it, click **Search** again, and check that you are back to two machines
before saving.

**Question:** why does Rudder leave the server out by default?

**Answer:** a rule meant for the agents can disturb the server, for example by
installing a service that takes a port already in use. So it is up to you to
put it in.

## 🏷️ Exercise 4: set a property on a machine

`web-01.lab` sits in a network zone open to the Internet, a DMZ. Nothing in
the description of the machine tells Rudder so. You will write it down with a
property:

| Name | Value | Format |
|---|---|---|
| `zone` | `dmz` | String |

A property is set on the machine, not on the group. Find the page of
`web-01.lab` and the place where you add the property.

**Answer:** **Node management**, then **Nodes**, then `web-01.lab`,
**Properties** tab. Fill in the **Add a new property** line, then click the
green **+** button. The property appears in the table: it is already saved,
there is no **Save** button.

## 🎯 Exercise 5: create a group from the property

Create a **dynamic** group named `DMZ zone`. Its criterion starts like this,
complete the last field yourself:

| Object | Attribute | Comparator | Value |
|---|---|---|---|
| Properties | Name=Value | = | ? |

The name of the attribute gives you the expected form.

**Answer:** `zone=dmz`. The search returns a single machine, `web-01.lab`.
Save the group.

**Question:** if you only type `dmz`, what happens when you click **Search**?

**Answer:** Rudder refuses, and the **Save** button stays grey:

```text
Inconsistency: When looking for 'key=value', the '=' is mandatory. The left part is a key name, and the right part is the string to look for.
```

Not every mistake is reported like this, as the next exercise shows.

## 🚨 Exercise 6: find out why a group stays empty

Create a **dynamic** group named `Zone test`. Copy this criterion exactly:

| Object | Attribute | Comparator | Value |
|---|---|---|---|
| Properties | Name=Value | = | `zone = DMZ` |

Click **Search**:

```text
Showing 0 to 0 of 0 entries
```

No error message, and **Save** is active: you could save this empty group and
use it in a rule. Yet `web-01.lab` does have its `zone` property.

**What is wrong?** Compare the criterion with the property, character by
character. Fix one thing at a time, and click **Search** again after each try.

**Answer:** there are two mistakes. Rudder looks for exactly what you type:

- the spaces around the `=` count. With `zone=DMZ`, the group is still empty;
- capital letters count too. With `zone=dmz`, it contains `web-01.lab`.

**Question:** suppose a rule targeted this empty group. What would you have
seen on the agents?

**Answer:** nothing at all, neither an effect nor an error. When a rule does
nothing, look at the members of its group first.

## 🧹 Clean-up

Start with the property. On the page of `web-01.lab`, **Properties** tab, move
the mouse over the `zone` line, click the red cross, then confirm.

**Prediction:** you have not touched the group `DMZ zone`. What does it
contain now? Open it again.

**Answer:** no machine any more. Rudder itself knows the properties set in the
interface: it updates the group at once, without waiting for the agent.

Then delete the groups you created: `Static test`, `Debian test`, `DMZ zone`,
and `Zone test` if you saved it.
For each one, open the **Actions** menu, then **Delete**, and confirm.
In the list, only the groups of the **System groups** folder must remain.

## 🎯 The challenge

One machine of the fleet is going to be a cache, and it alone must receive the
package. The statement details what is expected:

```bash
dsoxlab challenge rudder-cibler-par-groupe
```
