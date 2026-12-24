#!/usr/bin/env python3
import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

REPO = "Guitarist-Tools/guitarist.tools"
PKGBUILD = Path("PKGBUILD")
RETRIES = 3


def fetch(url):
    headers = {"User-Agent": "guitarist-tools-arch-updater"}
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        headers["Authorization"] = f"Bearer {token}"
        headers["Accept"] = "application/vnd.github+json"

    last_error = None
    for attempt in range(1, RETRIES + 1):
        request = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.read()
        except (urllib.error.URLError, TimeoutError) as error:
            last_error = error
            if attempt < RETRIES:
                wait = 10 * attempt
                print(f"Tentativa {attempt} falhou ({error}); aguardando {wait}s...")
                time.sleep(wait)
    raise SystemExit(f"Falha ao buscar {url} após {RETRIES} tentativas: {last_error}")


release = json.loads(fetch(f"https://api.github.com/repos/{REPO}/releases/latest"))
tag = release.get("tag_name", "")
version = tag.removeprefix("v")

if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)*", version):
    raise SystemExit(f"Versão upstream inesperada: {tag!r}")

content = PKGBUILD.read_text()
current = re.search(r"(?m)^pkgver=(.*)$", content)
if current and current.group(1).strip() == version:
    print(f"PKGBUILD já está na versão {version}; nada a fazer.")
    raise SystemExit(0)

deb_url = (
    f"https://github.com/{REPO}/releases/download/{tag}/"
    f"Guitarist.Tools_{version}_amd64.deb"
)
license_url = f"https://raw.githubusercontent.com/{REPO}/{tag}/LICENSE"

deb_sha = hashlib.sha256(fetch(deb_url)).hexdigest()
license_sha = hashlib.sha256(fetch(license_url)).hexdigest()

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
