from __future__ import annotations
import os
import sys

try:
    import serial  # type: ignore
except ModuleNotFoundError:  # pragma: no cover - optional dependency
    serial = None  # type: ignore

from ..utils.logger import logger

_open_serials: dict[str, object] = {}


def _port_key(port: str) -> str:
    """Return a platform-normalized key for a serial port."""

    return os.path.normcase(port)


def _get_tracked(port: str):
    obj = _open_serials.get(_port_key(port))
    if obj is None:
        return None
    try:
        if not getattr(obj, "is_open", False):
            _open_serials.pop(_port_key(port), None)
            return None
    except Exception:
        # Some serial backends do not expose a reliable is_open property.
        pass
    return obj


def get_or_open_serial(
    port: str, baudrate: int, timeout: float, *, return_reused: bool = False,
    allow_unsynchronized: bool = False,
):
    """Return an open serial instance for the given port.

    Avoids opening a port twice by reusing a previously opened instance tracked
    in this module. On Windows it also attempts to set DTR/RTS low before
    opening to avoid unwanted resets. With ``return_reused=True``, return a
    ``(serial, reused)`` pair so callers can avoid closing a borrowed instance.
    Discovery may set ``allow_unsynchronized`` so its readiness probe can repair
    a retained connection after the attached device has rebooted.
    """
    from ..devices.m5stack import _serial_lock

    with _serial_lock(port):
        return _get_or_open_serial(
            port, baudrate, timeout, return_reused=return_reused,
            allow_unsynchronized=allow_unsynchronized,
        )


def _get_or_open_serial(
    port, baudrate, timeout, *, return_reused, allow_unsynchronized=False,
):
    if serial is None:
        raise RuntimeError("pyserial not available")

    is_windows = sys.platform.startswith("win")

    existing = _get_tracked(port)
    if existing is not None:
        try:
            from ..devices.m5stack import M5StackDevice

            device = M5StackDevice(existing, port, port)
            with device.transaction(_drain_pending=not allow_unsynchronized):
                if not allow_unsynchronized:
                    device._ensure_synchronized()
                existing.baudrate = baudrate
                existing.timeout = timeout
        except Exception as exc:
            raise RuntimeError(
                f"Could not configure reused serial connection on {port}"
            ) from exc
        return (existing, True) if return_reused else existing

    ser = serial.Serial()
    ser.port = port
    ser.baudrate = baudrate
    ser.timeout = timeout

    if is_windows:
        try:
            ser.dtr = False
            ser.rts = False
        except Exception:
            # Some backends may not allow setting before open; ignore
            pass

    # Even though new instances should be closed, respect is_open attribute
    try:
        if getattr(ser, "is_open", False):
            # Track and return without reopening
            _open_serials[_port_key(port)] = ser
            return (ser, False) if return_reused else ser
    except Exception:
        pass

    ser.open()

    _open_serials[_port_key(port)] = ser

    return (ser, False) if return_reused else ser


def unregister_serial(ser_or_port) -> None:
    """Remove a port from tracking when closed.

    Accepts a serial instance or a port string.
    """
    port: str | None = None
    if isinstance(ser_or_port, str):
        port = ser_or_port
    else:
        try:
            port = getattr(ser_or_port, "port", None)
        except Exception:
            port = None
    if port:
        _open_serials.pop(_port_key(port), None)
