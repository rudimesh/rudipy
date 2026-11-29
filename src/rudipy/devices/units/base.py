from __future__ import annotations
from dataclasses import dataclass, field
from math import isfinite
from typing import TYPE_CHECKING

import time

from .hub_state import HubUnitState

if TYPE_CHECKING:  # pragma: no cover - for type hints only
    from ..m5stack import M5StackDevice


@dataclass
class BaseUnit:
    """Public contract for builtin and external Rudicore wrappers.

    Subclasses may use _call and the _exec* helpers for command formatting,
    transactions, PaHUB routing, timeouts and binary/line transport.
    """

    parent: "M5StackDevice"
    prefix: str
    hub: object | None = field(default=None, init=False, repr=False, compare=False)
    port: int | None = field(default=None, init=False)
    _i2c_unit: bool = field(default=False, init=False, repr=False, compare=False)
    _hub_state: HubUnitState | None = field(default=None, init=False, repr=False, compare=False)

    def _get_hub_state(self) -> HubUnitState | None:
        if (self.hub is not None and self.port is not None) or (
            self._i2c_unit and "PaHUB" in self.parent.units
        ):
            if self._hub_state is None:
                self._hub_state = HubUnitState(self)
            return self._hub_state
        return None

    @staticmethod
    def _format_param_value(value: object) -> str:
        """Format one parameter value without allowing protocol delimiters."""

        if isinstance(value, bool):
            return str(value).lower()
        if isinstance(value, str):
            forbidden = ">,)\r\n"
            if any(character in value for character in forbidden):
                raise ValueError(
                    "string parameter contains a Rudicore command delimiter "
                    "(>, comma, ), or a line break)"
                )
        return str(value)

    @classmethod
    def _params(cls, **kwargs: object) -> str:
        """Format non-None keyword arguments for a Rudicore command call."""

        return ", ".join(
            f"{key.upper()}={cls._format_param_value(value)}"
            for key, value in kwargs.items()
            if value is not None
        )

    @staticmethod
    def _fixed_values(
        response: str, count: int, converter, description: str
    ) -> tuple[object, ...]:
        """Parse an exactly-sized, numeric comma-separated firmware response."""

        values = [value.strip() for value in response.split(",")]
        if len(values) != count or any(not value for value in values):
            raise RuntimeError(
                f"Invalid {description} response: expected {count} values, got {len(values)}"
            )
        try:
            parsed = tuple(converter(value) for value in values)
        except (TypeError, ValueError) as exc:
            raise RuntimeError(f"Invalid {description} response: {response!r}") from exc
        if converter is float and any(not isfinite(value) for value in parsed):
            raise RuntimeError(f"Invalid {description} response: {response!r}")
        return parsed

    def _call(
        self,
        command: str,
        *args: object,
        timeout: float | None = None,
        **params: object,
    ) -> str:
        """Call a Rudicore command with optional positional and keyword parameters."""

        with self.parent.transaction():
            state = self._get_hub_state()
            if state is not None:
                params = state.parameters(command.upper(), params)
            parts = [self._format_param_value(arg) for arg in args]
            param_str = self._params(**params)
            if param_str:
                parts.append(param_str)
            response = self._exec(f"{command}({', '.join(parts)})", timeout=timeout)
            if state is not None:
                state.remember(command.upper(), args, params, response)
            return response

    def _select_hub_port(self, command: str = "") -> None:
        """Select this unit's PaHUB port or stop before using a stale port.

        Call while holding ``parent.transaction()`` so selection and the unit
        command cannot be separated by another serial operation.
        """

        state = self._get_hub_state()
        if state is None:
            return
        hub = self.hub if self.hub is not None else self.parent.units["PaHUB"]
        port = self.port
        state.before_select()
        response = hub.disable() if port is None else hub.set_port(port)
        if response != "":
            raise RuntimeError(f"Could not select PaHUB port {port}: {response}")
        time.sleep(0.05)
        state.activate(command)

    def _exec(self, cmd: str, timeout: float | None = None) -> str:
        with self.parent.transaction():
            self._select_hub_port(cmd)
            return self.parent.execute(f">{self.prefix}.{cmd}\n", timeout=timeout)

    def _exec_delayed_read(
        self, cmd: str, delay: int, timeout: float | None = None
    ) -> str:
        with self.parent.transaction():
            self._select_hub_port(cmd)
            return self.parent.execute_delayed_read(
                f">{self.prefix}.{cmd}\n", delay, timeout=timeout
            )

    def _exec_lines(self, cmd: str, timeout: float | None = None) -> list[str]:
        with self.parent.transaction():
            self._select_hub_port(cmd)
            return self.parent.execute_lines(f">{self.prefix}.{cmd}\n", timeout=timeout)

    def _exec_nocrlf(self, cmd: str, timeout: float | None = None) -> str:
        """Send a command without appending CRLF automatically.

        This is useful for commands where sending a trailing newline would
        interfere with subsequent raw data transfers.
        """
        with self.parent.transaction():
            self._select_hub_port(cmd)
            return self.parent.execute_nocrlf(f">{self.prefix}.{cmd}", timeout=timeout)

    def _exec_binary(
        self,
        cmd: str,
        size: int,
        timeout: float | None = None,
        trailer: str = "empty",
        return_frame_count: bool = False,
    ) -> bytes | tuple[bytes, int]:
        """Send a command and read a fixed-size binary payload.

        This is used for commands that return raw bytes (e.g., when a unit
        is configured in a binary/byte format). The command string is sent
        with a trailing newline, then exactly ``size`` bytes are read.
        """
        with self.parent.transaction():
            self._select_hub_port(cmd)
            return self.parent.execute_binary(
                f">{self.prefix}.{cmd}\n",
                size=size,
                timeout=timeout,
                trailer=trailer,
                return_frame_count=return_frame_count,
            )
