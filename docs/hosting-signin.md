# Sign in with E-PEEL

BananaChat can let people sign in with their
[BananaWiki Hosting](https://hosting.bananawiki.com) account. BananaChat is
an OAuth 2.0 client of the hosting portal (authorization code with PKCE),
following the BananaSuite sign-in contract. BananaChat keeps its own
accounts: a hosting account is *connected* to one BananaChat account, and
that account's role, limits, two-step verification and data stay here.

Signing in this way is called **E-PEEL**, short for Electronic Pass for Entry,
Enrolment and Login. E-PEEL is the authentication service behind the portal's
OAuth 2.0 sign-in. Using it is optional: it is off until you set it up below.
It has no accounts of its own: it works with the accounts, passwords, two-step
codes and database of BananaWiki Hosting, so people sign in with the
credentials they use on the portal and BananaChat never sees the password.
BananaChat says E-PEEL for the sign-in (the button, with the long name
underneath, and its messages) and BananaWiki Hosting for the portal and its
accounts.

## Setting it up

1. On the portal, register an app (**Account → Developer apps**). As its
   redirect URI enter exactly:

   ```text
   https://<your BananaChat address>/login/hosting/callback
   ```

   **Admin → Settings → Sign-in** shows this address as BananaChat builds it
   (behind a reverse proxy, `BC_PROXY_MODE=1` makes it use the public name
   and `https`). The portal compares it character by character. Until a
   hosting administrator has reviewed the app, only its owner and hosting
   administrators can sign in with it.
2. Put the app's credentials in the server's environment (managed
   installations: `/opt/bananachat/config/app.env`) and restart:

   | Variable | Example | Purpose |
   | --- | --- | --- |
   | `BC_HOSTING_OAUTH_URL` | `https://hosting.bananawiki.com` | The portal. `/oauth/authorize`, `/oauth/token` and `/oauth/userinfo` are found under it. Must be `https://` (plain `http://` only to this machine, for a development portal). |
   | `BC_HOSTING_OAUTH_CLIENT_ID` | `bwa_…` | The app's client id. |
   | `BC_HOSTING_OAUTH_CLIENT_SECRET` | | The app's client secret (shown once by the portal). It is only sent to the portal's token endpoint (HTTP Basic) and never logged or shown. |

   All three are needed; a missing or invalid one leaves the feature off and
   logs a warning at start-up.
3. Choose the **sign-in mode** on **Admin → Settings → Sign-in**.

## Sign-in modes

| Mode | Sign-in page | Sign-up |
| --- | --- | --- |
| **Local accounts only** (`local`, the default) | Username and password, as before. The hosting pages answer 404. | As before. |
| **Both** (`both`) | The password form and **Sign in with E-PEEL**. | The hosting button (the first sign-in creates the account); `/signup` still works for invitation links. |
| **BananaWiki Hosting accounts only** (`hosting`) | Only **Sign in with E-PEEL**; passwords are refused. | The hosting button (the first sign-in creates the account); `/signup` (and invitation links) lead to it. |

Without a complete configuration the mode in force is always `local`, whatever
is saved; the setting is shown disabled with the reason. Changing the mode asks
for a recent confirmation (your password or authenticator code), like other
high-impact settings, and is recorded in the audit log.

## The first hosting sign-in

The portal tells BananaChat the hosting account's stable id. BananaChat looks
it up among its connections only: **a hosting account is never matched to a
BananaChat account by user name or email**. The first time, one page asks
for the rest:

- **Create the account** (the form on the page). The hosting name is suggested, or the closest free
  name when it is taken or not allowed here (3–32 letters, digits, dots,
  hyphens and underscores). The site's sign-up setting applies: closed sign-up
  offers no new account, invitation-only sign-up asks for an invitation code
  (in hosting-only mode an invitation link carries its code along), and accounts made per address
  and hour count as on the sign-up page. The new account gets a random
  password nobody knows; it signs in through E-PEEL.
- **Connect an existing account** (the button "I already have an account
  here" opens its form), proven with its username and password, and its
  two-step code when it uses two-step verification. Wrong passwords count
  towards the same limits as the sign-in page. The form is open from the
  start when the site takes no new accounts; a refused form keeps what was
  typed (passwords excepted).

A BananaChat account is connected to at most one hosting account, and a
hosting account to at most one BananaChat account.

Later sign-ins go straight to the connected account. A hosting sign-in never
asks for BananaChat's own two-step code: the portal asks for its own. Two-step
codes are asked after password sign-ins only (and the administrators'
requirement applies to accounts with a password). A suspended account is
refused as with a password.
Administrators' hosting sign-ins are in the audit log (`auth.admin_login`,
method `hosting`), other accounts' as `auth.hosting_login` (at most ten per
account in 15 minutes).

## Sign-up from an app

A5 of the BananaSuite sign-in contract: someone without an account creates a
BananaWiki Hosting account starting from this site and comes back
signed in. The account works on the portal, on every hosted wiki and here.

