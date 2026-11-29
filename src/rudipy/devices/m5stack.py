from __future__ import annotations
from contextlib import contextmanager
from dataclasses import dataclass, field
from math import isfinite
from os.path import normcase
from threading import RLock
from time import monotonic, sleep
from typing import Callable, Iterator, Literal
from uuid import uuid4
from weakref import WeakKeyDictionary

try:
    import serial
except ModuleNotFoundError:
    serial = None

from .unit_registry import (
    _attach_unit, _validate_attachment, _validate_unit_key, register_i2c_units,
)
from ..utils.logger import logger
from ..utils.parser import AddressInfo, parse_i2c_response

SCAN_I2C_CMD = ">System.ScanI2C()\n"
_SERIAL_LOCKS: dict[str, RLock] = {}
_SERIAL_LOCKS_GUARD = RLock()


def _serial_lock(port: str):
    """Shared lock for device traffic, discovery and serial configuration."""

    with _SERIAL_LOCKS_GUARD:
        return _SERIAL_LOCKS.setdefault(normcase(str(port)), RLock())


@dataclass
class _ConnectionState:
    needs_resync: bool = False
    pending_response: Callable[[], None] | None = None
    active_stream: bool = False


# State survives replacement of wrappers while the serial instance is alive.
_CONNECTION_STATES: WeakKeyDictionary[object, _ConnectionState] = WeakKeyDictionary()


class SerialProtocolError(RuntimeError):
    """A serial response was incomplete or could not be matched to its command."""


