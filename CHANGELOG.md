# Changelog

## Unreleased

This release upgrades installations running 1.8.0 or later (or 1.7.6, which has
the same schema); update an older one to 1.8.0 first (see
[UPGRADING](UPGRADING.md)). `sudo bananachat update --release vX.Y.Z` deploys one
named release instead of the newest, never an older one than runs now: an older
installation runs 1.8.0 this way.

A new installation's empty chat says where models come from while there is
none: an administrator gets a link to **Admin → Models**.

Seven database migrations (schema version 36): `v30_hosting_signin`
adds the `hosting_links` table and `site_settings.signin_mode`; nothing changes
until an administrator chooses another sign-in mode. `v31_easter_eggs` adds
`site_settings.easter_egg_configs` and the `easter_egg_finds` table; the
Konami code works as before until an administrator edits the easter eggs.
`v32_simpler_appearance` converts each account's appearance preferences to the
fewer choices below without lowering any (an older release still reads them).
`v33_hosting_signin_round3` adds `users.password_set` (0 for accounts made
through E-PEEL, found in the audit log), the acting and
confirmation columns of `auth_sessions`, and
`site_settings.hosting_allow_acting` and `hosting_lookup_token`.
`v34_announcement_text` empties an announcement whose switch was off: the
switch is gone and an announcement shows whenever it has a text.
`v35_keep_signed_in` adds `auth_sessions.keep_signed_in` (1 for the sessions
that exist, which were all kept) and `via_hosting`, and the
`hosting_signout_state` table. `v36_cleanup` removes the tables, settings and
columns of the features below.

### Removed

- **The music programme** (Admin → Music, the player and the token bonus for
  listening). Its tracks are deleted from the database; the audio files stay in
  the instance's `audio` folder until you delete it.
- **The community board** for quota requests. Requests that were waiting for
  votes now wait for an administrator, like every other request, and pledged
  tokens go back to their owners.
- **BM mode**, the simpler interface. Everyone gets the same screens.
- **The mascot's animation** and the personal easter egg switches. The banana's
  sunglasses and the keyboard easter eggs stay, switched on or off for the whole
  site in Admin → Settings → Appearance.
- Settings that did nothing since the credit-based limits became tokens (the
  second "slow" allowance). Forms and scripts that still send them are not refused.
- New installations start from one schema file instead of replaying every
  migration since the first release.

### One interface for the suite

- BananaChat and BananaWiki share one design: a slim 40px top bar with the
  sections after the name, a theme switch and the account button (initial,
  name and menu); 28px menu rows in every sidebar and menu, the current one
  marked with a short yellow tick; monospace labels for groups, table
  headings, counts and keys; 3px corners on controls and 5px on panels.
- The administration menu is grouped (People, Models, Compute, Site) and, on
  phones and tablets, one scrolling row instead of a second copy of the menu.
- Fewer duplicates: the account menu's first row is the account itself, the
  chat header's menu no longer repeats Share (or End for a chat without
  history), and Attach and Options are icon buttons beside the pickers.
