from __future__ import annotations

import json
import keyword
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Callable, Mapping, TypeVar


def _get_root_alias() -> str:
    """Return the variable name the root package is bound to in caller frames."""
    root = __package__.split(".")[0]
    mod = sys.modules.get(root)
    f = sys._getframe(1)  # start at our caller
    hops = 0
    while f and hops < 20:  # walk up to user code
        for name, obj in f.f_globals.items():
            if obj is mod:
                return name  # alias found, e.g. "rp"
        f = f.f_back
        hops += 1
    return root  # fallback: "rudipy"


class DeviceCollection(dict[str, "M5StackDevice"]):
    """Dictionary subclass that exposes devices as attributes for easy access.

    It also updates the module level ``m5stack`` alias when the collection
    contains exactly one device.
    """

    def _update_alias(self) -> None:
        """Update the ``m5stack`` alias based on the collection contents."""
        from . import core as _core  # local import to avoid circular imports

        if len(self) == 1:
            _, value = next(iter(self.items()))
            _core.m5stack = value
        else:
            _core.m5stack = None

    def __setitem__(self, key: str, value: "M5StackDevice") -> None:
        super().__setitem__(key, value)
        self._update_alias()

    def __delitem__(self, key: str) -> None:
        super().__delitem__(key)
        self._update_alias()

    def clear(self) -> None:  # type: ignore[override]
        super().clear()
        self._update_alias()

    def pop(self, key: str, *default: object) -> "M5StackDevice":  # type: ignore[override]
        value = super().pop(key, *default)
        self._update_alias()
        return value

    def popitem(self) -> tuple[str, "M5StackDevice"]:
        value = super().popitem()
        self._update_alias()
        return value

    def setdefault(self, key: str, default: "M5StackDevice" | None = None):  # type: ignore[override]
        value = super().setdefault(key, default)
        self._update_alias()
        return value

    def update(self, *args: object, **kwargs: "M5StackDevice") -> None:  # type: ignore[override]
        super().update(*args, **kwargs)
        self._update_alias()

    def __ior__(self, other: object):
        super().__ior__(other)
        self._update_alias()
        return self

    def replace(self, devices: Mapping[str, "M5StackDevice"]) -> None:
        """Replace the complete collection and update the alias once."""

        super().clear()
        super().update(devices)
        self._update_alias()

    def __getattr__(self, item: str) -> "M5StackDevice":
        try:
            return self[item]
        except KeyError as e:
            raise AttributeError(item) from e

    def __dir__(self) -> list[str]:
        return sorted(set(super().__dir__()) | set(self.keys()))


class InfoText:
    """Simple wrapper so scan() output looks nice in a REPL."""

    def __init__(self, text: str):
        self.text = text

    def __str__(self) -> str:  # pragma: no cover - trivial
        return self.text

    __repr__ = __str__


F = TypeVar("F", bound=Callable[..., Any])


def expose_in_info(
    level: str = "basic", order: int = 100, label: str | None = None
) -> Callable[[F], F]:
    """Decorator to mark functions for inclusion in scan() info text.

    Parameters
    ----------
    level:
        Exposure level. ``"basic"`` functions are shown by default, while
        ``"expert"`` functions are shown when scanning with
        ``level="expert"``.
    order:
        Sorting order for functions within a unit.
    label:
        Optional label to display instead of the function name.
    """

    def deco(fn: F) -> F:
        fn.__info__ = {"level": level, "order": order, "label": label or fn.__name__}
        return fn

    return deco


from .comm.usb_serial import (
    probe_rudicore,
    release_discovery_serial,
    scan_usb_serial,
)
from .comm.serial_manager import get_or_open_serial, unregister_serial
from .devices.m5stack import M5StackDevice, serial
from .utils.logger import logger
from .utils.parser import AddressInfo

CACHE_FILE = Path.home() / ".rudipy_devices.json"

m5stacks: DeviceCollection = DeviceCollection()
m5stack: M5StackDevice | None = None


def _device_key(
    name: str,
    port: str,
    duplicate_names: set[str],
    devices: Mapping[str, M5StackDevice],
) -> str:
    """Return a collection key that cannot overwrite another device.

    A firmware friendly name is normally the most useful key. When the scan
    finds that name on more than one port, include the port so every device
    stays addressable.
    """

    key = f"{name} [{port}]" if name in duplicate_names else name
    if key not in devices:
        return key

    # A duplicated cache entry can even have the same name and port. Retain
    # both records instead of silently replacing one of them.
    number = 2
    candidate = f"{key} #{number}"
    while candidate in devices:
        number += 1
        candidate = f"{key} #{number}"
    return candidate


