#!/usr/bin/env python3
"""Install only the pinned verified Terraform binary into this checkout's .tools."""

import hashlib
import io
import platform
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = "1.17.3"
HASHES = {
    ("Darwin", "arm64"): (
        "darwin_arm64",
        "1ec818694f4905a016f34daf131ea6e8a058d1c8fb031eca3b63a19d1f22d184",
    ),
    ("Linux", "x86_64"): (
        "linux_amd64",
        "c020da3e2b9e6ab1484119034bfe4233aa2b1669fc10e2455edded020ccd0510",
    ),
}


def install():
    target_platform, expected = HASHES[(platform.system(), platform.machine())]
    directory = ROOT / ".tools"
    if directory.is_symlink():
        raise RuntimeError("refusing symlink tool directory")
    directory.mkdir(mode=0o700, exist_ok=True)
    base = f"https://releases.hashicorp.com/terraform/{VERSION}/"
    filename = f"terraform_{VERSION}_{target_platform}.zip"
    with urllib.request.urlopen(base + f"terraform_{VERSION}_SHA256SUMS", timeout=30) as response:
        official = response.read(100_000).decode()
    if f"{expected}  {filename}" not in official:
        raise RuntimeError("official checksum does not match the pinned value")
    with urllib.request.urlopen(base + filename, timeout=60) as response:
        data = response.read(100_000_001)
    if len(data) > 100_000_000 or hashlib.sha256(data).hexdigest() != expected:
        raise RuntimeError("Terraform download hash or size mismatch")
    target = directory / "terraform"
    if target.is_symlink():
        raise RuntimeError("refusing symlink executable")
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        binary = archive.read("terraform")
    if target.exists() and target.read_bytes() != binary:
        raise RuntimeError("existing tool differs; inspect before replacing it")
    if not target.exists():
        with target.open("xb") as stream:
            stream.write(binary)
        target.chmod(0o700)
    print(f"Terraform {VERSION} {target_platform}: official and pinned SHA-256 verified")


if __name__ == "__main__":
    install()
