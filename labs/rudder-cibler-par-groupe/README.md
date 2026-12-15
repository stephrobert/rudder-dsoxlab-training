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

## 🔎 Exercise 1: create a dynamic group

Open **Node management**, then **Groups**, and click **Create**. In the
window, fill in:

| Field | Value |
|---|---|
| Item to create | Group |
| Group type | Dynamic |
| Name | `Debian test` |

Confirm with **Create**. The group opens, empty. Now tell it which machines to
take, here those that run Debian:

1. open the **Criteria** tab;
2. click the **+** button: a line appears;
3. choose **Node summary**, then find the attribute that holds the name of the
   system, and keep **=**;
4. choose Debian in the last field.

**Prediction:** the three machines of the fleet run Debian. How many machines
will the group contain? Click **Search**.

**Answer:** two, `web-01.lab` and `web-02.lab`. The attribute is
**Operating System Name**, and the value **Linux - Debian**. The server
`rudder.lab` meets the criterion, but a new group leaves it out.

Click **Save**, then confirm. This button stays grey until you click
**Search**: read the list of machines every time.

**Question:** can this criterion be used to aim at `web-01.lab` alone?

**Answer:** no. Both agents run the same system: any criterion on Debian
takes both.

## 🖥️ Exercise 2: bring the server in, then take it out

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

**Question:** what does this setting protect you from?

**Answer:** an SSH or firewall rule meant for the agents does not touch the
server. To apply it there too, you have to tick the box yourself.

## 🏷️ Exercise 3: set a property on a machine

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

## 🎯 Exercise 4: create a group from the property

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

Not every mistake is reported like this, as exercise 6 shows.

## 📌 Exercise 5: compare a static group and a dynamic group

Create a group named `DMZ list`, of type **Static** this time. Give it the
same criterion as `DMZ zone`, click **Search**, then save.

You now have two groups that contain the same machine, `web-01.lab`:

| Group | Type | Criterion |
|---|---|---|
| `DMZ zone` | Dynamic | `zone=dmz` |
| `DMZ list` | Static | `zone=dmz` |

`web-02.lab` joins the DMZ in turn. Set the `zone` property, with the value
`dmz`, on this machine. Do not touch the groups.

**Prediction:** how many machines does each group contain now? Write down your
two answers, then open the groups again, **Criteria** tab.

**Answer:** `DMZ zone` contains two, `DMZ list` only one. The static group
keeps the list it saved, even if its criterion would give another answer
today.

**Question:** what must you do to bring `web-02.lab` into `DMZ list` as well?
Try it.

**Answer:** click **Search** again, then save. You will have to do it again
each time the fleet changes.

## 🚨 Exercise 6: find out why a group targets the wrong machine

Here is the request: "`web-02.lab` keeps the backups. It alone must be in the
`Backups` group." A colleague took care of it. Repeat exactly what they did:

1. they set the property `backup`, with the value `yes`, on `web-01.lab`;
2. they created the **dynamic** group `Backups`, with the criterion
   **Properties**, **Name=Value**, **=**, `backup=yes`, and saved it.

When they clicked **Search**, they saw this:

```text
Showing 1 to 1 of 1 entry
```

One machine expected, one machine found, no error message: they closed the
page.

**What is wrong?** Find the mistake, then say what needs fixing: the
criterion, or something else?

**Answer:** the number is right, but not the machine: the table shows
`web-01.lab`. The criterion is correct. The property is set on the wrong
machine.

Repair it without opening the group: on the page of `web-01.lab`,
**Properties** tab, move the mouse over the `backup` line, click the red
cross, then confirm. Then set the property on `web-02.lab`.

**Prediction:** do you have to save the `Backups` group again? Open it to
check.

**Answer:** no. It is dynamic: it already contains `web-02.lab`, and nothing
else.

**Question:** suppose a rule targeted this group before the repair. Would
Rudder have warned you?

**Answer:** no. The rule would have applied to `web-01.lab`, with no error.
Rudder does not know which machine you wanted: always read the names in the
table, not only how many there are.

## 🧹 Clean-up

First remove the properties you set: `zone` on `web-01.lab` and on
`web-02.lab`, and `backup` on `web-02.lab`.

**Prediction:** you have not touched the groups. What do `DMZ zone` and
`DMZ list` contain now? Open them again.

**Answer:** `DMZ zone` is empty. Rudder itself knows the properties set in the
interface: it updates the group at once, without waiting for the agent.
`DMZ list` still contains the machines from the last time you saved it, even
though none of them carries the property any more.

Then delete the groups you created: `Debian test`, `DMZ zone`, `DMZ list` and
`Backups`.
For each one, open the **Actions** menu, then **Delete**, and confirm.
In the list, only the groups of the **System groups** folder must remain.

## 🎯 The challenge

One machine of the fleet is going to be a cache, and it alone must receive the
package. The statement details what is expected:

```bash
dsoxlab challenge rudder-cibler-par-groupe
```