@dataclass
class M5StackDevice:
    serial: object
    port: str
    name: str
    units: dict[str, object] = field(default_factory=dict)
    _connection: _ConnectionState = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        if not hasattr(self.serial, "write"):
            self._connection = _ConnectionState()
            return
        # Reusing a serial instance must never reset its protocol state. A newly
        # opened instance gets fresh state, even when its port name is reused.
        with _SERIAL_LOCKS_GUARD:
            state = _CONNECTION_STATES.get(self.serial)
            if state is None:
                state = _ConnectionState()
                _CONNECTION_STATES[self.serial] = state
            self._connection = state

    @property
    def _needs_resync(self) -> bool:
        return self._connection.needs_resync

    @_needs_resync.setter
    def _needs_resync(self, value: bool) -> None:
        self._connection.needs_resync = value

    @contextmanager
    def transaction(self, *, _drain_pending: bool = True) -> Iterator[None]:
        """Serialize all serial traffic for this physical port.

        The lock is shared by device objects with the same port and is re-entrant,
        so a compound unit operation may call the normal execute methods safely.
        Pending asynchronous replies are completed under the lock before yielding.
        """

        with _serial_lock(self.port):
            if self._connection.active_stream:
                raise SerialProtocolError(
                    f"Serial connection on {self.port} is owned by an active stream; "
                    "close the stream before sending another command"
                )
            if _drain_pending:
                finish = self._connection.pending_response
                self._connection.pending_response = None
                if finish is not None:
                    try:
                        finish()
                    except Exception:
                        self._needs_resync = True
                        raise
            yield

    def _begin_stream(self) -> None:
        """Reserve this physical connection for a streaming generator."""

        if self._connection.active_stream:
            raise SerialProtocolError(
                f"Serial connection on {self.port} already has an active stream"
            )
        self._connection.active_stream = True

    def _end_stream(self) -> None:
        """Release a streaming reservation while its transaction is held."""

        self._connection.active_stream = False

    def _defer_response(self, finish: Callable[[], None]) -> None:
        """Register cleanup under the port lock before leaving a transaction.

        The next transaction completes this response before any new command,
        including transactions started by another wrapper on the same port.
        """

        if self._connection.pending_response is not None:
            raise RuntimeError("A serial response is already pending")
        self._connection.pending_response = finish

    @contextmanager
    def _temporary_timeout(self, timeout: float | None) -> Iterator[None]:
        """Restore the serial timeout after a command, including a prior None."""

        if timeout is None or not hasattr(self.serial, "timeout"):
            yield
            return

        previous_timeout = self.serial.timeout
        try:
            self.serial.timeout = timeout
            yield
        finally:
            self.serial.timeout = previous_timeout

    def _ensure_synchronized(self) -> None:
        if self._needs_resync:
            raise SerialProtocolError(
                f"Serial connection on {self.port} is out of sync; "
                "call resynchronize() before sending another command"
            )

    def _write_bytes(self, data: bytes) -> None:
        self._ensure_synchronized()
        try:
            written = self.serial.write(data)
            if written is not None and written != len(data):
                raise SerialProtocolError(
                    f"Only wrote {written} of {len(data)} bytes to {self.port}"
                )
        except Exception as exc:
            self._needs_resync = True
            if isinstance(exc, SerialProtocolError):
                raise
            raise SerialProtocolError(f"Serial write failed on {self.port}") from exc

    def _write_command(self, command: str) -> None:
        self._write_bytes(command.encode())

    def _read_response_line(self) -> str:
        """Read one complete firmware line, retaining sync errors as state."""

        try:
            raw = self.serial.readline()
        except Exception as exc:
            self._needs_resync = True
            raise SerialProtocolError(f"Serial read failed on {self.port}") from exc
        if not raw or not raw.endswith(b"\n"):
            self._needs_resync = True
            raise SerialProtocolError(
                f"Missing or incomplete response line from {self.port}; "
                "call resynchronize() before sending another command"
            )
        return raw.decode(errors="replace").strip()

    def _read_exact_bytes(self, size: int, timeout: float) -> bytes:
        """Read exactly ``size`` bytes before a deadline or mark the link unsynced."""

        if isinstance(size, bool) or not isinstance(size, int) or size < 0:
            raise ValueError("size must be a non-negative integer")
        if not isfinite(timeout) or timeout <= 0:
            raise ValueError("timeout must be finite and positive")
        if not hasattr(self.serial, "timeout"):
            raise SerialProtocolError("Serial connection has no configurable timeout")

        deadline = monotonic() + timeout
        data = bytearray()
        try:
            while len(data) < size:
                remaining = deadline - monotonic()
                if remaining <= 0:
                    raise SerialProtocolError(
                        f"Incomplete binary payload from {self.port}: "
                        f"received {len(data)} of {size} bytes"
                    )
                with self._temporary_timeout(min(remaining, 0.5)):
                    data.extend(self.serial.read(size - len(data)))
        except Exception as exc:
            self._needs_resync = True
            if isinstance(exc, SerialProtocolError):
                raise
            raise SerialProtocolError(f"Binary serial read failed on {self.port}") from exc
        return bytes(data)

    def resynchronize(self, timeout: float = 5.0) -> None:
        """Discard late replies until a unique firmware echo confirms alignment.

        Raises SerialProtocolError and keeps the connection blocked if the echo
        does not arrive within ``timeout`` seconds.
        """

        if not isfinite(timeout) or timeout <= 0:
            raise ValueError("timeout must be finite and positive")
        if not hasattr(self.serial, "timeout"):
            raise SerialProtocolError("Serial connection has no configurable timeout")

        with self.transaction(_drain_pending=False):
            from .units.hub_state import invalidate_hub_states

            invalidate_hub_states(self.port)
            marker = f"RUDIPY_SYNC_{uuid4().hex}".encode()
            command = b">System.Echo(TEXT=" + marker + b")\n"
            deadline = monotonic() + timeout
            pending = bytearray()
            self._needs_resync = True
            try:
                written = self.serial.write(command)
                if written is not None and written != len(command):
                    raise SerialProtocolError("Could not send the complete synchronization probe")
                while monotonic() < deadline:
                    remaining = deadline - monotonic()
                    with self._temporary_timeout(min(remaining, 0.5)):
                        pending.extend(self.serial.readline())
                    while b"\n" in pending:
                        line, _, remainder = pending.partition(b"\n")
                        pending = bytearray(remainder)
                        if line.strip().endswith(marker):
                            self._connection.pending_response = None
                            self._needs_resync = False
                            return
                    if len(pending) > 65536:
                        del pending[:-65536]
            except Exception as exc:
                if isinstance(exc, SerialProtocolError):
                    raise
                raise SerialProtocolError(f"Synchronization failed on {self.port}") from exc
            raise SerialProtocolError(f"No synchronization echo received from {self.port}")

    def execute(self, command: str, timeout: float | None = None) -> str:
        """Send a command and return the response.

        Parameters
        ----------
        command:
            Command string to send to the device. A trailing newline should be
            included.
        timeout:
            Optional timeout in seconds to wait for a response. If provided the
            serial port timeout is temporarily overridden.
        """

        logger.debug(f"Send to {self.port}: {command.strip()}")

        with self.transaction():
            if command.strip().upper() == ">SYSTEM.SCANI2C()":
                from .units.hub_state import invalidate_hub_states

                invalidate_hub_states(self.port)
            with self._temporary_timeout(timeout):
                self._write_command(command)
                resp = self._read_response_line()
                logger.debug(f"Response from {self.port}: {resp}")

        return resp

    def execute_delayed_read(
        self, command: str, delay: int, timeout: float | None = None
    ) -> str:
        """Send a command and return the response.

        Parameters
        ----------
        command:
            Command string to send to the device. A trailing newline should be
            included.
        timeout:
            Optional timeout in seconds to wait for a response. If provided the
            serial port timeout is temporarily overridden.
        """

        logger.debug(f"Send to {self.port}: {command.strip()}")

        with self.transaction():
            with self._temporary_timeout(timeout):
                self._write_command(command)
                sleep(delay / 1000)
                resp = self._read_response_line()
                logger.debug(f"Response from {self.port}: {resp}")

        return resp

    def execute_nocrlf(self, command: str, timeout: float | None = None) -> str:
        """Send a command string without appending a newline and return response.

        Parameters
        ----------
        command:
            Command string to send to the device. No trailing newline is
            appended by this method.
        timeout:
            Optional override for serial read timeout, in seconds.
        """

        logger.debug(f"Send (no CRLF) to {self.port}: {command}")

        with self.transaction():
            with self._temporary_timeout(timeout):
                self._write_command(command)
                resp = self._read_response_line()
                logger.debug(f"Response from {self.port}: {resp}")

        return resp

    def execute_binary(
        self,
        command: str,
        size: int,
        timeout: float | None = None,
        trailer: Literal["empty", "frame_count"] = "empty",
        return_frame_count: bool = False,
    ) -> bytes | tuple[bytes, int]:
        """Read an exact binary payload and validate its firmware response line.

        Parameters
        ----------
        command:
            Command string to send to the device. A trailing newline should be
            included.
        size:
            Number of bytes to read from the device.
        timeout:
            Total transfer deadline in seconds, including the trailer. Defaults
            to 10 seconds.
        trailer:
            ``empty`` for ADC data or ``frame_count`` for a thermal image.
        return_frame_count:
            Return ``(data, frame_count)`` for a ``frame_count`` trailer.
        """

        if isinstance(size, bool) or not isinstance(size, int) or size < 0:
            raise ValueError("size must be a non-negative integer")
        if trailer not in ("empty", "frame_count"):
            raise ValueError("unsupported binary response trailer")
        if return_frame_count and trailer != "frame_count":
            raise ValueError("a frame count is only available for frame_count trailers")
        if timeout is None:
            timeout = 10.0
        if not isfinite(timeout) or timeout <= 0:
            raise ValueError("timeout must be finite and positive")
        if not hasattr(self.serial, "timeout"):
            raise SerialProtocolError("Serial connection has no configurable timeout")

        logger.debug(f"Send to {self.port}: {command.strip()}")
        data = bytearray()
        response_line = bytearray()
        with self.transaction():
            deadline = monotonic() + timeout
            try:
                self._write_command(command)
                while len(data) < size:
                    remaining = deadline - monotonic()
                    if remaining <= 0:
                        raise SerialProtocolError(
                            f"Incomplete binary payload from {self.port}: "
                            f"received {len(data)} of {size} bytes"
                        )
                    with self._temporary_timeout(min(remaining, 0.5)):
                        data.extend(self.serial.read(size - len(data)))

                while not response_line.endswith(b"\n"):
                    remaining = deadline - monotonic()
                    if remaining <= 0:
                        raise SerialProtocolError(
                            f"Missing or incomplete binary trailer from {self.port}"
                        )
                    with self._temporary_timeout(min(remaining, 0.5)):
                        response_line.extend(self.serial.read(1))
                    if len(response_line) > 64:
                        raise SerialProtocolError(f"Binary trailer too long from {self.port}")

                if trailer == "empty":
                    valid = response_line == b"\r\n"
                else:
                    valid = response_line.endswith(b"\r\n") and response_line[:-2].isdigit()
                if not valid:
                    raise SerialProtocolError(
                        f"Unexpected binary trailer from {self.port}: {bytes(response_line)!r}"
                    )
            except Exception as exc:
                self._needs_resync = True
                if isinstance(exc, SerialProtocolError):
                    raise
                raise SerialProtocolError(f"Binary serial transfer failed on {self.port}") from exc

        logger.debug(f"Read {len(data)} bytes from {self.port}")
        payload = bytes(data)
        if return_frame_count:
            return payload, int(response_line[:-2])
        return payload

    def execute_lines(self, command: str, timeout: float | None = None) -> list[str]:
        """Send a command and read multiple response lines.

        Lines are read until an empty line is encountered. The optional
        ``timeout`` parameter behaves like in :meth:`execute`.
        """

        logger.debug(f"Send to {self.port}: {command.strip()}")

        lines: list[str] = []
        with self.transaction():
            with self._temporary_timeout(timeout):
                self._write_command(command)
                while True:
                    line = self._read_response_line()
                    if line == "":
                        break
                    lines.append(line)
                logger.debug(f"Response from {self.port}: {lines}")

        return lines

    def attach_unit(self, key: str, unit: object, *, replace: bool = False) -> object:
        """Attach a wrapper as both ``units[key]`` and a device attribute.

        Construct BaseUnit wrappers with ``parent=self`` first. This method does
        not change their transport, parent or PaHUB routing. Existing unit keys
        require replace=True; device methods and fields cannot be overwritten.
        Like discovered units, attached units are cleared by the next scan_units().
        """

        return _attach_unit(self, key, unit, replace=replace)

    def detach_unit(self, key: str) -> object:
        """Remove an attached/discovered wrapper and return it; absent keys fail."""

        _validate_unit_key(key)
        unit = self.units.pop(key)
        if key in self.__dict__:
            delattr(self, key)
        return unit

    def _register_units(self, addresses: list[int]) -> None:
        """Create unit objects based on I2C addresses."""

        register_i2c_units(self, self, addresses)
        self._register_help_unit(self)

    def register_unit(self, address: int, port: int | None = None) -> list[object]:
        """Explicitly register a known unit that firmware discovery did not list.

        ``port`` selects a PaHUB port from 0 through 5. Address 0x53 remains
        unavailable here because current firmware cannot distinguish its two
        possible sensor types.
        """

        from .unit_registry import I2C_UNIT_REGISTRY, register_i2c_units

        if isinstance(address, bool) or not isinstance(address, int):
            raise TypeError("address must be an integer")
        if address == 0x53:
            raise ValueError("address 0x53 is ambiguous until firmware identifies its sensor")
        if address not in I2C_UNIT_REGISTRY:
            raise ValueError(f"No Rudipy unit is registered for address 0x{address:02X}")
        if port is None:
            return register_i2c_units(self, self, [address])
        if isinstance(port, bool) or not isinstance(port, int) or not 0 <= port <= 5:
            raise ValueError("PaHUB port must be an integer from 0 through 5")

        hub = self.units.get("PaHUB")
        if hub is None:
            register_i2c_units(self, self, [0x70])
            hub = self.units.get("PaHUB")
            if hub is None:
                raise ValueError("PaHUB mapping is required for port registration")
        return hub._register_port_unit(port, address)

    def _register_help_unit(self, container: object) -> None:
        """Register the firmware HELP endpoint, which has no I2C token."""

        from .units.help import HelpUnit

        unit = HelpUnit(parent=self)
        container.units["Help"] = unit
        setattr(container, "Help", unit)

    def _build_unit_topology(self, infos: list[object]) -> dict[str, object]:
        """Build a complete unit mapping without changing the public topology."""

        class Container:
            def __init__(self) -> None:
                self.units: dict[str, object] = {}

        container = Container()
        top_level = [info.address for info in infos if info.port is None]
        register_i2c_units(self, container, top_level)

        hub = container.units.get("PaHUB")
        if hub is None and any(info.port is not None for info in infos):
            register_i2c_units(self, container, [0x70])
            hub = container.units.get("PaHUB")
            if hub is None:
                raise ValueError("PaHUB mapping is required for port discovery")

        if hub is not None:
            for info in infos:
                if info.port is not None:
                    hub._register_port_unit(info.port, info.address)

        self._register_help_unit(container)
        return container.units

    def _replace_units(self, units: dict[str, object]) -> None:
        """Publish a newly built unit topology and remove stale attributes."""

        for name in units:
            _validate_attachment(self, name, replace=True)
        for name in self.units:
            if name not in units and name in self.__dict__:
                delattr(self, name)
        self.units = units
        for name, unit in units.items():
            setattr(self, name, unit)

    def _apply_unit_topology(self, infos: list[AddressInfo]) -> None:
        """Build and atomically publish one parsed discovery topology."""

        self._replace_units(self._build_unit_topology(infos))

    def scan_units(self) -> list[str]:
        """Scan the device for connected I2C units."""

        # Scanning the I2C bus can take a while, so allow extra time for the
        # response to be returned from the device.
        resp = self.execute(SCAN_I2C_CMD, timeout=10.0)
        infos = parse_i2c_response(resp)

        self._apply_unit_topology(infos)

        return [i.to_token() for i in infos]

    def __repr__(self):
        return f"<M5StackDevice name={self.name} port={self.port}>"

    def __getattr__(self, item: str) -> object:
        if item in self.units:
            return self.units[item]
        raise AttributeError(item)

    def __dir__(self):
        return sorted(set(super().__dir__()) | set(self.units.keys()))
