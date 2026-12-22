<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Lamproom/brand/main/headers/lamproom-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/Lamproom/brand/main/headers/lamproom-light.png">
    <img alt="Lamproom" src="https://raw.githubusercontent.com/Lamproom/brand/main/headers/lamproom-dark.png" width="100%">
  </picture>
</p>

<p align="center">
  <a href="https://github.com/Lamproom/pkgbuilds/actions/workflows/ci.yml"><img src="https://github.com/Lamproom/pkgbuilds/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/Arch-x86__64%20%C2%B7%20aarch64-88c0d0" alt="Arch Linux: x86_64 and aarch64">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-b48ead" alt="MIT license"></a>
</p>

Arch packages for every [Lamproom](https://github.com/Lamproom) app. New AUR accounts are closed, so for now they live here, and [paru](https://github.com/Morganamilo/paru) installs and upgrades from this repo the way it does from the AUR. When signups open, these same folders go to the AUR.

## Install

Add the repo to the config paru reads. That's `~/.config/paru/paru.conf` if you have one, `/etc/paru.conf` if you don't:

```ini
[lamproom]
Url = https://github.com/Lamproom/pkgbuilds
```

Then fetch it and install the whole suite, or only the apps you want:

```sh
paru -Sy --pkgbuilds          # shows you the PKGBUILDs, once
paru -S lamproom              # all eighteen
paru -S lamproom-tannoy-bin   # or one
```

`paru -Syu` upgrades them with everything else from then on. It shows you what changed in this repo first and asks; a `SkipReview` line under the `Url` turns that off.

Without paru (yay can't read a repo like this one), build a package by hand. `git pull` and build again to upgrade:

```sh
git clone https://github.com/Lamproom/pkgbuilds lamproom && cd lamproom/lamproom-tannoy-bin
makepkg -si
```

The packages hold the binaries GitHub Actions built for each app's release, checked against that release's `SHA256SUMS`. To build an app from source, see its own README.

## Packages

| Package | Command | Start it |
|---|---|---|
| [`lamproom-concourse-bin`](https://github.com/Lamproom/concourse) | `concourse` | `systemctl --user enable --now concourse` |
| [`lamproom-coupler-bin`](https://github.com/Lamproom/coupler) | `coupler` | `systemctl --user enable --now coupler` |
| [`lamproom-credential-broker-bin`](https://github.com/Lamproom/credential-broker) | `broker` | Needs [setting up](https://github.com/Lamproom/credential-broker#readme) first |
| [`lamproom-daypress-bin`](https://github.com/Lamproom/daypress) | `daypress` | `daypress apply` |
| [`lamproom-depot-bin`](https://github.com/Lamproom/depot) | `lamproom` | `lamproom doctor` |
| [`lamproom-gantry-bin`](https://github.com/Lamproom/gantry) | `gantry` | `systemctl --user enable --now gantry` |
| [`lamproom-layover-bin`](https://github.com/Lamproom/layover) | `layover` | `systemctl --user enable --now layover` |
| [`lamproom-lineside-bin`](https://github.com/Lamproom/lineside) | `lineside` | `systemctl --user enable --now lineside` |
| [`lamproom-logbook-bin`](https://github.com/Lamproom/logbook) | `logbook` | `logbook setup --systemd` |
| [`lamproom-points-bin`](https://github.com/Lamproom/points) | `points` | `systemctl --user enable --now points` |
| [`lamproom-roundhouse-bin`](https://github.com/Lamproom/roundhouse) | `rh` | Its bar module starts it |
| [`lamproom-switchyard-bin`](https://github.com/Lamproom/switchyard) | `yard` | `yard setup` |
| [`lamproom-tablet-bin`](https://github.com/Lamproom/tablet) | `tablet` | Its bar module starts it |
| [`lamproom-tannoy-bin`](https://github.com/Lamproom/tannoy) | `tannoy` | Its bar module starts it |
| [`lamproom-telegraph-bin`](https://github.com/Lamproom/telegraph) | `telegraph` | [Stop your other notification daemon](https://github.com/Lamproom/telegraph#install), then `systemctl --user enable --now telegraph` |
| [`lamproom-tender-bin`](https://github.com/Lamproom/tender) | `tender` | Its bar module starts it |
| [`lamproom-timetable-bin`](https://github.com/Lamproom/timetable) | `timetable` | Its bar module starts it |
| [`lamproom-waybill-bin`](https://github.com/Lamproom/waybill) | `waybill` | `waybill-board` |

Each app's README has the waybar module to add. `lamproom` is an empty package that depends on all of them.

Installed an app by hand before? Delete its old copy from `~/.local/bin` (and any unit you copied to `~/.config/systemd/user`), or that one keeps running.

## How it stays current

`apps.toml` is the recipe, `versions.json` the version and checksums each package is at, and `update.py` writes every `PKGBUILD` and `.SRCINFO` from the two. A workflow looks for new releases every two hours. It builds and installs all the packages on a clean Arch before it pushes the change.

## License

[MIT](LICENSE)
