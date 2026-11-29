from __future__ import annotations
from dataclasses import dataclass

from ...core import InfoText, expose_in_info
from .base import BaseUnit


@dataclass
class GPIOUnit(BaseUnit):
    """Driver for the ESP32 GPIO virtual unit (addr 0xD1).

    Prefix: M5GPIO
    Supported ports: 2, 5, 16, 17, 25, 26
    """

    prefix: str = "M5GPIO"

    _VALID_PORTS = {2, 5, 16, 17, 25, 26}

    @staticmethod
    def _digital_value(value: int | bool) -> int:
        if isinstance(value, bool):
            return int(value)
        if isinstance(value, int) and value in (0, 1):
            return value
        raise ValueError("value must be bool or the integer 0 or 1")

    @expose_in_info()
    def set_value(self, port: int | None = None, value: int | bool | None = None) -> str:
        """Set a GPIO value, reusing an omitted port or value from firmware state."""
        if port is not None and port not in self._VALID_PORTS:
            raise ValueError("Port must be one of 2,5,16,17,25,26")
        v = self._digital_value(value) if value is not None else None
        return self._call("SetValue", PORT=port, VALUE=v)

    @expose_in_info()
    def get_value(self, port: int | None = None) -> int | str:
        """Read a GPIO value, reusing an omitted port from firmware state."""
        if port is not None and port not in self._VALID_PORTS:
            raise ValueError("Port must be one of 2,5,16,17,25,26")
        resp = self._call("GetValue", PORT=port)
        try:
            return int(resp)
        except Exception:
            return resp

    def help(self) -> InfoText:
        methods = [GPIOUnit.set_value, GPIOUnit.get_value]
        lines = ["GPIO functions:\n"]
        for method in methods:
            doc = method.__doc__ if method.__doc__ else ""
            name = method.__name__
            lines.append(f"*********** {name}() *********** \n\n {doc}\n\n")
        return InfoText("\n".join(lines))
