#!/usr/bin/env python3
"""Sign a NucleoOS Cardputer app bundle for sideloading / developer install.

Produces `manifest.sig`: an Ed25519 signature over the app manifest plus the
SHA-256 of every content file, per NucleoOS docs/app-manifest.md:

    /apps/<id>/
      manifest.json
      manifest.sig      <- this file
      www/
      device-icon.txt

Signature text (what gets signed):
    <manifest.json bytes>
    <newline>
    <sha256_hex>  <relative_path>
    ... (one line per content file, sorted by path)

Output format in manifest.sig:
    nucleoos-manifest-sig-v1
    <base64 ed25519 signature>

Usage:
    python3 tools/sign_app.py                 # gen a new keypair in ~/.nucleo/app-signing-key.pem
    python3 tools/sign_app.py --key ~/.nucleo/app-signing-key.pem  --app /path/to/pycard
    python3 tools/sign_app.py --verify        # verify manifest.sig with the public key

The public key is written to ~/.nucleo/app-signing-key.pub.pem.
NucleoOS firmware verifies manifest.sig with a compiled-in key before loading the app.
"""
import argparse
import base64
import hashlib
import json
import os
import sys

try:
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ed25519
    from cryptography.exceptions import InvalidSignature
except ImportError:
    print("error: needs the 'cryptography' package: pip install cryptography", file=sys.stderr)
    sys.exit(1)

KEY_DIR = os.path.expanduser("~/.nucleo")
KEY_PATH = os.path.join(KEY_DIR, "app-signing-key.pem")
PUB_PATH = os.path.join(KEY_DIR, "app-signing-key.pub.pem")
SIG_MAGIC = "nucleoos-manifest-sig-v1"

# Files that are part of the signed content (everything under the app root except
# manifest.sig itself).
CONTENT_EXTS = (".html", ".htm", ".js", ".mjs", ".css", ".json", ".svg", ".txt", ".md", ".py", ".png", ".jpg", ".jpeg", ".gif", ".wasm")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def content_files(app_root):
    """Sorted [(rel_path, abs_path)] of all files under app_root except manifest.sig."""
    out = []
    for dirpath, dirnames, filenames in os.walk(app_root):
        dirnames.sort()
        for name in sorted(filenames):
            full = os.path.join(dirpath, name)
            if os.path.islink(full):
                continue
            rel = os.path.relpath(full, app_root).replace(os.sep, "/")
            if rel == "manifest.sig":
                continue
            out.append((rel, full))
    out.sort(key=lambda t: t[0].encode())
    return out


def build_sign_text(app_root):
    """The exact bytes that get Ed25519-signed."""
    manifest_path = os.path.join(app_root, "manifest.json")
    with open(manifest_path, "rb") as f:
        manifest_bytes = f.read()
    parts = [manifest_bytes, b"\n"]
    for rel, full in content_files(app_root):
        digest = sha256_file(full)
        parts.append(f"{digest}  {rel}\n".encode("utf-8"))
    return b"".join(parts)


def load_or_create_key():
    if os.path.isfile(KEY_PATH):
        with open(KEY_PATH, "rb") as f:
            return serialization.load_pem_private_key(f.read(), password=None)
    # Generate a new keypair (developer key; NOT the store key).
    os.makedirs(KEY_DIR, exist_ok=True)
    priv = ed25519.Ed25519PrivateKey.generate()
    pem = priv.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    fd = os.open(KEY_PATH, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(pem)
    pub = priv.public_key()
    pub_pem = pub.public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    with open(PUB_PATH, "wb") as f:
        f.write(pub_pem)
    print(f"generated new app-signing keypair:")
    print(f"  private: {KEY_PATH}   (back it up; never commit it)")
    print(f"  public:  {PUB_PATH}")
    return priv


def load_private_key(path):
    with open(path, "rb") as f:
        return serialization.load_pem_private_key(f.read(), password=None)


def load_public_key(path):
    with open(path, "rb") as f:
        return serialization.load_pem_public_key(f.read())


def cmd_sign(args):
    app_root = os.path.abspath(args.app)
    if not os.path.isfile(os.path.join(app_root, "manifest.json")):
        print(f"error: {app_root}/manifest.json not found", file=sys.stderr)
        sys.exit(1)

    if args.key:
        priv = load_private_key(args.key)
    else:
        priv = load_or_create_key()

    sign_text = build_sign_text(app_root)
    sig = priv.sign(sign_text)
    sig_b64 = base64.b64encode(sig).decode("ascii")

    out_path = os.path.join(app_root, "manifest.sig")
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(SIG_MAGIC + "\n")
        f.write(sig_b64 + "\n")
    print(f"signed {app_root} -> manifest.sig  (Ed25519, over {len(sign_text)} bytes)")


def cmd_verify(args):
    app_root = os.path.abspath(args.app)
    sig_path = os.path.join(app_root, "manifest.sig")
    if not os.path.isfile(sig_path):
        print(f"error: {sig_path} not found", file=sys.stderr)
        sys.exit(1)

    with open(sig_path, encoding="utf-8") as f:
        lines = f.read().rstrip("\n").split("\n")
    if not lines or lines[0] != SIG_MAGIC or len(lines) != 2:
        print("error: malformed manifest.sig", file=sys.stderr)
        sys.exit(1)
    sig_b64 = lines[1]

    pub_path = args.pub or PUB_PATH
    if not os.path.isfile(pub_path):
        print(f"error: public key not found at {pub_path}", file=sys.stderr)
        sys.exit(1)
    pub = load_public_key(pub_path)

    sign_text = build_sign_text(app_root)
    try:
        pub.verify(base64.b64decode(sig_b64), sign_text)
        print(f"verify OK: {app_root}/manifest.sig is valid (Ed25519)")
    except InvalidSignature:
        print("verify FAILED: bad signature", file=sys.stderr)
        sys.exit(1)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sign", help="generate manifest.sig")
    s.add_argument("--app", default=".", help="app bundle root (default: .)")
    s.add_argument("--key", help="private key PEM (default: ~/.nucleo/app-signing-key.pem, generated if missing)")
    v = sub.add_parser("verify", help="verify manifest.sig")
    v.add_argument("--app", default=".", help="app bundle root (default: .)")
    v.add_argument("--pub", help="public key PEM (default: ~/.nucleo/app-signing-key.pub.pem)")
    args = p.parse_args()
    {"sign": cmd_sign, "verify": cmd_verify}[args.cmd](args)


if __name__ == "__main__":
    main()
