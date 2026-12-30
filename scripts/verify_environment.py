"""Run from the repository root with python -m scripts.verify_environment."""

import platform
import shutil
import sys
from importlib.metadata import PackageNotFoundError, version

from ml import config


def main() -> int:
    failures = []

    def check(label, passed):
        print(f"{'PASS' if passed else 'FAIL'}  {label}")
        if not passed:
            failures.append(label)

    check(f"Python {platform.python_version()} (target 3.11)", sys.version_info[:2] == (3, 11))
    machine = platform.machine()
    check(f"{platform.system()} / {machine}", machine.lower() in {"arm64", "aarch64"})

    pins = (config.ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
    count = 0
    mismatches = []
    for line in pins:
        pin = line.partition("#")[0].strip()
        if not pin:
            continue
        name, separator, expected = pin.partition("==")
        if not separator:
            mismatches.append(f"Unsupported requirement {pin}")
            continue
        count += 1
        try:
            installed = version(name)
        except PackageNotFoundError:
            installed = "missing"
        if installed != expected:
            mismatches.append(f"{pin} (found {installed})")
    check(f"{count} dependency pins checked", count > 0 and not mismatches)
    for issue in mismatches:
        print(f"      {issue}")

    try:
        import psutil

        ram = psutil.virtual_memory()
        check(f"RAM {ram.total / config.GIB:.1f} GiB total, "
              f"{ram.available / config.GIB:.1f} GiB available",
              ram.total >= config.TARGET_RAM_BYTES)
    except (ImportError, OSError) as error:
        check(f"RAM check unavailable ({error})", False)

    free = shutil.disk_usage(config.ROOT).free
    warning = free < config.DISK_WARNING_BYTES
    print(f"{'WARN' if warning else 'INFO'}  Disk {free / config.GIB:.1f} GiB free "
          f"(warning below {config.DISK_WARNING_BYTES / config.GIB:g} GiB)")
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(main())