def _collect_descriptions(
    devices: dict[str, M5StackDevice], *, level: str = "basic"
) -> str:
    package_name = _get_root_alias()
    lines = [f"Dynamically created functions ({level} mode):\n"]

    from .devices.units.pahub import PaHUBUnit

    def _collect_unit(unit: object, path: str, *, level: str) -> None:
        entries: list[tuple[int, str]] = []
        for attr in dir(unit):
            if attr.startswith("_"):
                continue
            obj = getattr(unit, attr)
            if callable(obj):
                meta = getattr(obj, "__info__", None)
                if meta:
                    expose_level = meta.get("level", "basic")
                    if level == "expert" or expose_level in ("basic", level):
                        label = meta.get("label", attr)
                        order = meta.get("order", 100)
                        entries.append((order, f" - {package_name}.{path}.{label}()"))
                elif level == "expert":
                    entries.append((100, f" - {package_name}.{path}.{attr}()"))
        for _, line in sorted(entries, key=lambda x: x[0]):
            lines.append(line)
        if isinstance(unit, PaHUBUnit):
            for p, port in unit.ports.items():
                for sub_name, sub_unit in port.units.items():
                    _collect_unit(sub_unit, f"{path}.Port_{p}.{sub_name}", level=level)

    for name, device in devices.items():
        target = f"m5stacks['{name}']" if len(devices) > 1 else "m5stack"
        for unit_name, unit in device.units.items():
            _collect_unit(unit, f"{target}.{unit_name}", level=level)
    if devices:
        lines.append("")
        if len(devices) == 1:
            single_name = next(iter(devices))
            attribute_alias = (
                f" and {package_name}.m5stacks.{single_name}"
                if single_name.isidentifier() and not keyword.iskeyword(single_name)
                else ""
            )
            lines.append(
                f"- {package_name}.m5stack{attribute_alias} is an alias for {package_name}.m5stacks['{single_name}']"
            )
        else:
            for dev_name in devices:
                if dev_name.isidentifier() and not keyword.iskeyword(dev_name):
                    lines.append(
                        f" - {package_name}.m5stacks.{dev_name} is an alias for {package_name}.m5stacks['{dev_name}']"
                    )
                else:
                    lines.append(f" - {package_name}.m5stacks['{dev_name}']")

    return "\n".join(lines)


def _load_cached_devices() -> list[dict[str, Any]]:
    """Return well-formed cached Rudicore device records, or an empty list."""

    if not CACHE_FILE.exists():
        return []
    try:
        data = json.loads(CACHE_FILE.read_text())
    except Exception as exc:  # pragma: no cover - rare
        logger.debug(f"Error reading cache: {exc}")
        return []
    if not isinstance(data, dict):
        logger.debug("Ignoring Rudipy cache with a non-object root")
        return []
    devices = data.get("devices", [])
    if not isinstance(devices, list):
        logger.debug("Ignoring Rudipy cache with a non-list devices field")
        return []

    valid_devices: list[dict[str, Any]] = []
    for index, info in enumerate(devices):
        if not isinstance(info, dict):
            logger.debug(f"Ignoring malformed cached device record {index}")
            continue
        name = info.get("name")
        port = info.get("port")
        addresses = info.get("addresses")
        identity = info.get("identity")
        if (
            not isinstance(name, str)
            or not name
            or not isinstance(port, str)
            or not port
            or not isinstance(addresses, list)
            or (identity is not None and not isinstance(identity, str))
        ):
            logger.debug(f"Ignoring malformed cached device record {index}")
            continue
        if any(
            not isinstance(token, str)
            and (isinstance(token, bool) or not isinstance(token, int))
            for token in addresses
        ):
            logger.debug(f"Ignoring cached device record {index} with invalid addresses")
            continue
        valid_devices.append(
            {"name": name, "port": port, "addresses": addresses, "identity": identity}
        )
    return valid_devices


def _save_cached_devices(devices: list[dict[str, Any]]) -> None:
    """Persist a complete Rudicore device scan snapshot."""

    try:
        CACHE_FILE.write_text(json.dumps({"devices": devices}))
    except Exception as exc:  # pragma: no cover - filesystem issues
        logger.debug(f"Could not write cache: {exc}")


def _open_cached_serial(info: dict[str, Any]):
    """Open the cached serial port for a device, if possible."""

    port = info.get("port")
    if not isinstance(port, str) or not port or serial is None:
        return None
    try:
        return get_or_open_serial(
            port, 115200, 1.0, return_reused=True,
            allow_unsynchronized=True,
        )
    except Exception as exc:  # pragma: no cover - depends on hw
        logger.debug(f"Could not open {port}: {exc}")
        return None


