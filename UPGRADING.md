# Upgrading BananaChat

Updates keep the database, files, secret key and URLs. This page lists what
needs a decision or an action; the [changelog](CHANGELOG.md) lists every
change and [deployment](docs/deployment.md) explains the update itself.

On a managed server:

```sh
sudo bananachat source check
sudo bananachat update
```

The updater backs everything up, starts the new release and checks `/health`
before letting users back in. If anything fails it restores the old code and
database together.

## 1.8.0 to Unreleased

**Start from 1.8.0** (or 1.7.6, which has the same database schema, version
29). Started on an older database, this release stops with a message saying
so and changes nothing. See [Starting from a release before
1.8.0](#starting-from-a-release-before-180).

Seven database migrations, `v30_hosting_signin` to `v36_cleanup` (schema
version 36). To roll back, restore the backup the updater made: 1.8.0 cannot
open the upgraded database. Version 32 converts the appearance preferences
(fewer contrast and highlighting choices) without lowering anyone's. Sign-in
stays as it was (*Local accounts only*) until an administrator chooses another
mode, and the Konami code's banana shower stays the only keyboard easter egg
until an administrator adds others.

**Removed features** (version 36 deletes their data):

- **The music programme.** Its tracks leave the database. The audio files stay
  in the instance's `audio` folder; delete it once you no longer need them.
- **The community board.** Requests waiting for votes now wait for an
  administrator; pledged tokens go back to their owners.
- **BM mode.** Everyone gets the same interface.
- **The mascot's animation and the personal easter egg switches.** The
  sunglasses and the keyboard eggs stay, switched for the whole site in
  **Admin → Settings → Appearance**.

- **E-PEEL** is what signing in through the hosting portal is called
  (Electronic Pass for Entry, Enrolment and Login). It is a name only: the
  settings (`BC_HOSTING_OAUTH_*`, the sign-in mode `hosting`), the addresses
  and the stored links are the same, and the portal is still BananaWiki
  Hosting.
- **Optional: sign in with E-PEEL.** Register an app on the portal
  with the redirect URI `https://<site>/login/hosting/callback`, set
  `BC_HOSTING_OAUTH_URL`, `BC_HOSTING_OAUTH_CLIENT_ID` and
  `BC_HOSTING_OAUTH_CLIENT_SECRET`, restart, and choose the mode in
  **Admin → Settings → Sign-in** ([guide](docs/hosting-signin.md)). Behind a
  reverse proxy, check that the redirect URI shown there starts with your
  public `https://` address (`BC_PROXY_MODE=1`).
- Before choosing *BananaWiki Hosting accounts only*, connect every active
  administrator's account (Account → Security, or Admin → Users → E-PEEL);
  the switch is refused otherwise. If administrators are ever locked out, use
  `/login/recovery` or run `python -m bananachat.manage signin-mode both` on the
  server as the service's user.
- **Hosting sign-ins no longer ask for BananaChat's two-step code** (the
  portal asks for its own). Hosting administrators acting as a person can sign
  in as that person's connected account unless you turn off **Allow hosting
  administrators to sign in as users** (Settings → Sign-in); the portal's own
  setting is off by default. Confirming with E-PEEL needs a portal
  that sends `auth_time`; until then people keep confirming with their
  password.
- **Optional: the linking tool's account lookup** needs a portal API token with
  the `accounts:lookup` scope (Settings → Sign-in → Advanced).
- **Easter eggs.** The *Banana shower* switch in **Admin → Settings →
  Appearance** is now *Keyboard easter eggs*, with the egg editor under it.
  The personal switches are gone: everyone gets the eggs the site has on.

## Starting from a release before 1.8.0

Run 1.8.0 once, then update again. Its notes (`UPGRADING.md` at the `v1.8.0`
tag) cover the way there.

The updater of a release before this one can only take the newest release.
On such a server that update starts this release, which refuses the older
database, and the updater restores the installation as it was. Run this
release's updater from a checkout once, to deploy 1.8.0, then update as usual:

```sh
git clone --depth 1 https://github.com/BananaSuite/BananaChat.git /tmp/bananachat-new
sudo /tmp/bananachat-new/banana --root /opt/bananachat update --release v1.8.0
sudo bananachat update
```

Use your installation directory if it is not `/opt/bananachat`, and run the
same on the GPU server and the web server.
