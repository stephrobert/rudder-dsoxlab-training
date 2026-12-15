# Dépanner un agent Rudder qui ne rend plus compte

Un agent qui se tait ne prévient personne : le serveur garde simplement la
date de son dernier rapport, qui ne bouge plus. Ce cours vous apprend à
remonter la chaîne qui relie un agent à son serveur, un maillon à la fois :

1. l'agent est-il activé ?
2. connaît-il son serveur ?
3. le joint-il sur le réseau ?
4. est-il dans un réseau autorisé ?
5. le serveur le reconnaît-il encore ?

Le cours provoque quatre pannes sur `web-02.lab`, puis les répare. Le
challenge vous demandera de dépanner `web-01.lab`, seul.

Page associée : [Les agents Rudder](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/rudder/agents/).

## 🔧 Avant de commencer

Si vous suivez ce cours dans l'espace de formation (TUI), le lab est déjà
lancé. Sinon, lancez-le :

```bash
dsoxlab run rudder-diagnostiquer-un-agent-muet
```

Vous êtes connecté à `rudder.lab`, le serveur Rudder. Les deux machines
`web-01.lab` et `web-02.lab` ont un agent, accepté par le serveur. Votre
compte a les droits `sudo` sur les trois machines. Dans les exemples, ce
compte s'appelle `ansible`.

Depuis `rudder.lab`, passez sur la machine du cours :

```bash
ssh web-02.lab
```

Pour revenir sur `rudder.lab`, tapez `exit` : vous quittez `web-02.lab`,
pas le lab.

L'interface web s'ouvre depuis votre navigateur, à l'adresse
`https://10.10.150.11/rudder`, avec le compte `admin` et le mot de passe
`Admin-Rudder-Lab`.

## 🩺 Exercice 1 : à quoi ressemble un agent en bonne santé

On ne reconnaît une panne qu'en connaissant l'état normal. Relevez-le sur
`web-02.lab` avant de rien casser.

```bash
sudo rudder agent info
```

Le début de la sortie :

```text
General
           Hostname: web-02.lab
               UUID: 5cb91102-eeea-472e-b130-ff139963a6c8
      Policy server: 10.10.150.11
               Role: node
            Version: 9.2.2

Policies
             Status: enabled
        Report mode: full-compliance
       Run interval: 5 min
```

Votre UUID sera différent. Notez la valeur de **Policy server** : vous en
aurez besoin à l'exercice 3.

Lancez maintenant un run. Quelles lignes regardez-vous en premier pour
juger qu'il s'est bien passé ?

```bash
sudo rudder agent run
```

**Réponse :** la ligne `Update`, le résumé et la dernière ligne :

```text
E| compliant     Common                    Update                                       Policy and configuration library are already up to date. No action required.
...
      -> 7 compliant
      -> 2 not-applicable
Reports sent.
```

`Update` dit que l'agent a pu demander ses politiques au serveur.
`Reports sent.` dit que son rapport est parti. Aucune ligne `error`.

Côté serveur, ouvrez **Node management**, **Nodes**, puis `web-02.lab`. La
ligne **Agent run log received** donne l'heure du rapport que vous venez
d'envoyer. C'est elle qui se fige quand un agent se tait.

## ⏸️ Exercice 2 : l'agent est désactivé

Premier maillon : l'agent tourne-t-il ? Rudder permet de suspendre un
agent, par exemple pendant une intervention sur la machine :

```bash
sudo rudder agent disable
```

```text
ok: Rudder agent is now disabled.
```

**Prédiction :** le service `rudder-cf-execd`, qui lance l'agent toutes
les 5 minutes, est-il arrêté ? Vérifiez avec la commande `systemctl` qui
répond par un seul mot.

**Réponse :** `systemctl is-active rudder-cf-execd` répond `active`. Le
service tourne toujours. C'est l'agent qui refuse de s'exécuter. Un
`systemctl` vert ne prouve donc pas que l'agent travaille.

Relancez `rudder agent info`. Quelle ligne a changé ?

**Réponse :** la ligne **Status** :

```text
             Status: disabled since (...)
```

Lancez un run. Que se passe-t-il ?

**Réponse :** il s'arrête tout de suite, avec un code de retour 1 :

```text
error: The Rudder agent is currently disabled. You can enable it with 'rudder agent enable'.
```

Le message donne la correction. Appliquez-la :

