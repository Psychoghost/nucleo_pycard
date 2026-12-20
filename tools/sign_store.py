#!/usr/bin/env python3
"""Sign a NucleoOS Cardputer store package (web channel).

Produces `package.sig` per docs/format.md:

    nucleoos-cardputer-pkg-v1
    <id>
    <version_code>
    <kind>
    <sha256> <size> <path>        one line per file, paths in ascending byte order
    --
    key <key id>
    sig <base64 DER ECDSA P-256 signature>

The signature covers everything before the `--` line. Keys are ECDSA P-256
stored in ~/.nucleo/cardputer-store-signing-key.pem (private) and
~/.nucleo/cardputer-store-signing-key.pub.pem (public).

This is the store-level signature the firmware checks when installing from the
store. The real store key is the maintainer's offline key — here we generate a
developer key so you can produce a valid package.sig for testing/sideloading.
To publish to the real store, the maintainer signs with their key and adds the
app to public/<channel>/index.txt + index.sig.

Usage:
    python3 tools/sign_store.py              # gen keypair + sign package
    python3 tools/sign_store.py --verify     # verify package.sig
"""
import argparse
import base64
import hashlib
import json
import os
import sys

try:
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.exceptions import InvalidSignature
except ImportError:
    print("error: needs the 'cryptography' package: pip install cryptography", file=sys.stderr)
    sys.exit(1)

KEY_DIR = os.path.expanduser("~/.nucleo")
KEY_PATH = os.path.join(KEY_DIR, "cardputer-store-signing-key.pem")
PUB_PATH = os.path.join(KEY_DIR, "cardputer-store-signing-key.pub.pem")
PKG_MAGIC = "nucleoos-cardputer-pkg-v1"

# A package root = the app bundle (files/ content). Everything under it is
# listed and signed, except package.sig itself.
MAX_FILES = 64
MAX_FILE = 4 * 1024 * 1024


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def package_files(pkg_root):
    """Sorted [(rel_path, abs_path)] of all files under pkg_root except package.sig."""
    out = []
    for dirpath, dirnames, filenames in os.walk(pkg_root):
        dirnames.sort()
        for name in sorted(filenames):
            full = os.path.join(dirpath, name)
            if os.path.islink(full):
                continue
            rel = os.path.relpath(full, pkg_root).replace(os.sep, "/")
            if rel == "package.sig":
                continue
            out.append((rel, full))
    out.sort(key=lambda t: t[0].encode())
    if len(out) > MAX_FILES:
        print(f"error: {len(out)} files over limit {MAX_FILES}", file=sys.stderr)
        sys.exit(1)
    for rel, full in out:
        size = os.path.getsize(full)
        if size > MAX_FILE:
            print(f"error: {rel} is {size} bytes, over {MAX_FILE}", file=sys.stderr)
            sys.exit(1)
    return out


def package_text(m, files):
    """The exact signed text (docs/format.md)."""
    lines = [PKG_MAGIC, m["id"], str(m["version_code"]), m["kind"]]
    lines += [f"{sha256_file(full)} {os.path.getsize(full)} {rel}" for rel, full in files]
    return "\n".join(lines) + "\n"


def key_id(pub):
    der = pub.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    return hashlib.sha256(der).hexdigest()[:16]


def sign_text(priv, text):
    sig = priv.sign(text.encode("utf-8"), ec.ECDSA(hashes.SHA256()))
    return f"key {key_id(priv.public_key())}\nsig {base64.b64encode(sig).decode()}\n"


def load_or_create_key():
    if os.path.isfile(KEY_PATH):
        with open(KEY_PATH, "rb") as f:
            return serialization.load_pem_private_key(f.read(), password=None)
    os.makedirs(KEY_DIR, exist_ok=True)
    priv = ec.generate_private_key(ec.SECP256R1())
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
    print(f"generated new store-signing keypair:")
    print(f"  private: {KEY_PATH}   (back it up; never commit it)")
    print(f"  public:  {PUB_PATH}   key id {key_id(pub)}")
    return priv


