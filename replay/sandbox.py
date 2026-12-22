"""Run Python snippets in fresh, resource-limited WASI instances."""
import functools
import threading

import wasmtime as wt

from setup_wasi import verified_module


FUEL = 8_000_000_000
MEMORY_BYTES = 128 * 1024**2
OUTPUT_BYTES = 1024**2
_LOCK = threading.Lock()


@functools.cache
def _interpreter():
    config = wt.Config()
    config.consume_fuel = True
    config.epoch_interruption = True
    engine = wt.Engine(config)
    module = wt.Module(engine, verified_module())
    linker = wt.Linker(engine)
    linker.define_wasi()
    # Fuel only counts guest instructions. Don't let a guest sleep in the host.
    linker.allow_shadowing = True
    for item in module.imports:
        if item.name == "poll_oneoff" or item.name.startswith("sock_"):
            linker.define_func(item.module, item.name, item.type, lambda *_: 52)  # NOSYS
    return engine, linker.instantiate_pre(module)


def run(source: str) -> str:
    """Execute a complete program. A guest error or exhausted budget raises RuntimeError."""
    if "\x00" in source:
        raise RuntimeError("NUL byte in guest source")
    stdout, stderr = bytearray(), bytearray()
    overflow = False

    def capture(buffer):
        def write(chunk):
            nonlocal overflow
            left = OUTPUT_BYTES - len(stdout) - len(stderr)
            if len(chunk) > left:
                overflow = True
                engine.increment_epoch()
            buffer.extend(chunk[:left])
        return write

    # Serialize initialization and callbacks in the Python bindings. No state
    # from the previous guest is retained in a new store.
    with _LOCK:
        engine, interpreter = _interpreter()
        with wt.Store(engine) as store:
            store.set_limits(memory_size=MEMORY_BYTES)
            store.set_fuel(FUEL)
            store.set_epoch_deadline(1)
            wasi = wt.WasiConfig()
            wasi.argv = ["python", "-B", "-S", "-X", "utf8", "-c", source]
            wasi.env = [("PYTHONHASHSEED", "0")]
            wasi.stdout_custom = capture(stdout)
            wasi.stderr_custom = capture(stderr)
            store.set_wasi(wasi)
            try:
                instance = interpreter.instantiate(store)
                instance.exports(store)["_start"](store)
            except wt.ExitTrap as exc:
                if exc.code and not overflow:
                    detail = stderr[-2000:].decode("utf-8", "replace").strip()
                    raise RuntimeError(f"Guest exited with code {exc.code}: {detail}") from None
            except (wt.Trap, wt.WasmtimeError) as exc:
                if not overflow:
                    detail = stderr[-2000:].decode("utf-8", "replace").strip()
                    raise RuntimeError(f"WASI failure: {str(exc)[-350:]} {detail}") from None
    if overflow:
        raise RuntimeError("Guest output limit exceeded")
    return stdout.decode("utf-8", "replace")
