# Challenge: Bring back a deleted rule, then back up the server

## The situation

This morning, the file `/etc/consignes-exploitation.txt` on `web-01.lab` no
longer gives the right on-call team. Someone edited it by hand, and Rudder did
not fix it: the rule `Consignes d'exploitation`, which kept it, disappeared
during the night.

Since then, the team kept working. It created the rule
`Bannière de connexion` and changed the description of the rule
`Message d'équipe`. These changes must stay.

The Rudder server has never been backed up. Once the rule is back, make a
first complete backup, and copy it to another machine.

The interface opens at `https://10.10.150.11/rudder`, with the account `admin`
and the password `Admin-Rudder-Lab`.

If you follow this lab in the training space (TUI), the session is already
open on `rudder.lab`. Otherwise, start the lab:
`dsoxlab run rudder-sauvegarder-restaurer`. From this session,
`ssh web-01.lab` connects you to the agent. Your account has `sudo` rights on
the three machines.

## What you must get

1. The rule `Consignes d'exploitation` is back with **the same id** it had
   before its deletion. It is enabled.
2. It keeps the directive and the group it had.
3. On `web-01.lab`, the file `/etc/consignes-exploitation.txt` is right again
   after a run.
4. The rule `Bannière de connexion` still exists, and the description of
   `Message d'équipe` is still `Texte validé par l'équipe d'exploitation`.
5. The file `/root/reponse-suppression.txt`, on `rudder.lab`, names who deleted
   the rule and at what time, on two lines:

   ```text
   auteur=<name shown in the change log>
   heure=<HH:MM, in UTC, as the change log shows it>
   ```

   Instead of `heure=`, you can give the Git commit of the deletion:
   `commit=<id>`.
6. The folder `/root/sauvegarde-rudder/` holds the six files of the lesson:
   `annuaire.ldif`, `base.dump`, `depot-et-cles.tar.gz`, `etc.tar.gz`,
   `apache-rudder.conf` and `VERSION`. The backup is made **after** the
   restoration.
7. Only `root` can read the backup: the folder, each of its files, and the
   archives `/root/sauvegarde-rudder.tar` and `/root/sauvegarde-rudder.tar.gpg`
   if you create them.
8. On `web-01.lab`, the file `/home/ansible/sauvegarde-rudder.tar.gpg` holds
   the archive of the folder `sauvegarde-rudder/`, encrypted with
   `gpg --symmetric` and the password `Sauvegarde-Rudder-Lab`.

## Landmarks

- Creating the rule again by hand gives it a new id: point 1 fails.
- A broad restore also puts what came after the deletion back in its former
  state: point 4 fails. If that happened, start again with
  `dsoxlab reset rudder-sauvegarder-restaurer`.
- During the backup, the server services are stopped. Start them again and wait
  for the interface to answer before running the check.
- In a real fleet, the encryption password is kept neither on the server nor
  with the copy. It is given here so that the check can open the copy.

## How you will know it works

Read the rule again in the interface and compare its id with the one in the
change log. On `web-01.lab`, start a run and read the file:

```bash
sudo rudder agent run
cat /etc/consignes-exploitation.txt
```

The tests read the rule, the change log, each file of the backup and their
rights, then decrypt the copy on `web-01.lab`:

```bash
dsoxlab check rudder-sauvegarder-restaurer
```