- `/login/hosting/start?create=1` (hosting mode, while the site takes new
  accounts) asks the portal for its sign-up form first (`prompt=create`). No
  page links to it: with the hosting button on the sign-in page there is no
  "Create an account", and whoever has no hosting account yet signs up from
  the portal's sign-in page.
- The portal applies its own sign-up rules (invite codes, address, approval,
  limits). An account that must confirm its address or wait for approval sees
  the portal's page for that, with a link back here.
- The flow's state remembers it was a sign-up. Back here, an unknown hosting
  account gets its account at once, named like the hosting account, under
  this site's sign-up setting and with the sign-up page's limits per address:
  no choice page. When that is not possible (the name is taken or not allowed
  here, the site needs an invitation code, sign-up is closed) the first
  sign-in's page takes over, with the reason and the create form filled in.
- An acting hosting administrator never creates an account.

## Sign-in methods

**Account → Security → Sign-in methods** shows, in one place:

- **E-PEEL**: connected as *name* since *date*, or **Connect**
  (with the password; it then continues on the portal and is refused when that
  hosting account is connected to someone else). **Disconnect** needs a
  password of the account's own and a mode other than hosting-only; the page
  says why otherwise.
- **Password**: **Change**, or **Set password** for an account made through
  E-PEEL (it has no password of its own,
  `users.password_set = 0`), after confirming with E-PEEL.
- **Two-step verification**: set up or turn off, with the note that codes are
  asked after password sign-ins. An account without a password sets one first.

BananaChat accounts have no email address, so there is no email row.

Administrators see the connection on the account's page in **Admin → Users**
and can remove it there or on the linking page (audited as
`admin.user_hosting_unlink`; that account is signed out everywhere and
connects again, with its password, at its next hosting sign-in).

## Confirming with E-PEEL

