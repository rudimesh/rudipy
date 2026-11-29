from __future__ import annotations
import sys
from time import monotonic, sleep

try:
    import serial
    from serial.tools import list_ports
except ModuleNotFoundError:
    serial = None
    list_ports = lambda: []

from ..utils.logger import logger
from .serial_manager import get_or_open_serial, unregister_serial

ECHO_CMD = ">System.Echo(TEXT=M5Stack)\n"
NAME_CMD = ">System.FriendlyName()\n"
ADDRESS_CMD = ">System.BTAddress()\n"


def probe_rudicore(
    ser, fallback_name: str, *, ready_timeout: float = 0.0,
    timeout: float | None = None,
) -> dict[str, str] | None:
    """Read identity under the same transaction as normal device commands.

    A positive ``ready_timeout`` lets discovery drain startup output and repair
    a retained connection after the device rebooted. With zero, an existing
    out-of-sync state remains blocked until explicitly resynchronized.
    """

    from ..devices.m5stack import M5StackDevice

    port = getattr(ser, "port", None) or fallback_name
    device = M5StackDevice(ser, port, fallback_name)
    try:
        with device.transaction(), device._temporary_timeout(timeout):
            deadline = monotonic() + max(0.0, ready_timeout)
            while True:
                try:
                    if device._needs_resync and ready_timeout > 0:
                        remaining = deadline - monotonic()
                        if remaining <= 0:
                            return None
                        device.resynchronize(timeout=remaining)
                    echo = device.execute(ECHO_CMD)
                    if echo == "M5Stack":
                        name = device.execute(NAME_CMD) or fallback_name
                        identity = device.execute(ADDRESS_CMD)
                        if identity:
                            return {"name": name, "identity": identity}
                    elif ready_timeout > 0:
                        # A rebooted device can leave complete boot-log lines in
                        # front of our echo. Drain through a unique marker rather
                        # than adding one new echo behind every stale line.
                        device._needs_resync = True
                except Exception:
                    if ready_timeout <= 0:
                        return None
                remaining = deadline - monotonic()
                if remaining <= 0:
                    return None
                sleep(min(0.2, remaining))
    except Exception:
        return None


def _release_new_serial(ser, reused: bool) -> None:
    """Close only a serial object that this scan opened itself."""

    if reused:
        return
    try:
        ser.close()
    finally:
        unregister_serial(ser)


def release_discovery_serial(ser, reused: bool) -> None:
    """Release a failed discovery connection without closing borrowed serials."""

    _release_new_serial(ser, reused)


def scan_usb_serial(
    exclude_ports: list[str] | None = None,
    baudrate: int = 115200,
    timeout: float = 1.0,
):
    if serial is None:
        logger.warning("pyserial not available; skipping USB serial scan")
        return []
    devices = []
    exclude_ports = set(exclude_ports or [])

    is_windows = sys.platform.startswith("win")

    for port in list_ports.comports():
        if port.device in exclude_ports:
            continue

        # Windows-specific handling for Bluetooth virtual COM ports
        open_timeout = timeout
        if is_windows:
            hwid = getattr(port, "hwid", "") or ""
            if "BTHENUM" in hwid:
                if "&000000000000" in hwid:
                    # Skip problematic placeholder BTHENUM ports entirely
                    logger.debug(
                        f"Skipping BTHENUM...&000000000000 port: {port.device}"
                    )
                    continue
                # Use a longer timeout when opening BT COM ports
                open_timeout = 5.0

        try:
            ser, reused = get_or_open_serial(
                port.device, baudrate, open_timeout, return_reused=True,
                allow_unsynchronized=True,
            )
        except Exception as e:
            logger.debug(f"Could not open {port.device}: {e}")
            continue
        try:
            device_info = probe_rudicore(
                ser, port.device, ready_timeout=3.0,
                timeout=timeout
            )
            if device_info is None:
                _release_new_serial(ser, reused)
                continue
            devices.append(
                {"serial": ser, "port": port.device, "reused": reused, **device_info}
            )
        except Exception as e:
            logger.debug(f"Error communicating with {port.device}: {e}")
            _release_new_serial(ser, reused)
    return devices