- `/` focuses the chat search, as it focuses the page search on the wikis.
- The sign-in page shows one message at a time, at the top of the card and in
  the same words as the wikis and the portal ("You are signed out.", "Sign in
  to continue." when a page needs an account).

### Keep me signed in, one sign-out

- **Keep me signed in** on the sign-in page (`BC_REMEMBER_DAYS`, 30 days);
  without it the session ends with the browser. An E-PEEL sign-in
  follows the choice made on the portal.
- **Signing out after inactivity** (shared and public computers): a session
  without **Keep me signed in** ends after `BC_IDLE_MINUTES` (10) nobody uses
  it; opening pages, typing, clicking and scrolling count, requests the pages
  make by themselves do not. The open page then shows the sign-in page, and
  the sign-in page says so under the box.
- Signing out of an account connected to E-PEEL signs it out of
  the portal, its wikis and BananaGit; signing out of any of those ends the
  E-PEEL sessions here within a minute. See
  [hosting sign-in](docs/hosting-signin.md#staying-signed-in-and-one-sign-out-for-the-suite).
- A deleted BananaWiki Hosting account no longer leaves its account here
  linked to nothing: within a minute the account loses its link and stays as
  an ordinary account, or, when the hosting administrator chose to delete the
  accounts in the wikis and apps too, it is deleted with its chats, as if an
  administrator had deleted it here. The last administrator is never deleted
  this way; it stays, unlinked. Both are in the audit log
  (`hosting.account_unlinked`, `hosting.account_deleted`, by the system).

### Easter eggs you design

- Administrators design the keyboard easter eggs in **Admin → Settings →
  Appearance → Keyboard easter eggs**: up to 10, each with its own key sequence
  (recorded by pressing the keys), emoji or the mascot falling, how many and how
  fast, and what happens afterwards (open the easter egg page, show a message,
  or nothing). The Konami code's banana shower is the default egg. The editor
  is the one BananaWiki uses (BananaSuite `banana-eggs/v1`); a wrong list is
  refused with each problem shown next to it.
- The *Banana shower* switch is now *Keyboard easter eggs* and turns every one
  of them off.
- Signed-in people's finds are kept, once per egg; the new **easter egg page**
  (linked from Appearance) shows which ones they found and when, the others as
  "?". The personal data export lists the finds.

### Sign in with E-PEEL

- Signing in through the hosting portal is called **E-PEEL**, short for
  Electronic Pass for Entry, Enrolment and Login: the authentication service
  behind the portal's OAuth 2.0 sign-in. It is optional, and it has no accounts
  of its own: it works with the accounts, passwords, two-step codes and
  database of BananaWiki Hosting. The button reads **Sign in with E-PEEL**
  with the long name underneath, and the messages about such sign-ins say
  E-PEEL; the portal and its accounts keep the name BananaWiki Hosting.
  **Account → Security** and **Admin → Settings → Sign-in** say what it is.
- People can sign in with their BananaWiki Hosting account. Set
  `BC_HOSTING_OAUTH_URL`, `BC_HOSTING_OAUTH_CLIENT_ID` and
  `BC_HOSTING_OAUTH_CLIENT_SECRET` (an app registered on the portal, with the
  redirect URI `https://<site>/login/hosting/callback`), then choose the mode in
  **Admin → Settings → Sign-in**: *Local accounts only* (the default, as
  before), *Both*, or *BananaWiki Hosting accounts only*. See
  [sign in with E-PEEL](docs/hosting-signin.md).
- Hosting accounts are connected to BananaChat accounts by the portal's account
  id only, never by user name or email. The first hosting sign-in creates a new
  account (under the sign-up setting and its invitations; a free name is
  suggested when the hosting name is taken) or connects an existing one with its
  password and two-step code.
- People connect and disconnect their account on **Account → Security** with
  their password; administrators see the connection in **Admin → Users** and
  can remove it (audited).
- Switching to hosting-only sign-in needs every active administrator's account
  to be connected first, and a recent confirmation. In that mode administrators can
  still sign in with their password at `/login/recovery` (not linked, rate
  limited, every attempt audited), and the new operator command
  `python -m bananachat.manage signin-mode both` switches back.
- The personal data export names the connected hosting account.
- **Sign-in methods.** Account → Security has one *Sign-in methods* section:
  E-PEEL (connect or disconnect), the password (change it, or set
  one for an account made through E-PEEL) and two-step
  verification. Disconnecting needs a password of the account's own.
- **Confirm with E-PEEL.** Where a password confirms a sensitive
  change (and for the administrators' confirmations), a connected account can
  sign in again at BananaWiki Hosting instead (`prompt=login`, `max_age=0`;
  accepted for the connected account with a fresh `auth_time` only) and goes
  on without its password for ten minutes. Accounts without a password see only
  this. A portal that doesn't send `auth_time` never confirms.
- **No second two-step code.** A hosting sign-in no longer asks for
  BananaChat's own two-step code: BananaWiki Hosting asks for its own. Password
  sign-ins ask as before.
- **Acting hosting administrators.** When BananaWiki Hosting lets its
  administrators act as a person, they can sign in as that person's connected
  account (never connect or create one). Every page says who is acting; the
  session ends when acting ends; passwords, two-step codes, sign-in methods,
  deleting the account, API keys and confirmed administrator actions are
  refused; audited actions read "*administrator* on behalf of *user*". **Admin →
  Settings → Sign-in → Allow hosting administrators to sign in as users** (on
  by default) turns it off for this site.
- **Linking tool.** **Admin → Users → E-PEEL** lists every account
  with its link and links accounts one at a time, by the same user name or
  from a pasted list, always after a preview (conflicts, skipped
  administrators and suspended accounts are shown; a changed preview is
  refused), with Unlink on each row. Hosting user names are looked up with a
  portal API token stored encrypted under **Settings → Sign-in → Advanced**;
  without one, portal account ids are entered. Hosting-only sign-in can be
  switched on there, and anywhere, only while every active administrator is
  connected.
- The first hosting sign-in's page is one form that creates the account
  (name suggested, invitation code when the site asks for one). Under it, the
  button "I already have an account here" opens the form that connects an
  existing account.
- With the E-PEEL button on the sign-in page (`both` and
  `hosting` modes) there is no "No account yet? Create account": the first
  sign-in creates the account. `/login/hosting/start?create=1` still asks the
  portal for its sign-up form (`prompt=create`) and creates the account here
  at once on the way back; no page links to it. See
  [sign-up from an app](docs/hosting-signin.md#sign-up-from-an-app).

### One Save per page, at the top right

- Every page that changes settings has one **Save**, at the top right of its
  title, and it stays there while the page scrolls (under the top bar, on
  phones too). No page has a Save at the bottom or inside a card any more, and
  none has several. Lists keep their own actions (add, remove, revoke, test).
- Pages whose sections each had a Save now save every section at once, after
  checking all of them: a refused value shows the page again as typed, with
  each problem, and saves nothing. Only sections that changed are written and
  audited. This covers **Limits → General** (chat tokens, each service,
  automatic approval, model fallback), **Limits → Tiers**,
  **Limits → Models → Reasoning effort**, an account's **Limits**, **Cloud
  sessions** (settings, Git repositories, models) and a model's page (its
  details, reasoning levels and, while deprecated, the replacement, date and
  note). The easter-egg editor is saved by **Admin → Settings**' Save.
- Things that are each their own concern moved to their own page with their
  own Save: a model's limits (**Limits → Models**, one row per model), an
  external API provider's connection (**Connection settings**), a subscription
  account's settings (**Account settings**), and the images, tools and
  reasoning levels of an external API model (on the model's page).
- Actions are no longer labelled Save: the default personality is set with
  **Use for new chats**, an API key is renamed with **Rename**, and a reasoning
  level is given to one account with **Set level**.
- The forms each section had before keep working for pages open from an
  earlier version.

### The same look as BananaWiki

- BananaChat uses BananaWiki's colours (from the same palette, in both
  themes), type sizes, 32px buttons and fields, radii, quiet danger buttons,
  focus rings, ruled tables, badges, tinted messages and notices, menus and
  dialogs. The chat keeps its layout. Touch screens keep 44px targets, and
  secondary text has more contrast than before.
- Labelled buttons have no decorative icons, and each page has one primary
  action.

### Fewer settings

- **Contrast** has three levels, *Standard*, *High* and *Maximum*, instead of
  six. Accounts on +1 to +4 get *High* (as strong as the former +4), *Maximum*
  stays.
- **Highlighting in answers** is one choice (*Off*, *Subtle*, *Strong*) for
  bold and italic text, inline code, links and headings, instead of one per
  kind. Accounts keep the strongest level they had chosen.
- Rarely changed options are under **Advanced**, closed by default: letter
  spacing and the chat sidebar width, highlighting, colours and the background
  image.

### Dependencies

- filelock moves from 4.2.4 to 4.6.2 in `requirements.lock` (30 published
  advisories, fixed by 4.3.0, which is the new minimum). `pip-audit` reports
  nothing for the lock files again.

### Fixes

- `scripts/setup_subscriptions.py --allow-bwrap-userns` now works on Ubuntu
  releases whose `apparmor` package ships `bwrap-userns-restrict` (26.04, for
  one). That profile overrode BananaChat's and the sandbox check failed with
  `bwrap: setting up uid map: Permission denied`; the script now disables it
  (a link in `/etc/apparmor.d/disable`) before loading its own.

### Consistency with BananaWiki, and checks that pass again

- The language switcher lists Deutsch, English, Italiano, in the same order as
  on the wikis and the hosting portal.
- The documentation calls the sign-in box by its label, **Stay signed in**.
- `scripts/check_browser.py` and three browser and migration tests follow the
  new interface again (three contrast levels, compact rows in the reasoning
  list, Easter eggs folded under Advanced, Save in the page header, the
  `v33` columns), so CI's browser job and the test suite pass.

## 1.8.0 — 2026-11-09

There are no database changes (the schema version is still 29), so 1.7.6 can still open the database.

### Interface

- The interface has a quieter style. Yellow is now only used for primary buttons, the current menu item and links in answers. Avatars, badges, meters and switches are neutral.
- The top bar shows the main sections and the account menu. **Appearance** (previously *Customise*) has moved to the account menu, next to Account, BM mode and Sign out.
- The account page is split into tabs: Profile, Security, Limits, Access and Data. Old links (`#two-step`, `#quota`, `#access`, `#data` and `#delete`) open the matching tab.
- Text in English, Italian and German is shorter. Page introductions and hints that only described the interface have been removed.

### Administration

- The admin menu is a single list: Dashboard, Users, Models, Access, Limits, Personalities, Workers, Cloud sessions, Music, Activity and Settings. Phones show the same list, and old URLs still work.
- Several pages are split into tabs: **Users** (Users, Invitations), **Models** (Catalogue, Downloads, Providers, Categories, Settings), **Limits** (General, Models, Tiers and grants, Requests), **Activity** (Metrics, Audit log, Chats, No-history chats, Errors) and **Settings** (General, Sign-in, Maintenance, Appearance, Backup and restore).
- The dashboard shows the service status, items to review, key figures, the model server and recent activity.
- Each form has one Save button. Sampling parameters are under **Advanced** on the model page.

### Dependencies

- Updated pypdf to 6.21.4 to fix seven known vulnerabilities. `requirements.txt` now requires at least this version.

## 1.7.6 — 2026-10-30

Two database migrations (`v28_device_epoch`, `v29_community_kinds`, schema version 29).

### Security: slow request bodies

- A request body that stops arriving for `BC_BODY_STALL_TIMEOUT` seconds (new, default 20), or that comes in
  slower than `BC_BODY_MIN_KBPS` (new, default 32), ends with `408` and frees its server thread, so clients
  sending bodies very slowly can no longer hold the request threads (`0` turns the limits off).

### Security: accounts and sign-in

- Device cookies (a browser that signed in before has sign-in and code limits
  of its own) now belong to the account's current two-step set-up and
  sign-out: turning two-step verification on, off or resetting it, changing
  the password, a suspension and *Sign out everywhere* retire them. Cookies
  collected while two-step verification was off can no longer multiply the
  number of codes someone with the password may try, and all known browsers
  together have at most 200 wrong codes a day. A browser keeps its device
  cookie when it signs in again.
- Known browsers still count towards their address, with ten times the
  `BC_LOGIN_ATTEMPTS_PER_MINUTE` and `BC_LOGIN_FAILURES_PER_ADDRESS` limits, and
  an account keeps at most 50 login sessions (signing in once more ends the
  one used least recently).
- Passwords typed to confirm something (account page, administrator
  confirmation) share one limit per account, 10 per 15 minutes and 50 a day;
  wrong authenticator codes given as an administrator confirmation count
  towards the account's sign-in code limits.
- Suspending an account stops its chat and API answers, image generations and
  agent tasks that are already running, as deleting it does.
- Creating an account or an invitation from the administration pages now asks
  for the administrator's recent confirmation, as opening sign-up to everyone
  does: the account, or the one an invitation lets someone make, keeps working
  after a borrowed session ends.
- An account export that is already downloading stops (the file ends cut
  short) when the browser session that started it ends (signing out,
  *Sign out everywhere*, a password change), or that account is suspended or
  deleted; an administrator's export of another account also stops when the
  administrator is no longer one.
- The database export (Migration page) and the metrics CSV export that are
  already downloading stop the same way: when the browser session that
  started them ends, or the administrator is suspended, deleted or no longer
  an administrator.
- Deleting an account deletes its cloud-session sandboxes and stored uploads
  at once (and, from the administration page, its background image). The
  cleanup jobs remove sandboxes and stored uploads of tasks that no longer
  exist.
- Invitations stop working when their creator is no longer an administrator
  (demoted or deleted), whatever role they give; a timed suspension of the
  creator that has ended no longer holds them back.
- Dates at the edge of the calendar in administration forms are refused
  instead of failing with an error page.
- Personal data and chat exports (account page and administration) are
  written as they are downloaded, so memory stays small whatever the account
  stores; one export per account runs at a time, and they start only from the
  page buttons (POST).
- Large responses (attachments, files, exports, chat downloads, long pages)
  are written by threads of their own, `BC_DOWNLOAD_THREADS` (new, default 8)
  on top of `BC_HTTP_THREADS`, at most a quarter of them for one person or address,
  so slow readers cannot take the threads that answer pages, health checks and
  answers. Chat pages and share links show at most 1 MB of message text at a
  time (the rest behind "show earlier"); share links answer 60 views a minute
  per address.
- Markdown downloads of a chat answer 30 an hour per address from a share link
  and 60 an hour per account for the owner's own chats (429 beyond).
- A Markdown download of a chat reads at most 1 MB of message text at a time
  (or one message), as the chat pages do, so a reader that stops reading no
  longer keeps up to 200 whole messages in the server's memory.
- The database export (Administration › Backup & migration) takes its
  download place first: a refused export (429 or 503) no longer copies the
  database or adds an audit entry.
- The administrator's no-history audit page of a chat shows at most 4 MB of
  copied text at a time, the newest entries first (the rest behind "Show
  earlier entries").
- Nobody can grow the audit log (kept for good) at will: *Sign out
  everywhere else* and signing one device out from the account page always
  work, but past 10 and 20 respectively in 15 minutes an account's further
  ones are written to the application log instead of the audit log (refusing
  them would let a stolen session stop the owner from signing it out), and
  stopping a personality's share link is recorded only when a link was
  shared.
- Signing in with a two-step recovery code always works, but past 10 in 15
  minutes an account's further ones are written to the application log instead
  of the audit log (renewing the codes with one of them gave ten more each time).
- Message text has an account storage limit, `BC_CHAT_MAX_ACCOUNT_TEXT_MB`
  (new, default 1024), like attachments: the account's chats and the copies of
  its no-history chats kept for administrators; a message over it is refused
  with 413 `storage_limit`. Administrators are exempt.

### Security: answers, limits and workers

- An image request that waited in the queue is refused (403, nothing charged)
  when the model was locked for the account, unpublished or taken off its
  access meanwhile, as text answers are.
- Streamed answers (API, playground, images) keep generating, are charged and
  free their inference place whether or not the client reads them; a client
  that stops reading for `BC_WRITE_TIMEOUT` seconds (new, default 120, 0 off)
  is disconnected, also on the web chat stream.
- A running API answer holds what it may cost until it ends, so answers
  running at the same time cannot together spend more than the allowance.
- An account's chat answers, API and playground answers and images share one
  place in the inference queue (one running and three admitted per account
  and lane, as documented) instead of one per kind, so one account can no
  longer take three local inference places at once.
- A local model answering after a hosted model failed (and the other way
  round) waits for a place in its own queue lane, so fallbacks no longer run
  past `BC_MAX_CONCURRENT`, the `BC_MIN_FREE_MEMORY_MB` check or the
  account's local place.
- Temporary unlimited requests on the community board always wait for an
  administrator, and effort and rate requests (which cost supporters nothing)
  are offered to the community only when an administrator lists them.
- Invalid Unicode in a request is refused with 400 `invalid_text`; one failing
  request rests at most one Claude or Codex subscription account.
- A worker's reported prompt usage is capped by the server's own estimate;
  worker job long-polls count against the long-request places.
- An address that several workers' networks contain is refused for helper
  sessions (name the worker with `--worker`); the helper always says which
  worker answered. Browser terminal and VNC sessions end with the sign-in that
  opened them.
- Workspace uploads to cloud sessions are one at a time per person and 30 an
  hour; a busy runner makes a task wait instead of dropping its files.
- Files added to cloud-session starts are kept on the web server only until
  they are copied into the sandbox, or for a day when a run could not copy
  them; `BC_AGENTS_MAX_STORED_UPLOAD_MB` (new, default 100) limits what one
  account has waiting, so starting and stopping tasks cannot fill the disk.
- The cloud-session workspace browser reads one folder or file at a time per
  person (all tabs together) and 60 a minute, answering 429 with
  `Retry-After` beyond that; the sandbox runner lets one sandbox run at most
  `BC_SANDBOX_MAX_EXECS_PER_SANDBOX` engine operations (new; by default its
  share of `BC_SANDBOX_MAX_EXECS`, at least 2). Browsing a workspace from many
  tabs no longer makes other people's agent commands fail as "busy". Git
  imports keep their 120-second limit against slow servers. Model downloads
  check the registry host the way Ollama reads names.
- Chat search stops after 2 seconds (503 `search_too_slow`; it first
  finishes the message it is comparing, so about 5 seconds with 8 MiB
  answers) and each web process runs two at a time, one per account (503
  `server_busy`), so crafted
  phrases over a large history cannot keep every request thread and CPU core
  busy. An account's new search stops its previous one (409
  `search_replaced`), so searching as you type still shows the last query.
  An account may search for 10 seconds a minute (429 `search_budget`), so a
  couple of accounts cannot keep the search places taken for everyone.
- An answer's PDF download takes one of the account's download places before
  it is rendered (two at a time per web process), and an account may spend 10
  seconds a minute rendering PDFs (429 with `Retry-After` beyond that), so
  answers made of many short lines cannot keep a CPU core busy.
- A worker's job over 64 KB takes a download place (or, with none left, a
  long-request place) before it is claimed, and keeps it until the worker has
  read it, one at a time per worker: a worker that reads its jobs slowly can
  no longer hold every server thread. Without a place the job waits for the
  next poll (no protocol change). A non-streamed `/v1` or remote-access answer
  over 64 KB keeps its long-request place until it has been read.
- Backups and rollback packages store hard-linked files as copies (packages
  of earlier releases still restore).
- Uploads and retention refuse a snapshot index over 128 KiB in the backup
  repository without downloading it, so a branch pushed there with a huge
  index can no longer make every backup run load it into memory.
- Backup uploads and `backups prune` fetch each snapshot they examine into a
  repository of their own, removed straight after, and read at most 40
  unauthenticated snapshot branches per run: branches pushed by someone else
  no longer pile up their objects on disk or make a run take hours. An upload
  behind more than 40 of them stops with an error naming the cause.
- Backup commands read Git's listings of the backup repository (snapshot
  trees, branches) only up to their limits, and snapshot trees are no longer
  listed recursively: a branch of a few KB whose folders repeat one another
  can no longer make `backups run`, `verify` or `restore` load gigabytes.
- The worker tunnel relay (`BC_WORKER_REMOTE_ACCESS=1`) waits for at most 128
  connections that have not proven the installation key yet, closing any
  more at once, and gives each 10 seconds for the whole challenge: another
  local user can no longer make it start one thread per connection.
- Downloaded files (attachments, exports) are served with
  `Content-Security-Policy: default-src 'none'; sandbox`.
- The metrics CSV export starts only from the button on **Administration →
  Metrics** (POST); a refused one (no download place free) is not audited.
- The access log hides the token of personality share links
  (`/personalities/shared/[token]`), as it does for chat share links, also
  when the client doubles the slashes.
- filelock 4.2.1, pypdf 6.21.2 and, for installing, setuptools 84.2.1
  (published vulnerabilities).

## 1.7.3 — 2026-10-24

### Claude and Codex subscriptions: sign in from the administration page

- Accounts can now be signed in without a shell on the server. **Add an
  account** with a *new private profile* and click **Sign in**: the server runs
  the official CLI's own login in that profile, inside its sandbox, and the
  page shows its link (Claude: open it, approve, paste back the code it shows;
  Codex: open `auth.openai.com/codex/device` and enter the one-time code). The
  login is then checked with the CLI's own status command. **Sign out** uses
  the CLI's logout; deleting the account deletes its profile. Starting a
  sign-in needs a recent confirmation.
- `scripts/setup_subscriptions.py` (run once as root) prepares a managed
  server: it copies the installed CLIs to a root-owned folder, creates the
  profile folder, writes the connector manifests (with the new `managed_root`)
  and their settings, checks the sandbox as the service user (with
  `--allow-bwrap-userns`, it installs the AppArmor profile Ubuntu 23.10 and
  later need) and restarts BananaChat.
- A **Setup** checklist on the Claude and Codex pages reports the module, the
  configuration, the CLI, the sandbox and sign-in support, each with its fix,
  instead of a pool that silently did nothing. Connector errors are shown.
- Providers' terms still apply: shared subscription routing needs their
  approval ([router design](docs/subscription-router.md)).

### Worker PCs

- **Maintenance access** (`BC_WORKER_REMOTE_ACCESS`, off by default on the
  server and on every worker): a terminal and a VNC viewer in the browser, and
  native SSH, VNC and RDP clients through the new connect helper
  (`bananachat_connect.py`: `proxy`, `forward`, `socks`, `shell`) with
  revocable access keys. Workers connect out, so nothing is opened on their
  network; each gets an address in a virtual network (`BC_WORKER_SUBNET`) and
  can share machines of its owner's network. The owner decides what is
  reachable and the worker checks every session itself; sessions need a recent
  confirmation, are logged and time out ([workers](docs/workers.md#maintenance-access)).
- **Model management**: download a model to one worker or to every online
  worker, remove models, follow progress, cancel and retry from the Workers
  pages. Workers refuse names outside the Ollama library and Hugging Face and
  downloads without `BC_WORKER_MIN_FREE_GB` free; owners can switch it off.
- Workers report memory, video memory and free disk space, and relay the
  reasoning of thinking models; requests that ask for reasoning go only to
  workers that relay it.
- Worker daemon 1.7.3; older daemons keep working unchanged.

### Model downloads never stay queued for ever

- Model downloads and ComfyUI checkpoints have separate slots, so a checkpoint
  waiting for its agent no longer keeps Ollama downloads queued.
- A watchdog puts back downloads whose run vanished; a queued download says
  why it waits; **Retry now** starts one at once; outage records older than 15
  minutes are ignored.
- The background leader runs periodic jobs in parallel (one slow job no longer
  delays the others) and writes a heartbeat; the Model downloads page warns
  when no process runs the background services.

### Hosted models keep answering when Ollama or a worker is down

- Requests to external providers and the Claude and Codex pools wait and run
  in a queue lane of their own (`BC_MAX_CONCURRENT_HOSTED`, default 16), so
  requests stuck on an unreachable model server or worker no longer hold them
  up.

### Local model servers

- LM Studio, llama.cpp and vLLM providers can be marked **Runs on our own
  hardware** (the local presets are, and existing providers made from them are
  marked by the upgrade): their models count as local models, their lists are
  checked every minute, automatic enrolment publishes every chat model they
  list, and their models hide while the server is off and return when it
  answers. LM Studio's and llama.cpp's own APIs add context length, vision,
  tool use and embedding detection ([external providers](docs/external-providers.md)).

### BM mode (easy mode)

- A simpler interface that hides reasoning effort, sampling settings,
  personalities and the extra pages, and sends their defaults.
- Administration → Settings turns it **on for everyone** (nobody can switch it
  off) or leaves it **per account**, off unless switched on. Per account,
  people switch it themselves in Customise or the account menu while the site
  allows it; otherwise only administrators do.
- On an account's page administrators switch it on or off and choose who
  switches it for that account: the site's rule, the person, or administrators
  only. Settings also turns it on or off for every account at once, and the
  users list marks accounts that use it.

### Easter egg settings

- Every easter egg can be switched off: the lively mascot (bobbing, blinking,
  hopping), its sunglasses (the click secret) and the Konami code's banana
  shower. Administrators choose which the site offers (Administration →
  Settings → Easter eggs); each person switches off any of those in
  Customise → Easter eggs, applied at once without a reload. All stay on
  unless switched off.

### Stability and safety

- Gunicorn's threaded worker could write a stray byte into the database file
  when a worker was replaced while an answer was still being handed over (it
  reused a closed wake-up pipe's descriptor); `gunicorn.conf.py` now guards
  that pipe.
- Long-running WebSockets and worker polls count towards the threads streaming
  answers may use, so pages and health checks always keep threads free.

### Upgrade

- The database is upgraded to schema version 27 (`v27_worker_maintenance`:
  worker sessions, access keys and commands, worker reasoning and hardware
  columns, `external_providers.local_backend`, the queue lane, the BM mode
  settings (site and per account) and the easter egg switches). See
  [UPGRADING.md](UPGRADING.md).

## 1.7.2 — 2026-10-20

### Claude and Codex subscription pools

- Pools of Claude and Codex (ChatGPT) subscription accounts, answered by the
  official command-line tools under private server profiles signed in to
  their own subscriptions. Both are off until an operator sets
  `BC_CLAUDE_EXTENSION` or `BC_CODEX_EXTENSION`. A Claude model is only ever
  answered by a Claude account, and a Codex model by a Codex account.
  Administration → Models → Claude and Codex: accounts, profiles, caps, usage
  and model enrolment ([Claude](docs/claude-code.md), [Codex](docs/codex-cli.md)).
- Each account can stop at a share of the provider's own five-hour and weekly
  allowance (for example 70 % and 90 %) and, per model family such as Fable,
  at a share of that family's allowance. Local token budgets remain. Without
  provider usage an account with a percentage cap does not serve, and
  what is left in a pool shrinks that provider's model limits.
- Accounts are leased in the database, so every Gunicorn worker routes safely.
  A failed account rests and another is tried before any text is produced; a
  request that finds every account busy waits up to 15 seconds. A request the
  adapter rejects (too long, not text) rests no account. A Claude account that
  starts using paid extra usage is rested instead.
- Codex models come from the tool's own catalogue. The Codex transport switches
  off every tool its configuration can remove, stops an answer at any tool
  activity and answers in one piece rather than streaming.
- `BC_SUBSCRIPTION_PROBE_INTERVAL` sets how often usage is read again and rest
  periods end. A provider without an adapter or an active account stops
  offering its models until one is configured.
- `provider_capacity_unavailable` (503, `Retry-After: 30`) is back for an
  exhausted pool ([API](docs/api.md)).
- The database is upgraded to schema version 26 (`v26_subscription_pool`: the
  pool tables, and `ai_models.backend` also allows `codex`). The 1.6 pool is
  not carried over; see [UPGRADING.md](UPGRADING.md).

### Proxy behind Cloudflare

- `bananachat proxy` writes a site that also answers on port 80, so certificates
  can be issued and Cloudflare's Flexible SSL does not redirect in a loop. It
  takes the visitor's address from Cloudflare, keeps idle connections for 16
  minutes and, when the domain is proxied, skips the TLS-ALPN challenge.
  `--cloudflare` and `--no-cloudflare` override the DNS lookup, and `--email`
  sets the certificate contact ([deployment](docs/deployment.md#behind-cloudflare)).

## 1.7.1 — 2026-10-18

### Security

- Compute gateway: clients without a valid token can no longer take every
  connection slot. Only requests with a valid token count towards
  `BC_COMPUTE_MAX_CONNECTIONS`, and an address that sent too many wrong tokens
  gets 429 before its upload is read.
- Servers that require signed updates accept only SSH signatures from the
  allowed signers file, also for a tag or commit whose message quotes one.
- Maintenance commands run as root (updates, backups, restores,
  `compute rotate-token`) do not follow links planted in the data folder when
  they set a file's mode or owner.
- Minimum dependency versions: Pillow 13.0.0 (image decoder fixes), pypdf
  6.21.1 (limits on parsing crafted PDFs) and filelock 3.20.3.

### Fixes

- API and playground: chat completion bodies have room for their images (4 MB
  plus up to `BC_CHAT_MAX_REQUEST_MB` of base64 images), so images up to
  `BC_CHAT_MAX_IMAGE_MB` are accepted as documented.
- Request bodies sent without `Content-Length` that exceed the limit get 413
  instead of an invalid JSON error.
- An API provider at `http://localhost` works when localhost resolves to `::1`
  and private endpoints are allowed.
- Attachments with long names in non-Latin text or with typographic
  punctuation display, download and keep their extension; names over 160
  characters are accepted.
- Agent tasks on OpenAI-compatible and Anthropic models can be continued after
  a run stopped partway through a step.
- Agent model calls that a provider bills without producing output are
  charged, as in chat and the API.
- Chat downloads and account exports read attachments in batches.
- Encrypted Git backups:
  - `backups run` checks the staging space it needs before uploading, and
    uploads and downloads need less disk space at their peak.
  - The next backup command removes working files that an interrupted one
    left under `config/remote-backup`.
  - `backups restore` holds the backup lock until it is done.
  - A branch with a name that is not valid UTF-8, or that only ends like the
    series name, no longer breaks listing, uploads, restores or pruning.
  - `backups configure` keeps the stored recovery key when `--key-file` is
    left out, and replaces it with a different key only with `--replace-key`.
  - Restoring a snapshot uploaded by 1.6 after a rollback explains why it is
    refused and how to recover it ([backups](docs/backups.md)).
- Worker: while you use the computer, all of Ollama's threads and model runner
  processes run at lower priority.
- Worker: the systemd unit loads its settings file and sets
  `BC_WORKER_ENV_FILE`.

### Interface

- German interface, chosen automatically for browsers that prefer German.
- Menus and pop-up forms stay on screen on phones and tablets, with larger
  text and inside tables.
- Long paths in the worker setup steps wrap instead of scrolling the page
  sideways.
- Rate-limit, "session ended" and "administrator access required" errors, the
  API playground's errors and the cloud sessions' "sending paused" notice
  follow the interface language.
- Texts with a number use the singular for 1 ("1 hour", "1 step").
- Italian: interrupted cloud sessions read "Da riprendere", the stop button
  "Interrompi", and file sizes and durations use a decimal comma.
- The banana in the top bar is BananaWiki's mascot; its sunglasses are kept in
  the browser.

### Development

- `./dev.sh` upgrades an existing `.venv` to the newest versions in range.
- `scripts/check_upgrade.py` tests upgrades from 1.7.0 and 1.6 by default;
  `--from` can be repeated.
- Playwright 1.64.0 for the browser checks; CI actions on their Node 24
  releases, pinned by commit; Markdown renderer tests on Node.js 22.23.3.

### Upgrading

- Linux workers: run `python bananachat_worker.py install` again (with
  `--system` if you used it) and restart the service. See
  [UPGRADING.md](UPGRADING.md).

## 1.7.0 — 2026-10-11

### Upgrading

- Run `sudo bananachat update` after reading [UPGRADING.md](UPGRADING.md).
  The database is upgraded in place to schema version 25.
- The Claude subscription connector is removed; offer Anthropic models through
  the Anthropic API provider.
- Changing a password revokes the account's API keys unless the box is
  unticked.
- Attachment limits count the text stored from documents, so some accounts may
  be over them after the update.
- Restoring onto a new server needs `--trust-source`; snapshots made by 1.6
  need `--allow-unauthenticated`.
- Automatic updates need signatures. Servers installed before 1.7 keep
  following their branch until `source set --track tags`.

### Removed

- The Claude subscription connector and its account pool. They pooled consumer
  subscriptions, which Anthropic's terms do not allow. The upgrade retires the
  models it served (chats keep their history) and drops its tables.
- `BC_CLAUDE_*` settings are ignored with one warning at start.
- The `provider_capacity_unavailable` API error; busy providers answer
  `provider_rate_limited` or `provider_overloaded`.

### External API providers

- OpenAI-compatible and native Anthropic providers, with private keys,
  connection checks, model selection and optional automatic enrolment
  ([setup](docs/external-providers.md)).
- Presets for Anthropic, OpenAI, OpenRouter, Google Gemini, Mistral, Groq,
  DeepSeek, xAI, Together, Fireworks, Azure OpenAI, LM Studio, vLLM, llama.cpp,
  LiteLLM and other OpenAI-compatible services.
- **Test connection** checks the key and the model list and can stream a short
  answer; failures say what went wrong.
- The provider page lists every model with context window, prices and
  features. A model is withdrawn only after two listings in a row omit it.
- Reasoning output from Claude, OpenRouter, DeepSeek, vLLM, Mistral and xAI is
  shown; **Max** effort is sent as `xhigh` to OpenAI-compatible APIs.
- Agents on Claude models keep extended thinking through tool rounds.
- Limits use the provider's token counts, also for interrupted answers.
- Clear error codes: `provider_rate_limited`, `provider_overloaded`,
  `provider_unavailable`, `provider_rejected_request`,
  `provider_misconfigured` and `model_not_found`.
- Provider keys are encrypted at rest with a key derived from the instance
  secret. New dependency: `cryptography`.
- Connections pin verified DNS results, require HTTPS for public endpoints,
  block metadata addresses and never forward credentials through redirects.
- Gemini models enrolled with 1.6 keep their public ID, limits and access.
- Hosted models stay available while the local model server is down.

### Sign-in and accounts

- Optional two-step verification with an authenticator app and recovery codes
  ([details](docs/two-step-verification.md)). New dependency: `qrcode`.
- Administrators can require two-step verification for all administrators
  and reset it for an account that lost its codes.
- `sudo bananachat reset-two-step USERNAME` turns it off from the server.
- High-impact administrator actions ask for the password or a code unless the
  browser confirmed in the last ten minutes.
- Sign-in limits no longer lock out people who share an address: a browser
  that signed in before has its own allowance. New settings
  `BC_LOGIN_ATTEMPTS_PER_MINUTE`, `BC_LOGIN_FAILURES_PER_ADDRESS`,
  `BC_LOGIN_FAILURES_PER_ACCOUNT`, `BC_SIGNUPS_PER_HOUR` and
  `BC_SIGNUP_FAILURES_PER_HOUR`.
- API keys can be read-only and can expire after 7, 30, 90 or 365 days.
- Changing the password or signing out other devices also revokes API keys
  unless unticked.
- With secure cookies, the session and device cookies use the `__Host-`
  prefix. Existing sign-ins move to it within one day.
- Custom invitation codes need at least 12 letters or digits; administrator
  invitations must expire within 30 days. Older ones are marked **Weak**.
- The personal data export includes API key scope and expiry and the two-step
  status.
- Sign-in, password changes and deletions recheck credentials inside the
  database transaction.

### Chats and usage

- One five-hour token allowance replaces the separate slow allowance. The
  upgrade combines the old regular and slow amounts when slow tokens were
  enabled.
- Admin → Limits has separate switches for charging local and cloud chats.
  Local chats are not charged by default.
- Internal token and rate exemptions can be set separately per account and per
  model.
- New reasoning level **Extra** (`xhigh`) between High and Max.
- Answers are charged when the chat or account is deleted while they generate,
  and when a Gunicorn worker is replaced or stopped.
- Interrupted answers are charged more accurately (images, CJK text, silent
  reasoning).
- New API error codes `503 interrupted` and `503 busy`.
- `BC_CHAT_MAX_ACCOUNT_ATTACHMENT_MB` (1024) limits each account's
  attachments; attachment limits count what is stored.
- `BC_CHAT_MAX_IMAGE_DIMENSION` (2048) limits the stored size of image
  attachments.
- Requests a model cannot read no longer count towards marking it failing;
  undecodable API images get `400 invalid_image`.
- Shared links stop working while the owner is suspended or deleted.
  Administrators can stop or block sharing of a chat.
- A link whose text names a different site than its target shows the real
  host.
- Interrupted answers have a **Try again** button.

### Workers and compute servers

- Volunteer workers that time out, fail or break the protocol are paused for
  1 minute, doubling up to 1 hour.
- Failures caused by a request do not pause the worker, so one account cannot
  pause every worker.
- Model management on the compute gateway can need its own token;
  `compute rotate-token` adds it to existing servers.
- After 20 wrong tokens in a minute from one address, the gateway answers 429.
- `BC_CHECKPOINT_AGENT_INSECURE_NETWORKS` and
  `BC_AGENTS_RUNNER_INSECURE_NETWORKS` allow plain HTTP on listed private
  networks. The `*_ALLOW_INSECURE_TAILSCALE` settings are deprecated aliases.
- Both clients warn once per address when the token is sent without TLS.

### Agents and cloud sessions

- Cloud sessions can be opened to administrators only, everyone signed in, or
  the existing access lists. New installations keep them off.
- Permissions, model access and budgets are checked again after queue waits
  and before each step.
- Repository imports respect the per-user limit under concurrent starts.
- Sandboxes start on Podman 4, and the post-start check covers Podman too.
- A command that cannot be stopped ends its sandbox.

### Operations, backups and releases

- Managed updates follow release tags; new installations deploy the highest
  `vX.Y.Z` tag.
- `updates enable` requires `--require-signatures` or an explicit
  `--allow-unsigned`. With signatures required, only an annotated tag
  SSH-signed for its own name is deployed.
- Releases install from hash-pinned locks (`requirements.lock`,
  `requirements-build.lock`), wheels only.
- Encrypted Git backup snapshots are authenticated before anything is
  decrypted.
- Restores no longer deploy a package's bundled source unchecked; a new server
  needs `--trust-source REVISION`.
- `backups configure --append-only` and `backups prune`.
- Retention counts only authenticated snapshots and never goes below `--keep`.
- Packages taken before an update or restore leave model weights in place.
  Updates check free space before stopping anything.
- Static assets are versioned, so a normal reload after an update loads the
  current interface.
- Administrators can show or hide model-server offline notices; users can hide
  them for 24 hours.

### Interface

- A more compact layout across the application, with one page frame, grouped
  settings and a header that folds into a menu when space runs out.
- Form errors appear inside the form and are announced to screen readers.
- Tables on phones show each row as a card.
- Better contrast, larger touch targets and visible switch states.
- English text uses British spelling; URLs and setting names are unchanged.
- New favicon, logo and home-screen icon.

### Development

- CI runs Ruff's security rules, a dependency audit and the sandbox tests on
  Podman.
- The Markdown renderer tests fail instead of skipping when Node.js is missing
  in CI.

## 1.6.0 — 2026-09-30

A rewrite of the application for its open-source release. It updates existing
installations in place.

### Upgrading

- Run `sudo bananachat update`. The upgrade keeps accounts, chats, API tokens,
  quotas, settings and sign-ins.
- A site still named "BananaAI" is renamed to BananaChat.
- Old sign-in cookies are converted to server-side sessions.
- Old requests-per-minute settings, daily credits and quotas become the new
  limit policies (1 credit = 1,000 tokens).
- `BC_INFERENCE_OUTAGE_MODE=fallback` needs `BC_INFERENCE_FALLBACK_URL`.

### Two servers by default

- The default layout is a compute server with Ollama plus a web server.
- `install --mode compute` prints a pairing code; `install --pair` on the web
  server tests and stores the connection.
- A web server never runs Ollama itself, and gets an outage banner when the
  compute server is unreachable.
- `--ollama-url` uses an Ollama that already runs on the machine.
- After a restore, the web server offers to download missing models.

### Limits

- Token limits per five hours and, optionally, per week, for chat, the API and
  agents.
- Request-rate rules per second, minute, hour or day, with OpenAI-style
  `x-ratelimit-*` headers.
- Per-model weights, rate rules and token limits.
- Reasoning effort levels unlocked by administrators, by request or
  automatically.
- Tiers, dynamic adjustment to demand, grants and per-account custom limits.
- Users can ask for more from their account page; the community can back a
  request with part of its own quota.
- When a model's quota is used up, the chat falls back to a model the person
  can still use.

### Models

- Model capabilities, context length and reasoning levels are detected.
- New models wait for review or are enabled automatically with limits.
- Missing or failing models are hidden and come back when they work again.
- Downloads survive restarts, retry with back-off and are verified by digest.
- Claude subscription pool (removed in 1.7.0).

### Personalities

- Avatar, accent colour, description, greeting, conversation starters,
  preferred model and response style.
- Templates, share links, JSON import and export, and featured personalities.

### Agents (off by default)

- Coding tasks run by a tool-capable model in an isolated sandbox on the
  compute server ([details](docs/agents.md)).
- Optional sub-agents and tasks started from a public Git repository, with the
  result as a patch.
- Isolation: the sandbox runner (`compute/sandbox_runner.py`) gives each
  sandbox no network, a read-only root, a non-root user, dropped capabilities
  and resource limits.
- The web server never runs agent code; steps, tokens and time per run are
  hard limits.

### Service status

- Maintenance and compute outages pause sending only; users can still sign in
  and read their chats.
- New public `GET /status` endpoint for monitors.
- A "back in a moment" page during updates.

### Security and privacy

- Server-side sessions that users can review and end.
- Content-Security-Policy without inline scripts or styles.
- Sign-in throttling per address and per account.
- No-history chats are never sent to volunteer workers.
- Deleted chats and metrics are erased after a retention period.
- Request bodies are limited per endpoint.
- PDF text is extracted in a separate process with time and memory limits.

### Chat and API

- Rebuilt interface with search, model picker, reasoning display, attachments,
  voice input, read-aloud and exports.
- Answers keep generating when the browser disconnects.
- Health checks and pages stay fast under load; requests over capacity get 503.
- OpenAI-compatible errors, usage in streams, image content and sampling
  options ([API guide](docs/api.md)).
- The token page moved to `/developer`.

### Administration

- Overview with service status, audit log, error log, sessions per user,
  metrics with CSV export and a database export.
- Model names edited by an administrator survive the model sync.

### Settings

- New optional settings: `BC_SESSION_DAYS`, `BC_DEFAULT_LANGUAGE`,
  `BC_QUEUE_TIMEOUT`, `BC_FIRST_TOKEN_TIMEOUT`, `BC_MAX_NUM_CTX`,
  `BC_WORKER_CLAIM_TIMEOUT`, `BC_DELETED_CHAT_RETENTION_DAYS`,
  `BC_METRICS_RETENTION_DAYS`, `BC_WORKERS`, `BC_INFERENCE_LOCAL`,
  `BC_INFERENCE_FALLBACK_API_KEY`, `BC_AGENTS_RUNNER_URL`,
  `BC_AGENTS_RUNNER_TOKEN_FILE`, `BC_AGENTS_MAX_UPLOAD_MB`,
  `BC_AGENTS_GIT_PROXY` and `BC_SANDBOX_*` ([configuration](docs/configuration.md)).
- Invalid values fall back to their defaults with a warning.

### Removed

- The `/admin-access` sign-in page.
- Flask-WTF and unused helper modules.
- The old per-user quota form.