Wherever BananaChat asks for the password before a sensitive change (the
password, two-step verification, disconnecting, deleting all chats or the
account, and the administrators' confirmed actions), a connected account can
choose **Confirm with E-PEEL** instead; an account without a
password of its own sees only this. BananaChat sends the person to the portal
with `prompt=login` and `max_age=0` (a fresh sign-in, the portal's two-step
step included), with a `state` bound to the account and the browser session
that started it, and accepts the answer only when:

- the portal account (`sub`) is the one connected to the account,
- the portal says when that sign-in happened (`auth_time`) and it is no older
  than the start of the confirmation, less 60 seconds, and
- no administrator is acting as the account (below).

It then counts like a password confirmation for ten minutes in that browser
session (and as the administrators' recent confirmation), and is audited as
`account.hosting_confirm`. A portal that does not send `auth_time` (releases
before the BananaSuite sign-in round 3) never confirms anything: the person
gets a message saying so and keeps using the password.

## Hosting administrators acting as users

When the portal lets one of its administrators act as an account
(`admin_app_signin` on the portal), the portal's answer carries `act` (the
administrator) and `act_expires_at`. BananaChat then:

- signs in only to an account already connected to that hosting account: it
  never connects or creates one while acting (an unknown account is refused
  with a message), and refuses everything when **Allow hosting administrators
  to sign in as users** (Admin → Settings → Sign-in, on by default: the
  portal's setting is the main switch) is off;
- shows "*administrator* is signed in as *user*" on every page, with the end
  time and a sign-out button, and ends the session at `act_expires_at` (at most
  12 hours);
- refuses the password, two-step verification, sign-in methods (connect,
  disconnect, confirm), deleting all chats or the account, API keys, and every
  administrator action that needs a confirmation;
- records the sign-in (`auth.hosting_acting_login`, refusals as
  `auth.hosting_acting_refused`) and every audited action of that session as
  "*administrator* (BananaWiki Hosting) on behalf of *user*", with the
  administrator's portal account id.

No two-step code is asked and no device cookie is issued for such a session.

## Staying signed in, and one sign-out for the suite

BananaWiki Hosting, its wikis, BananaChat and BananaGit sign in and out together when they share the portal:

- **Stay signed in** on the sign-in page keeps the session for `BC_REMEMBER_DAYS` (30) days without use,
  across browser restarts; without it the cookie ends with the browser and the session after
  `BC_SESSION_DAYS`. An E-PEEL sign-in follows the choice made on the portal's sign-in page (its
  `keep_signed_in` claim), so it is made once for every app.
- **Signing out** of an account connected to E-PEEL signs it out of everything: BananaChat asks
  the portal (`POST /oauth/signout` with the app's client id and secret), which ends the account's portal
  sessions and tells every wiki and app it signed in to.
- **Signing out of the portal, a wiki or BananaGit** reaches BananaChat through the portal's list of
  sign-outs (`GET /oauth/signouts`, read every minute by the `hosting-signouts` background job): the account's
  sessions that E-PEEL started before the sign-out end. Sessions started with a password here stay,
  as on the wikis and BananaGit. A portal from before this feature has no list; nothing happens then.
- **Deleting the portal account** reaches BananaChat the same way, and its account here loses its link
  within a minute (reason `deleted`): it stays as an ordinary account, signing in with its password here if it
  has one. When the hosting administrator chose to delete the accounts in the wikis and apps too (reason
  `deleted_everywhere`), the account is deleted, with its chats and everything else it owns, as when an
  administrator deletes it here. The last administrator is never deleted this way: it stays, unlinked. Only a
  link made before the deletion is touched, so an account linked since (a portal restored from an older
  backup sends its events again) stays as it is. The audit log records `hosting.account_unlinked` or
  `hosting.account_deleted`, by the system.

- **Signing out after inactivity** (shared and public computers): a session without **Stay signed in** ends
  after `BC_IDLE_MINUTES` (10) nobody uses it, here as on the portal, the wikis and BananaGit; each counts its
  own activity. Opening a page or sending a form yourself counts (browsers mark those navigations
  `Sec-Fetch-User: ?1`), and so do typing, clicking and scrolling, which the page reports at most once a minute
  (`POST /session/activity`); requests the pages make by themselves (status checks, polling) do not. When the
  time is up the open page goes to `/session/idle`, which ends the session and shows the sign-in page, so
  nothing stays on the screen; a session another tab kept in use goes back.

Nothing needs configuring beyond the three `BC_HOSTING_OAUTH_*` settings.

## Linking accounts (administrators)

**Admin → Users → E-PEEL** lists every account with its link and
connects accounts in bulk. It always shows a preview first:

- Rules: one account; every account to the hosting account with the **same
  user name** (capitals don't matter); or a **pasted list** of
  `local_username,hosting_username` or `local_username,hosting_sub` lines (at
  most 500). BananaChat accounts have no email address, so there is no rule by
  email.
- Rows: *will link*, *already linked*, *conflict* (the hosting account is
  connected to another account here, the account here to another hosting
  account, several candidates, a suspended or pending hosting account), *not
  found*, or *skipped* (administrators unless **Include administrators** is
  ticked; suspended accounts).
- **Link** applies only the *will link* rows of that exact preview: BananaChat
  computes it again and compares a digest (an HMAC with the server's secret
  key); anything changed shows the new preview and links nothing. It needs a
  recent confirmation, and each link is audited (`admin.hosting_link`, with the
  rule). Each row has **Unlink**.
- **Switch to hosting-only sign-in** (also on the settings page) is refused
  while any active administrator is not connected.

Hosting user names are found with the portal's account lookup
(`/api/v1/admin/accounts/lookup`), which needs a portal API token of a portal
administrator with the `accounts:lookup` scope: **Admin → Settings → Sign-in →
Advanced**. The token is stored encrypted with a key derived from the server's
secret key, never shown again and never written to the audit log. Without a
token the page takes portal account ids only. BananaChat has no email
addresses, so no notice email is sent.

## Hosting-only mode and lock-outs

- **Guard.** Hosting-only sign-in can be chosen only while every active
  administrator is connected, the one switching included (choose *Both*,
  connect the accounts, then switch).
- **Recovery page.** While hosting-only is in force, administrators can still
  sign in with their password, and their two-step code, at
  `/login/recovery`. The page is not linked from the sign-in page, answers
  other accounts exactly like a wrong password, allows 10 attempts per address
  in 15 minutes on top of the sign-in limits, and every attempt is in the
  audit log (`auth.recovery_login`, `auth.recovery_login_failed`).
- **From the server.** As the service's user, with its environment:

  ```sh
  python -m bananachat.manage signin-mode           # show the saved and effective mode
  python -m bananachat.manage signin-mode both      # or local / hosting
  ```

  A change is recorded in the audit log (`operator.signin_mode`, by "server
  operator"). Like `reset-two-step`, it never creates or upgrades a database.
  Removing `BC_HOSTING_OAUTH_*` and restarting also brings back password
  sign-in (`local`).

Accounts created through E-PEEL have no password they know. In
`both` mode they can only sign in with E-PEEL until they set a
password (Account → Security, after confirming with E-PEEL); an
administrator can also give one a password (Admin → Users → Reset password).
Accounts made that way before schema version 33 are recognised from the audit
log.

## Security notes

- Each flow carries a random `state` kept in the session cookie (at most five
  at once, each for 10 minutes, used once) and a PKCE S256 challenge. The PKCE
  verifier is derived from the state with the server's secret key, so the
  cookie holds nothing secret.
- The callback is limited per address like sign-in requests
  (`BC_LOGIN_ATTEMPTS_PER_MINUTE`).
- The code is exchanged once on the token endpoint with HTTP Basic client
  authentication; the access token is sent to `/oauth/userinfo` in the
  `Authorization` header only, read once and dropped: it is never stored or
  logged. BananaChat asks only for the `profile` scope.
- Calls to the portal go to the configured origin only, without proxies or
  redirects, with 10-second timeouts and answers of at most 64 KiB.
- The account page, the two-step page and administrator pages asking for a
  confirmation name the portal in their `form-action` content security policy
  only while they offer to connect an account or to confirm with it.
- Account lookups go to the same origin, with answers of at most 1 MiB, in
  batches of 500 names.