```bash
sudo rudder agent enable
```

```text
ok: Rudder agent has been enabled but not started, wait for next cron run.
```

L'agent reprendra seul au prochain passage de `rudder-cf-execd`.
N'attendez pas : lancez un run vous-même et vérifiez qu'il se termine par
`Reports sent.`, sans ligne `error`.

## 🧭 Exercice 3 : l'agent vise le mauvais serveur

Deuxième et troisième maillons : l'agent connaît-il son serveur, et le
joint-il ? Désignez-lui une adresse où aucun serveur ne répond :

```bash
sudo rudder agent policy-server 10.10.150.99
```

**Prédiction :** l'agent est activé, le serveur n'a pas bougé. Le run
va-t-il échouer, et sur quelle ligne ?

Lancez le run. Il prend plusieurs secondes de plus que d'habitude.

**Réponse :** la ligne `Update` passe en erreur, et la fin de la sortie
nomme le problème :

```text
* rudder-agent could not get an updated configuration from the policy server.   *
* This can be caused by:                                                        *
*   * an agent key that has been changed                                        *
*   * if this node is not accepted or deleted node on the Rudder root server    *
*   * if this node has changed policy server without sending a new inventory    *
* Any existing configuration policy will continue to be applied without change. *
*********************************************************************************
error: Rudder agent policies could not be updated.
...
E| error         Common                    Update                                       Cannot update configuration policy
...
curl: (7) Failed to connect to 10.10.150.99 port 443 after 3060 ms: Could not connect to server
warning: Could not send /var/rudder/reports/ready//2026-12-14T12:04:21+00:00@5cb91102-eeea-472e-b130-ff139963a6c8.log.gz (error 7), it will be retried later
```

L'encadré liste des causes possibles, sans trancher. Ici, c'est la ligne
`curl` qui donne la piste. L'agent n'a pas eu de politique à jour, et
son rapport n'est pas parti : pas de `Reports sent.`. Il le garde et
réessaiera.

Avant de conclure à une panne du serveur, vérifiez que le serveur répond.
Vous avez vu au premier lab une commande `curl` qui n'affiche que le code
HTTP. Complétez-la pour interroger, depuis `web-02.lab`, le serveur que
vous avez noté à l'exercice 1 :

```bash
curl -k -s -o /dev/null -w "%{http_code}\n" https://______________/rudder/
```

**Réponse :** avec `10.10.150.11`, le serveur répond `200`. Avec
`10.10.150.99`, `curl` affiche `000` et rend le code 7 : personne ne
répond à cette adresse. Le serveur va bien, c'est l'agent qui frappe à la
mauvaise porte.

Rendez à l'agent son serveur : reprenez la commande `policy-server` avec
la valeur notée à l'exercice 1. Puis lancez un run.

**Réponse :** `sudo rudder agent policy-server 10.10.150.11`. Le run envoie
de nouveau son rapport, mais la ligne `Update` reste en erreur :

```text
E| error         Common                    Update                                       Cannot update configuration policy
E| repaired      Common                    Log system for reports                       Reports forwarding to policy server was repaired
...
Reports sent.
```

Vous avez vu ce cas au lab précédent, juste après l'acceptation : l'agent
garde quelques minutes la trace de ses échecs récents. La cause est
corrigée, il suffit d'attendre. Après 5 minutes environ, un nouveau run
récupère les politiques :

```text
E| repaired      Common                    Update                                       Policy or configuration library were updated
```

`repaired` : l'agent a récupéré ses politiques. Au run suivant, la ligne
revient à `compliant`.

Si vous ne voulez pas attendre, une commande fait oublier ces échecs à
l'agent :

```bash
sudo rudder agent reset
```

```text
ok: Rudder agent policies were updated.
ok: Rudder agent state has been reset.
```

Un run lancé juste après affiche la même ligne `repaired`. `reset` ne
répare rien : il efface la trace des échecs et retélécharge les
politiques. Si la cause est toujours là, le run suivant échoue de la même
façon. Corrigez donc d'abord, puis attendez ou faites un `reset`.

## 🚧 Exercice 4 : la machine sort du réseau autorisé

Quatrième maillon : le serveur accepte-t-il de parler à cette machine ?
Il ne répond qu'aux réseaux autorisés, que vous avez réglés au premier
lab.

