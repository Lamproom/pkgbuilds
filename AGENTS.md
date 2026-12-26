# pkgbuilds

The README is the tour. `update.py` writes every `lamproom*/` folder; change
`apps.toml` and run `./update.py --render`, never a `PKGBUILD`.

- **After an app's release**, `gh workflow run update.yml -R Lamproom/pkgbuilds`
  takes it at once (the schedule would within two hours). `paru -Sy --pkgbuilds
  && paru -S lamproom-<app>-bin` then installs it (`-Sya`, which paru's man
  page gives, doesn't refresh this kind of repo).
- **A recipe change** at an unchanged version needs `pkgrel = "VERSION-2"` in
  that app's table, or nobody who has the package gets it. It lapses by itself
  at the next version.
- **A new app** is a table in `apps.toml`, a README row and a raised
  `[meta] version`, then `./update.py <app>`.
- **A tarball that gains a file** (a man page, a unit) needs its `layout` or
  `package` line here.
- **Icons** come from Lamproom/brand at the commit in `[brand]`; `icons.json`
  holds their checksums. A new commit there needs `./update.py --render` (it
  fetches the marks) and a `pkgrel` bump for apps whose version didn't move.
- An error that a release's files changed means someone replaced an asset
  under a published tag. Find out why before accepting it.
- `tools/build.sh` builds every package in parallel in seconds. `--install`
  also installs them with pacman: for CI's container, not a desktop.
- Every package keeps the `lamproom-` prefix (the AUR has an unrelated
  `switchyard`, and other plain names collide too), so nothing here provides a
  name without the `lamproom-` prefix.
- Turn the hook on once per clone: `git config core.hooksPath .githooks`.

Commits are conventional. Workflow commits are authored by whoever started the
run, never a bot.