def load_private_key(path):
    with open(path, "rb") as f:
        return serialization.load_pem_private_key(f.read(), password=None)


def load_public_key(path):
    with open(path, "rb") as f:
        return serialization.load_pem_public_key(f.read())


def cmd_sign(args):
    pkg_root = os.path.abspath(args.package)
    store_manifest = os.path.join(os.path.dirname(pkg_root), "manifest.json")
    if not os.path.isfile(store_manifest):
        print(f"error: store manifest not found at {store_manifest}", file=sys.stderr)
        sys.exit(1)
    with open(store_manifest, encoding="utf-8") as f:
        m = json.load(f)

    if args.key:
        priv = load_private_key(args.key)
    else:
        priv = load_or_create_key()

    files = package_files(pkg_root)
    text = package_text(m, files)
    sig_block = sign_text(priv, text)

    out_path = os.path.join(pkg_root, "package.sig")
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text + "--\n" + sig_block)
    print(f"signed {pkg_root} -> package.sig  (ECDSA P-256, {len(files)} files)")


def cmd_verify(args):
    pkg_root = os.path.abspath(args.package)
    sig_path = os.path.join(pkg_root, "package.sig")
    if not os.path.isfile(sig_path):
        print(f"error: {sig_path} not found", file=sys.stderr)
        sys.exit(1)
    store_manifest = os.path.join(os.path.dirname(pkg_root), "manifest.json")
    with open(store_manifest, encoding="utf-8") as f:
        m = json.load(f)

    with open(sig_path, encoding="utf-8") as f:
        content = f.read()
    if not content.startswith(PKG_MAGIC + "\n"):
        print("error: wrong magic in package.sig", file=sys.stderr)
        sys.exit(1)
    body, sep, block = content.partition("--\n")
    if not sep:
        print("error: missing -- separator in package.sig", file=sys.stderr)
        sys.exit(1)

    pub_path = args.pub or PUB_PATH
    if not os.path.isfile(pub_path):
        print(f"error: public key not found at {pub_path}", file=sys.stderr)
        sys.exit(1)
    pub = load_public_key(pub_path)

    import re
    m2 = re.fullmatch(r"key ([0-9a-f]{16})\nsig ([A-Za-z0-9+/=]+)\n", block)
    if not m2:
        print("error: malformed signature block", file=sys.stderr)
        sys.exit(1)
    kid, b64 = m2.groups()

    der = pub.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    if hashlib.sha256(der).hexdigest()[:16] != kid:
        print("error: signature key id does not match public key", file=sys.stderr)
        sys.exit(1)

    files = package_files(pkg_root)
    expected = package_text(m, files)
    try:
        pub.verify(base64.b64decode(b64), body.encode("utf-8"), ec.ECDSA(hashes.SHA256()))
    except InvalidSignature:
        print("verify FAILED: bad ECDSA signature", file=sys.stderr)
        sys.exit(1)
    if body != expected:
        print("verify FAILED: package contents differ from signed text", file=sys.stderr)
        sys.exit(1)
    print(f"verify OK: {pkg_root}/package.sig is valid (ECDSA P-256, key {kid})")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sign", help="generate package.sig for a store package")
    s.add_argument("--package", default="store/apps/web/pycard/files",
                   help="package root = app bundle (default: store/apps/web/pycard/files)")
    s.add_argument("--key", help="private key PEM (default: ~/.nucleo/cardputer-store-signing-key.pem)")
    v = sub.add_parser("verify", help="verify package.sig")
    v.add_argument("--package", default="store/apps/web/pycard/files")
    v.add_argument("--pub", help="public key PEM")
    args = p.parse_args()
    {"sign": cmd_sign, "verify": cmd_verify}[args.cmd](args)


if __name__ == "__main__":
    main()
