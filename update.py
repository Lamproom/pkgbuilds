#!/usr/bin/env python3
"""Writes one folder per package from apps.toml and each app's releases.

    update.py            take every app's latest release, rewrite the packages
    update.py tannoy     the same for one app
    update.py --render   rewrite the packages at the versions already here
    update.py --check    exit 1 when the packages differ from the recipe

versions.json holds the version and checksums each package is at. The
checksums are the release's own SHA256SUMS. icons.json holds the checksum of
each app's mark at the brand commit apps.toml names; a new commit there
fetches them again. GH_TOKEN or GITHUB_TOKEN, when set, raises GitHub's rate
limit.
"""

import hashlib
import json
import os
import re
import shutil
import sys
import tomllib
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ORG = "https://github.com/Lamproom"
VERSIONS = ROOT / "versions.json"
ICONS = ROOT / "icons.json"
BRAND = "https://raw.githubusercontent.com/Lamproom/brand/{commit}/marks/{app}/mark.svg"
ASSETS = {
    "x86_64": "{app}-x86_64-unknown-linux-gnu.tar.gz",
}
MAINTAINER = "# Maintainer: Nathaniel Inman\n# Written by update.py from apps.toml; edits here are overwritten.\n"
TAB = "\t"


def get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "lamproom-pkgbuilds"})
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def asset(app: str, recipe: dict, arch: str, version: str) -> str:
    return recipe.get("assets", ASSETS)[arch].format(app=app, version=version)


def latest(app: str, recipe: dict) -> dict:
    """The latest release's version and the checksum of each tarball."""
    tag = json.loads(get(f"https://api.github.com/repos/Lamproom/{app}/releases/latest"))["tag_name"]
    version = tag.removeprefix("v")
    if not re.fullmatch(r"[0-9]+(\.[0-9]+)*", version):
        raise ValueError(f"{app}: {tag} is not a version pacman takes")
    sums = {}
    for line in get(f"{ORG}/{app}/releases/download/{tag}/SHA256SUMS").decode().splitlines():
        digest, name = line.split(maxsplit=1)
        sums[name.strip().lstrip("*").removeprefix("./")] = digest
    out = {"version": version}
    for arch in ASSETS:
        name = asset(app, recipe, arch, version)
        if not re.fullmatch(r"[0-9a-f]{64}", sums.get(name, "")):
            raise ValueError(f"{app} {tag}: SHA256SUMS has no {name}")
        out[arch] = sums[name]
    return out


def icon_sums(apps: list[str], commit: str, fetch: bool) -> dict[str, str]:
    """Each app's mark's checksum at the brand commit, fetched when icons.json
    is for another commit or lacks the app and `fetch` allows it."""
    have = json.loads(ICONS.read_text()) if ICONS.exists() else {}
    sums = have.get("sums", {}) if have.get("commit") == commit else {}
    missing = [a for a in apps if a not in sums]
    if missing and not fetch:
        raise ValueError(f"icons.json has no mark for {', '.join(missing)} at {commit}; run ./update.py --render")
    with ThreadPoolExecutor(8) as pool:
        got = dict(zip(missing, pool.map(lambda a: hashlib.sha256(get(BRAND.format(commit=commit, app=a))).hexdigest(), missing)))
    return {a: (sums | got)[a] for a in sorted(apps)}


def release_number(recipe: dict, version: str) -> str:
    at, _, n = recipe.get("pkgrel", "").rpartition("-")
    return n if at == version else "1"


def array(name: str, values: list[str]) -> str:
    quoted = ["'" + v.replace("'", "'\\''") + "'" for v in values]
    if len(values) < 2 or len(" ".join(quoted)) < 80:
        return f"{name}=({' '.join(quoted)})\n"
    return f"{name}=(\n" + "".join(f"  {q}\n" for q in quoted) + ")\n"


