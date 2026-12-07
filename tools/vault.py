"""Locks the portal's private files into vault.json and opens them again.

    python3 tools/vault.py seal    private/  -> vault.json
    python3 tools/vault.py open    vault.json -> private/

Password from VAULT_PASSWORD, --password-file, or a prompt.
PBKDF2-SHA256 key, AES-256-CBC (openssl) and HMAC-SHA256, so the page can open it with Web Crypto.
"""
import argparse
import base64
import getpass
import hashlib
import hmac
import json
import os
import secrets
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PRIVATE = ROOT / "private"
VAULT = ROOT / "vault.json"
ITER = 310_000
IMAGES = {".webp": "image/webp", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}


def b64(data):
    return base64.b64encode(data).decode()


def derive(password, salt, iterations):
    key = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations, 64)
    return key[:32], key[32:]


def aes(data, key, iv, decrypt=False):
    cmd = ["openssl", "enc", "-aes-256-cbc", "-K", key.hex(), "-iv", iv.hex()] + (["-d"] if decrypt else [])
    run = subprocess.run(cmd, input=data, capture_output=True)
    if run.returncode:
        raise RuntimeError(run.stderr.decode().strip())
    return run.stdout


def encrypt(plain, password):
    salt, iv = secrets.token_bytes(16), secrets.token_bytes(16)
    enc_key, mac_key = derive(password, salt, ITER)
    ct = aes(plain, enc_key, iv)
    mac = hmac.new(mac_key, iv + ct, hashlib.sha256).digest()
    return {"v": 1, "iter": ITER, "salt": b64(salt), "iv": b64(iv), "ct": b64(ct), "mac": b64(mac)}


def decrypt(vault, password):
    salt, iv, ct = (base64.b64decode(vault[k]) for k in ("salt", "iv", "ct"))
    enc_key, mac_key = derive(password, salt, vault["iter"])
    mac = hmac.new(mac_key, iv + ct, hashlib.sha256).digest()
    if not hmac.compare_digest(mac, base64.b64decode(vault["mac"])):
        raise ValueError("wrong password")
    return aes(ct, enc_key, iv, decrypt=True)


def bundle(folder):
    files = {}
    for path in sorted(folder.rglob("*")):
        if not path.is_file() or path.name.startswith("."):
            continue
        rel = path.relative_to(folder).as_posix()
        mime = IMAGES.get(path.suffix.lower())
        files[rel] = f"data:{mime};base64,{b64(path.read_bytes())}" if mime else path.read_text()
    return files


def unbundle(files, folder):
    for rel, content in files.items():
        path = folder / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if content.startswith("data:") and ";base64," in content:
            path.write_bytes(base64.b64decode(content.split(",", 1)[1]))
        else:
            path.write_text(content)


def seal(password, folder=PRIVATE, vault=VAULT):
    files = bundle(folder)
    if "data/pipeline.json" not in files:
        sys.exit(f"{folder} has no data/pipeline.json; run 'open' first")
    vault.write_text(json.dumps(encrypt(json.dumps({"files": files}).encode(), password)) + "\n")
    return len(files)


def unseal(password, folder=PRIVATE, vault=VAULT):
    files = json.loads(decrypt(json.loads(vault.read_text()), password))["files"]
    unbundle(files, folder)
    return len(files)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["seal", "open"])
    ap.add_argument("--password-file")
    args = ap.parse_args()
    password = os.environ.get("VAULT_PASSWORD") or (
        Path(args.password_file).read_text().strip() if args.password_file else getpass.getpass("Portal password: "))
    n = seal(password) if args.action == "seal" else unseal(password)
    print(f"{args.action}: {n} files")


if __name__ == "__main__":
    main()
