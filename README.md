<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Lamproom/brand/main/headers/lamproom-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/Lamproom/brand/main/headers/lamproom-light.png">
    <img alt="Lamproom" src="https://raw.githubusercontent.com/Lamproom/brand/main/headers/lamproom-dark.png" width="100%">
  </picture>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Arch-x86__64-88c0d0" alt="Arch Linux: x86_64">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-b48ead" alt="MIT license"></a>
</p>

Arch packages for every [Lamproom](https://github.com/Lamproom) app. [paru](https://github.com/Morganamilo/paru) reads this repo directly and installs and upgrades every package from it alongside the rest of your system.

## Install

Add the repo to the config paru reads. That's `~/.config/paru/paru.conf` if you have one, `/etc/paru.conf` if you don't:

```ini
[lamproom]
Url = https://github.com/Lamproom/pkgbuilds
```

Then fetch it and install the whole suite, or only the apps you want:

```sh
paru -Sy --pkgbuilds          # shows you the PKGBUILDs, once
paru -S lamproom              # all twenty
paru -S lamproom-tannoy-bin   # or one
```

Each package also installs its app's mark from [Lamproom/brand](https://github.com/Lamproom/brand) as the icon `lamproom-<app>` (`/usr/share/icons/hicolor/scalable/apps/`), so launchers and menus can show it.

`paru -Syu` upgrades them with everything else from then on. It shows you what changed in this repo first and asks; a `SkipReview` line under the `Url` turns that off.

Without paru (yay can't read a repo like this one), build a package by hand. `git pull` and build again to upgrade:

```sh
git clone https://github.com/Lamproom/pkgbuilds lamproom && cd lamproom/lamproom-tannoy-bin
makepkg -si
```

The packages hold the `x86_64` binaries published with each app's release (built locally in Ubuntu 24.04 Docker), checked against that release's `SHA256SUMS`. On `aarch64` Linux or macOS, build an app from source; see its own README.

## Packages

| Package | Command | Start it |
|---|---|---|
| [`lamproom-concourse-bin`](https://github.com/Lamproom/concourse) | `concourse` | `systemctl --user enable --now concourse` |
| [`lamproom-coupler-bin`](https://github.com/Lamproom/coupler) | `coupler` | `systemctl --user enable --now coupler` |
| [`lamproom-credential-broker-bin`](https://github.com/Lamproom/credential-broker) | `broker` | Needs [setting up](https://github.com/Lamproom/credential-broker#readme) first |
| [`lamproom-daypress-bin`](https://github.com/Lamproom/daypress) | `daypress` | `systemctl --user enable --now daypress` |
| [`lamproom-depot-bin`](https://github.com/Lamproom/depot) | `lamproom` | `lamproom doctor` |
| [`lamproom-freight-bin`](https://github.com/Lamproom/freight) | `freight` | `systemctl --user enable --now freight` |
| [`lamproom-gantry-bin`](https://github.com/Lamproom/gantry) | `gantry` | `systemctl --user enable --now gantry` |
| [`lamproom-layover-bin`](https://github.com/Lamproom/layover) | `layover` | `systemctl --user enable --now layover` |
| [`lamproom-lineside-bin`](https://github.com/Lamproom/lineside) | `lineside` | `systemctl --user enable --now lineside` |
| [`lamproom-logbook-bin`](https://github.com/Lamproom/logbook) | `logbook` | `logbook setup --systemd` |
| [`lamproom-points-bin`](https://github.com/Lamproom/points) | `points` | `systemctl --user enable --now points` |
| [`lamproom-roadbed-bin`](https://github.com/Lamproom/roadbed) | `roadbed` | Pick Roadbed at login (or run `roadbed-session` from a TTY) |
| [`lamproom-roundhouse-bin`](https://github.com/Lamproom/roundhouse) | `rh` | Its bar module starts it |
| [`lamproom-switchyard-bin`](https://github.com/Lamproom/switchyard) | `yard` | `yard setup` |
| [`lamproom-tablet-bin`](https://github.com/Lamproom/tablet) | `tablet` | Its bar module starts it |
| [`lamproom-tannoy-bin`](https://github.com/Lamproom/tannoy) | `tannoy` | Its bar module starts it |
| [`lamproom-telegraph-bin`](https://github.com/Lamproom/telegraph) | `telegraph` | [Stop your other notification daemon](https://github.com/Lamproom/telegraph#install), then `systemctl --user enable --now telegraph` |
| [`lamproom-tender-bin`](https://github.com/Lamproom/tender) | `tender` | Its bar module starts it |
| [`lamproom-timetable-bin`](https://github.com/Lamproom/timetable) | `timetable` | `systemctl --user enable --now timetable` |
| [`lamproom-waybill-bin`](https://github.com/Lamproom/waybill) | `waybill` | `waybill-board` |

Gantry discovers installed apps automatically (each app's README also has a waybar module if you use waybar). `lamproom` is an empty package that depends on all of them.

Installed an app by hand before? Delete its old copy from `~/.local/bin` (and any unit you copied to `~/.config/systemd/user`), or that one keeps running.

## How it stays current

`apps.toml` is the recipe, `versions.json` the version and checksum each package is at, and `update.py` writes every `PKGBUILD` and `.SRCINFO` from the two. Each app's local release script runs `./update.py <app>`, verifies the package with `tools/build.sh <pkg>`, commits, and pushes.

## License

[MIT](LICENSE)