def scan(
    include_usb_serial: bool = True,
    exclude_ports: list[str] | None = None,
    *,
    from_cache: bool = False,
    level: str = "basic",
) -> InfoText:
    """Scan for Rudicore-M5 devices and create device objects."""

    if from_cache:
        devices = _load_cached_devices()
        if not include_usb_serial:
            devices = []
        excluded_ports = set(exclude_ports or [])
        devices = [info for info in devices if info["port"] not in excluded_ports]
        cached_names = [info.get("name") for info in devices if isinstance(info, dict)]
        duplicate_names = {
            name for name, count in Counter(cached_names).items() if name and count > 1
        }
        scanned: dict[str, M5StackDevice] = {}
        devices_found_text = ""
        skipped_devices: list[str] = []
        for info in devices:
            cached_identity = info.get("identity")
            if not cached_identity:
                skipped_devices.append(
                    f"Cached device '{info.get('name', 'unknown')}' has no stable identity; run a normal scan."
                )
                continue
            opened = _open_cached_serial(info)
            if info.get("port") and opened is None:
                skipped_devices.append(
                    f"Cached device '{info.get('name', 'unknown')}' on {info['port']} could not be opened."
                )
                continue
            if opened is None:
                continue
            ser, reused = opened
            try:
                current_info = probe_rudicore(
                    ser, info["port"], ready_timeout=3.0
                )
            except Exception as exc:
                logger.debug(f"Could not validate cached device on {info['port']}: {exc}")
                current_info = None
            if current_info is None or current_info["identity"] != cached_identity:
                skipped_devices.append(
                    f"Cached device '{info.get('name', 'unknown')}' on {info['port']} did not match its identity."
                )
                if not reused:
                    try:
                        ser.close()
                    finally:
                        unregister_serial(ser)
                continue
            dev = M5StackDevice(
                serial=ser, port=info.get("port", ""), name=current_info["name"]
            )

            try:
                infos = [
                    AddressInfo.from_token(token if isinstance(token, str) else f"{token:X}")
                    for token in info.get("addresses", [])
                ]
                dev._apply_unit_topology(infos)
            except Exception as exc:
                skipped_devices.append(
                    f"Cached device '{info.get('name', 'unknown')}' has an invalid topology: {exc}"
                )
                if not reused:
                    try:
                        ser.close()
                    finally:
                        unregister_serial(ser)
                continue

            key = _device_key(dev.name, dev.port, duplicate_names, scanned)
            scanned[key] = dev
            devices_found_text += f"Loaded cached M5Stack '{key}' on {dev.port}\n"

        if not devices and not skipped_devices:
            devices_found_text = "No cached Rudicore-M5 devices found.\n"
        elif not devices_found_text and skipped_devices:
            devices_found_text = "No cached Rudicore-M5 devices could be opened.\n"

        if skipped_devices:
            devices_found_text += "\n".join(skipped_devices) + "\n"

        m5stacks.replace(scanned)
        return InfoText(devices_found_text + "\n" + _collect_descriptions(m5stacks, level=level))

    devices = []
    devices_found_text = ""
    if include_usb_serial:
        devices.extend(scan_usb_serial(exclude_ports=exclude_ports))

    discovered_names = [info["name"] for info in devices]
    duplicate_names = {
        name for name, count in Counter(discovered_names).items() if name and count > 1
    }

    scanned: dict[str, M5StackDevice] = {}
    cache_devices: list[dict[str, Any]] = []
    scan_errors: list[str] = []
    for info in devices:
        dev = M5StackDevice(serial=info["serial"], port=info["port"], name=info["name"])
        try:
            addresses = dev.scan_units()
        except Exception as exc:
            logger.debug(f"Could not scan units on {dev.port}: {exc}")
            scan_errors.append(f"Could not scan units on {dev.port}: {exc}")
            release_discovery_serial(info["serial"], info["reused"])
            continue

        key = _device_key(dev.name, dev.port, duplicate_names, scanned)
        devices_found_text += f"Found M5Stack '{key}' on {dev.port}\n"
        logger.debug(f"Found M5Stack '{key}' on {dev.port}\n")

        cache_devices.append(
            {
                "name": dev.name,
                "port": dev.port,
                "identity": info["identity"],
                "addresses": addresses,
            }
        )
        scanned[key] = dev

    if not scanned and scan_errors:
        return InfoText(
            "\n".join(scan_errors)
            + "\n\n"
            + _collect_descriptions(m5stacks, level=level)
        )

    completed_full_scan = (
        include_usb_serial
        and not exclude_ports
        and not scan_errors
        and serial is not None
    )
    if completed_full_scan:
        _save_cached_devices(cache_devices)

    m5stacks.replace(scanned)

    if not devices_found_text:
        devices_found_text = "No Rudicore-M5 devices found.\n"

    if scan_errors:
        devices_found_text += "\n".join(scan_errors) + "\n"
    return InfoText(devices_found_text + "\n" + _collect_descriptions(m5stacks, level=level))
