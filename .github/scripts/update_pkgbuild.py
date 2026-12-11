#!/usr/bin/env python3
import hashlib
import json
import re
import urllib.request
from pathlib import Path

REPO = "Guitarist-Tools/guitarist.tools"
PKGBUILD = Path("PKGBUILD")

def fetch(url):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "guitarist-tools-arch-updater"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()

release = json.loads(fetch(f"https://api.github.com/repos/{REPO}/releases/latest"))
tag = release.get("tag_name", "")
version = tag.removeprefix("v")

if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)*", version):
    raise SystemExit(f"Versão upstream inesperada: {tag!r}")

deb_url = (
    f"https://github.com/{REPO}/releases/download/{tag}/"
    f"Guitarist.Tools_{version}_amd64.deb"
)
license_url = f"https://raw.githubusercontent.com/{REPO}/{tag}/LICENSE"

deb_sha = hashlib.sha256(fetch(deb_url)).hexdigest()
license_sha = hashlib.sha256(fetch(license_url)).hexdigest()

content = PKGBUILD.read_text()
content, version_count = re.subn(
    r"(?m)^pkgver=.*$",
    f"pkgver={version}",
    content,
)
if version_count != 1:
    raise SystemExit("Não foi possível atualizar pkgver com segurança.")

checksums = (
    "sha256sums=(\n"
    f"  '{deb_sha}'\n"
    f"  '{license_sha}'\n"
    ")"
)
content, checksum_count = re.subn(
    r"(?s)sha256sums=\(.*?\)",
    checksums,
    content,
)
if checksum_count != 1:
    raise SystemExit("Não foi possível atualizar sha256sums com segurança.")

PKGBUILD.write_text(content)
print(f"PKGBUILD atualizado para {version}")
print(f"DEB:     {deb_sha}")
print(f"LICENSE: {license_sha}")