def package_lines(app: str, recipe: dict) -> list[str]:
    layout = recipe.get("layout", [])
    out = []
    if "dirs" in recipe:
        out.append("cd " + recipe["dirs"]["x86_64"].format(version="$pkgver"))
    out.append(f'install -Dm755 {" ".join(recipe["bins"])} -t "$pkgdir/usr/bin/"')
    if "man" in layout:
        out.append(f'install -Dm644 man/{app}.1 -t "$pkgdir/usr/share/man/man1/"')
    if "completions" in layout:
        out += [
            f'install -Dm644 completions/{app}.bash "$pkgdir/usr/share/bash-completion/completions/{app}"',
            f'install -Dm644 completions/_{app} -t "$pkgdir/usr/share/zsh/site-functions/"',
            f'install -Dm644 completions/{app}.fish -t "$pkgdir/usr/share/fish/vendor_completions.d/"',
        ]
    if "systemd" in layout:
        out.append(f'install -Dm644 systemd/{app}.service -t "$pkgdir/usr/lib/systemd/user/"')
    if "examples" in layout:
        out.append('install -Dm644 examples/* -t "$pkgdir/usr/share/doc/$pkgname/examples/"')
    out += recipe.get("package", [])
    # The mark, so launchers and the bar find `lamproom-<app>` in the theme.
    out.append(f'install -Dm644 "$srcdir/lamproom-{app}.svg" "$pkgdir/usr/share/icons/hicolor/scalable/apps/lamproom-{app}.svg"')
    out += [
        'install -Dm644 LICENSE -t "$pkgdir/usr/share/licenses/$pkgname/"',
        'install -Dm644 README.md -t "$pkgdir/usr/share/doc/$pkgname/"',
    ]
    return out


def render_app(app: str, recipe: dict, at: dict, common: list[str], brand: str, icon: str) -> dict[str, str]:
    name, version = f"lamproom-{app}-bin", at["version"]
    rel = release_number(recipe, version)
    url = f"{ORG}/{app}"
    depends = recipe.get("depends_all") or common + recipe.get("depends", [])
    optdepends = recipe.get("optdepends", [])
    provided = f"lamproom-{app}"
    lic = recipe.get("license", "MIT")

    build = f"""{MAINTAINER}
pkgname={name}
pkgver={version}
pkgrel={rel}
pkgdesc="{recipe['desc']}"
arch=('x86_64')
url="{url}"
license=('{lic}')
{array('depends', depends)}{array('optdepends', optdepends)}provides=("{provided}=$pkgver")
conflicts=('{provided}')
options=('!strip' '!debug')
"""
    info = [f"pkgbase = {name}", f"{TAB}pkgdesc = {recipe['desc']}", f"{TAB}pkgver = {version}", f"{TAB}pkgrel = {rel}",
            f"{TAB}url = {url}", f"{TAB}arch = x86_64", f"{TAB}license = {lic}"]
    info += [f"{TAB}depends = {d}" for d in depends]
    info += [f"{TAB}optdepends = {d}" for d in optdepends]
    info += [f"{TAB}provides = {provided}={version}", f"{TAB}conflicts = {provided}",
             f"{TAB}options = !strip", f"{TAB}options = !debug"]
    mark = f"lamproom-{app}.svg::" + BRAND.format(commit=brand, app=app)
    build += f'source=("{mark}")\n'
    sums = f"sha256sums=('{icon}')\n"
    info += [f"{TAB}source = {mark}", f"{TAB}sha256sums = {icon}"]
    for arch in ASSETS:
        # The asset's name is the same in every release, so the download
        # carries the version or makepkg would reuse the last one's.
        local = f"{app}-{{v}}-{arch}.tar.gz"
        remote = f"{url}/releases/download/v{{v}}/" + asset(app, recipe, arch, "{v}")
        build += f'source_{arch}=("{(local + "::" + remote).replace("{v}", "$pkgver").replace(url, "$url")}")\n'
        sums += f"sha256sums_{arch}=('{at[arch]}')\n"
        info += [f"{TAB}source_{arch} = " + f"{local}::{remote}".replace("{v}", version),
                 f"{TAB}sha256sums_{arch} = {at[arch]}"]
    build += sums + "\npackage() {\n"
    # ${pkgver}: an underscore after it would join the name.
    lines = [line.replace("$pkgver_", "${pkgver}_") for line in package_lines(app, recipe)]
    build += "".join(f"  {line}\n" for line in lines) + "}\n"
    return {f"{name}/PKGBUILD": build.replace("$pkgver_", "${pkgver}_"),
            f"{name}/.SRCINFO": "\n".join(info) + f"\n\npkgname = {name}\n"}


