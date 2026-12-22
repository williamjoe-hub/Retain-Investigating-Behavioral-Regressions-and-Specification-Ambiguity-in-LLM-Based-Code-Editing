"""Obtain the pinned embedded-stdlib CPython WASI runtime, without running npm."""
import base64
import hashlib
import io
from pathlib import Path
import tarfile
from urllib.request import urlopen


RUNTIME = Path(__file__).resolve().parent / ".runtime" / "python.wasm"
URL = "https://registry.npmjs.org/@antonz/python-wasi/-/python-wasi-3.12.0.tgz"
INTEGRITY = ("HPAJPGMGRU2eBcXbOfyCnqiTUBrXNGJv0hkXaFXk6TQSRYEP2OVrdHE/JKbR"
             "2aTXe+A7uI1n42gVFOVHLGJolw==")
SHA256 = "e5dc5a398b07b54ea8fdb503bf68fb583d533f10ec3f930963e02b9505f7a763"


def verified_module():
    if not RUNTIME.is_file():
        raise RuntimeError("Missing WASI runtime. Run python setup_wasi.py first.")
    wasm = RUNTIME.read_bytes()
    if hashlib.sha256(wasm).hexdigest() != SHA256:
        raise RuntimeError(f"Unexpected SHA-256 for {RUNTIME}. Check the local copy.")
    return wasm


def install():
    if not RUNTIME.exists():
        with urlopen(URL, timeout=60) as response:
            archive = response.read(32 * 1024**2)
        if hashlib.sha512(archive).digest() != base64.b64decode(INTEGRITY):
            raise RuntimeError("WASI package did not match the npm integrity digest.")
        with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as tf:
            wasm = tf.extractfile("package/dist/python.wasm").read()
        if hashlib.sha256(wasm).hexdigest() != SHA256:
            raise RuntimeError("Unexpected WASI module in archive.")
        RUNTIME.parent.mkdir(exist_ok=True)
        with RUNTIME.open("xb") as f:
            f.write(wasm)
    verified_module()
    print(f"{RUNTIME.name} OK  {SHA256}")


if __name__ == "__main__":
    install()