Dans l'interface, ouvrez **Settings**, onglet **General settings**,
section **Allowed networks**. Retirez `10.10.150.0/24` et ajoutez à la
place la seule adresse de `web-01.lab`, `10.10.150.12/32`. Enregistrez avec
**Save changes**.

Sur `rudder.lab`, appliquez le réglage, comme au premier lab : lancez
l'agent du serveur, puis vérifiez que `Require ip 10.10.150.12/32` est
bien dans `/opt/rudder/etc/rudder-networks-24.conf`. S'il n'y est pas
encore, attendez quelques secondes et relancez le run.

**Prédiction :** sur `web-02.lab`, un run va-t-il échouer ? Et `curl` vers
l'interface, que va-t-il rendre ?

Lancez le run sur `web-02.lab`.

**Réponse :** la ligne `Update` échoue, et le rapport est refusé :

```text
   error: No suitable server found for '/var/rudder/cfengine-community/inputs/rudder-promises-generated.tmp'
...
E| error         Common                    Update                                       Cannot update configuration policy
...
curl: (22) The requested URL returned error: 403
```

Relancez la commande `curl` de l'exercice 3 : elle rend toujours `200`.

`403` veut dire « interdit » : la machine joint le serveur, mais il refuse
de lui parler. L'interface reste ouverte à tous, seuls les échanges des
agents sont filtrés. `curl` ne suffit donc pas à écarter ce maillon : c'est
le code `403` du run qui le désigne.

`web-01.lab`, lui, est dans la liste. Un run sur cette machine se passe
sans erreur.

Remettez le réseau : dans **Allowed networks**, retirez `10.10.150.12/32`,
remettez `10.10.150.0/24`, enregistrez, puis appliquez sur `rudder.lab`
comme tout à l'heure. Sur `web-02.lab`, comment vérifier tout de suite que
la machine est de nouveau acceptée ?

**Réponse :** `sudo rudder agent reset`, puis un run, comme à l'exercice
3. La ligne `Update` passe à `repaired`, et le run se termine par
`Reports sent.`. Sans `reset`, la ligne `Update` reste en erreur environ 4
minutes, puis passe directement à `compliant`.

## 🔐 Exercice 5 : ce que le serveur sait de l'agent

Dernier maillon : le serveur reconnaît-il encore cet agent ? Le serveur ne
fait confiance qu'aux machines qu'il a acceptées, et il vérifie chaque
échange.

Dans l'interface, ouvrez la page de `web-02.lab` et descendez jusqu'au
bloc **Security information**. Quelles lignes y lisez-vous ?

**Réponse :**

```text
Security token status: Locked
Security token fingerprint (sha1): 38:9a:cd:6b:7c:7c:82:e5:fd:3e:f1:68:c1:19:0b:dc:e2:bf:eb:62
```

Le texte du bloc précise que les inventaires et les rapports doivent être
signés par cette clé. `Locked` veut dire que le serveur n'en accepte
aucune autre.

Cette empreinte est celle du certificat de l'agent. Sur `web-02.lab`,
quelle commande déjà vue l'affiche, et sur quelle ligne ?

**Réponse :** `sudo rudder agent info`, dans le bloc **Key/Certificate** :

```text
  Cert. fingerprint: 38:9A:CD:6B:7C:7C:82:E5:FD:3E:F1:68:C1:19:0B:DC:E2:BF:EB:62
        Key pinning: only CFEngine
```

Les deux empreintes sont identiques : seule la casse change. Votre
empreinte sera différente de celle de l'exemple, mais elle doit être la
même des deux côtés.

Dernière vérification, l'état du node. Dans **Node management**, **Nodes**,
`web-02.lab` est dans la liste : il est accepté. Une machine qui
n'apparaîtrait que dans **Pending nodes**, ou nulle part, n'aurait pas
droit à ses politiques, quel que soit l'état de son agent.

Vous avez maintenant les cinq maillons et l'endroit où lire chacun. Le
message d'erreur du run donne souvent la piste : relisez l'encadré qui
s'affiche quand la ligne `Update` échoue. Il liste les causes possibles.

## 🔑 Exercice 6 : l'agent change de clé

Une machine réinstallée, ou restaurée sans ses clés, garde son nom et son
UUID, mais son agent crée une nouvelle clé. Le serveur, lui, attend
toujours l'ancienne. Provoquez ce cas sur `web-02.lab`.