def render_meta(meta: dict, apps: list[str]) -> dict[str, str]:
    desc = "Every Lamproom app: the lamps in a waybar and the drawers behind them"
    version, depends = meta["version"], [f"lamproom-{a}" for a in apps]
    rel = release_number(meta, version)
    build = f"""{MAINTAINER}
pkgname=lamproom
pkgver={version}
pkgrel={rel}
pkgdesc="{desc}"
arch=('any')
url="{ORG}"
license=('MIT')
{array('depends', depends)}"""
    info = [f"pkgbase = lamproom", f"{TAB}pkgdesc = {desc}", f"{TAB}pkgver = {version}", f"{TAB}pkgrel = {rel}",
            f"{TAB}url = {ORG}", f"{TAB}arch = any", f"{TAB}license = MIT"]
    info += [f"{TAB}depends = {d}" for d in depends]
    return {"lamproom/PKGBUILD": build, "lamproom/.SRCINFO": "\n".join(info) + "\n\npkgname = lamproom\n"}


def main(args: list[str]) -> int:
    recipes = tomllib.loads((ROOT / "apps.toml").read_text(encoding="utf-8"))
    common, meta, brand = recipes.pop("common"), recipes.pop("meta"), recipes.pop("brand")["commit"]
    flags, names = {a for a in args if a.startswith("-")}, [a for a in args if not a.startswith("-")]
    if flags - {"--render", "--check"} or (flags and names) or set(names) - set(recipes):
        print(__doc__, file=sys.stderr)
        return 2
    versions = json.loads(VERSIONS.read_text()) if VERSIONS.exists() else {}

    if not flags:
        failed = False
        with ThreadPoolExecutor(8) as pool:
            jobs = {a: pool.submit(latest, a, recipes[a]) for a in names or recipes}
        for app, job in jobs.items():
            try:
                new = job.result()
            except (OSError, ValueError, KeyError) as e:
                print(f"error: {app}: {e}", file=sys.stderr)
                failed = True
                continue
            was = versions.get(app, {})
            if was and was != new and was["version"] == new["version"]:
                print(f"error: {app} {new['version']}: the release's files changed after it was packaged. If that "
                      "was you, delete it from versions.json and run this again", file=sys.stderr)
                failed = True
                continue
            if was != new:
                print(f"{app} {was.get('version', 'new')} -> {new['version']}")
            versions[app] = new
        # One app's bad release must not hold up the others', but say so.
        if failed and set(recipes) - set(versions):
            return 1

    try:
        icons = icon_sums(list(recipes), brand, "--check" not in flags)
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    files = {"icons.json": json.dumps({"commit": brand, "sums": icons}, indent=2) + "\n"}
    files["versions.json"] = json.dumps(
        {a: {k: versions[a][k] for k in ("version", *ASSETS)} for a in sorted(recipes)},
        indent=2,
    ) + "\n"
    for app in recipes:
        files |= render_app(app, recipes[app], versions[app], common, brand, icons[app])
    files |= render_meta(meta, list(recipes))
    stale = sorted({p.parent.name for p in ROOT.glob("lamproom*/PKGBUILD")} - {f.split("/")[0] for f in files})

    if "--check" in flags:
        wrong = [f for f, text in files.items() if not (ROOT / f).exists() or (ROOT / f).read_text() != text]
        for f in wrong + stale:
            print(f"error: {f} is not what apps.toml makes; run ./update.py --render", file=sys.stderr)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        missing = [a for a in recipes if f"`lamproom-{a}-bin`" not in readme]
        for a in missing:
            print(f"error: README.md does not list lamproom-{a}-bin", file=sys.stderr)
        return 1 if wrong or stale or missing else 0
    for d in stale:
        shutil.rmtree(ROOT / d)
    for f, text in files.items():
        (ROOT / f).parent.mkdir(exist_ok=True)
        (ROOT / f).write_text(text)
    return 1 if not flags and failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
