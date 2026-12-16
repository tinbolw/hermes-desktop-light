#!/usr/bin/env python3
"""Sync the fixed-output Nix source to a published stable GitHub release."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
from urllib.request import Request, urlopen

REPO = "tinbolw/hermes-desktop-light"
MANIFEST = Path(__file__).resolve().parents[1] / "release.json"


def version(tag):
    match = re.fullmatch(r"v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", tag)
    if not match:
        raise ValueError(f"Unexpected stable release tag: {tag!r}")
    return tuple(map(int, match.groups()))


def candidate(release):
    if release.get("draft") is not False or release.get("prerelease") is not False:
        raise ValueError("Expected a published stable release")
    tag = release["tag_name"]
    version(tag)
    filename = f"HermesLight-{tag}-linux-x64.AppImage"
    url = f"https://github.com/{REPO}/releases/download/{tag}/{filename}"
    matches = [asset for asset in release["assets"] if asset["name"] == filename]
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one release asset named {filename}")
    asset = matches[0]
    digest = re.fullmatch(r"sha256:([0-9a-f]{64})", asset.get("digest") or "")
    if asset["state"] != "uploaded" or asset["browser_download_url"] != url or not digest:
        raise ValueError(f"Missing or unexpected asset metadata for {filename}")
    sri = "sha256-" + base64.b64encode(bytes.fromhex(digest[1])).decode("ascii")
    return {"tag": tag, "url": url, "hash": sri}


def sync(release, path=MANIFEST):
    new = candidate(release)
    old = json.loads(path.read_text())
    if version(new["tag"]) < version(old["tag"]):
        print(f"Ignoring older release {new['tag']} (already pinned to {old['tag']}).")
        return
    if new["tag"] == old["tag"]:
        if new != old:
            raise ValueError(f"Asset changed under the existing tag {old['tag']}; refusing to repin")
        print(f"Already pinned to {old['tag']}.")
        return
    # Download without sending the API token to GitHub's asset CDN.
    with urlopen(new["url"], timeout=45) as response:
        header = response.read(20)
        if header[:6] != b"\x7fELF\x02\x01" or header[8:11] != b"AI\x02" or header[18:20] != b"\x3e\x00":
            raise ValueError("Expected an x86-64 type-2 AppImage")
        digest = hashlib.sha256(header)
        while chunk := response.read(1024 * 1024):
            digest.update(chunk)
    if "sha256-" + base64.b64encode(digest.digest()).decode("ascii") != new["hash"]:
        raise ValueError("Downloaded AppImage does not match the GitHub release asset digest")
    path.write_text(json.dumps(new, indent=2) + "\n")
    print(f"Updated the AppImage pin to {new['tag']}.")


def fetch_release(tag):
    if tag:
        version(tag)
    endpoint = f"tags/{tag}" if tag else "latest"
    request = Request(f"https://api.github.com/repos/{REPO}/releases/{endpoint}", headers={
        "Authorization": f"Bearer {os.environ['GH_TOKEN']}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "hermes-light-nix-sync",
    })
    with urlopen(request, timeout=30) as response:
        release = json.load(response)
    if tag and release.get("tag_name") != tag:
        raise ValueError(f"GitHub did not return the requested release {tag}")
    return release


if __name__ == "__main__":
    sync(fetch_release(os.environ.get("RELEASE_TAG", "")))