Supprimez la clé privée de l'agent, le fichier
`/var/rudder/cfengine-community/ppkeys/localhost.priv`, puis lancez :

```bash
sudo rudder agent check
```

La commande prend une à deux minutes : elle crée une nouvelle clé, puis un
certificat. Le début de sa sortie :

```text
INFO: Rudder key pair is missing, creating it... Done
INFO: Rudder certificate is missing or incorrect, creating one... Done
```

Si elle répond `rudder agent check is already running`, la tâche cron fait
la même vérification au même moment. Attendez une minute et relancez.

**Prédiction :** comparez la ligne `Cert. fingerprint` de
`sudo rudder agent info` à l'empreinte notée à l'exercice 5. Puis lancez un
run. La ligne `Update` va-t-elle échouer ? Et la sortie se termine-t-elle
par `Reports sent.` ?

**Réponse :** l'empreinte a changé. Le run échoue sur `Update`, et
l'encadré cite en premier la bonne cause (l'UUID de votre machine sera
différent) :

```text
   error: Can't stat file '/var/rudder/share/afe3fb9b-ad6d-496d-b1c0-f0c5b4c7b4ae/rules/cfengine-community/rudder-promises-generated' on '10.10.150.11' in files.copy_from promise, it may be missing or access may not be authorized
...
* rudder-agent could not get an updated configuration from the policy server.   *
* This can be caused by:                                                        *
*   * an agent key that has been changed                                        *
...
E| error         Common                    Update                                       Cannot update configuration policy
...
Reports sent.
```

`Reports sent.` est bien là. L'agent envoie son rapport, mais avec une clé
que le serveur ne reconnaît pas. Comme au lab précédent, cette ligne dit
que le rapport est parti, pas qu'il est accepté.

Dans l'interface, rouvrez la page de `web-02.lab`, bloc
**Security information**. L'empreinte affichée est toujours l'ancienne, et
le statut `Locked`. Cliquez sur **Reset security token**. La fenêtre
explique ce qui va se passer :

```text
The server will automatically trust the next incoming inventory. The token with which it is signed will become the new security token for this node, and subsequent inventories, reports and policies will need to be signed with the same token.
```

Confirmez avec **Reset security token**. Le statut passe à `Unlocked`, et le
bouton disparaît.

**Question :** d'après ce texte, que doit faire `web-02.lab` pour que le
serveur prenne sa nouvelle clé ?

**Réponse :** envoyer un inventaire. Sur `web-02.lab` :

```bash
sudo rudder agent inventory
```

```text
E| compliant     Inventory                 Inventory                                    The inventory has been successfully sent
```

Lancez un run tout de suite. La ligne `Update` est encore en erreur.
Relancez un run une minute plus tard. Il affiche, avant le tableau :

```text
ok: Rudder agent policies were updated.
```

Le serveur a donc pris la nouvelle clé. La ligne `Update` reste pourtant en
erreur quelques minutes de plus. Relancez un run toutes les minutes. Au bout
de 2 à 4 minutes, elle devient `compliant` ou `repaired` :

```text
E| compliant     Common                    Update                                       Policy and configuration library are already up to date. No action required.
```

```text
E| repaired      Common                    Update                                       Policy or configuration library were updated
```

Lancé juste après l'inventaire, `rudder agent reset` ne raccourcit pas
l'attente : le run qui suit reste en erreur, et n'envoie même pas son
rapport.

Rouvrez la page du node. Le statut est revenu à `Locked`, et l'empreinte
est maintenant celle de `sudo rudder agent info`.

## 🧹 Nettoyage

Le challenge vérifie que `web-02.lab` fonctionne toujours. Avant de le
commencer, assurez-vous que le cours n'y a rien laissé :

1. `sudo rudder agent info` sur `web-02.lab` affiche `Status: enabled` et
   le serveur noté à l'exercice 1.
2. **Allowed networks** contient `10.10.150.0/24`, et le réglage est
   appliqué sur `rudder.lab`.
3. Sur `web-02.lab`, `sudo rudder agent reset` puis un run se terminent par
   `Reports sent.`, sans ligne `error`.

Revenez enfin sur `rudder.lab` :

```bash
exit
```

## 🎯 Le challenge

`web-01.lab` ne rend plus compte. Trouvez pourquoi et corrigez la cause.
L'énoncé détaille ce qui est attendu :

```bash
dsoxlab challenge rudder-diagnostiquer-un-agent-muet
```
