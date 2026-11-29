from __future__ import annotations
from dataclasses import dataclass

from ...core import InfoText, expose_in_info
from .base import BaseUnit


@dataclass
class GP8403Unit(BaseUnit):
    """Driver for the M5Stack GP8403 DAC Unit."""

    prefix: str = "GP8403"

    @expose_in_info()
    def set_value(self, value: int) -> str:
        """Set the raw DAC value."""

        return self._call("SetValue", value)

    @expose_in_info()
    def set_voltage(self, value: int) -> str:
        """Set the output voltage."""

        return self._call("SetVoltage", value)

    @expose_in_info()
    def set_channel(self, channel: int) -> str:
        """Select the active channel."""

        return self._call("SetChannel", channel)

    @expose_in_info()
    def set_voltage_range(self, value: int) -> str:
        """Set the output voltage range."""

        return self._call("SetVoltageRange", value)

    def initialize(self) -> str:
        """Initialize the unit."""

        return self._call("Initialize")

    def help(self) -> InfoText:
        """Return information about available helper methods."""

        methods = [
            GP8403Unit.set_value,
            GP8403Unit.set_voltage,
            GP8403Unit.set_channel,
            GP8403Unit.set_voltage_range,
            GP8403Unit.initialize,
        ]

        lines = ["GP8403 unit functions:\n"]
        for method in methods:
            doc = method.__doc__ if method.__doc__ else ""
            name = method.__name__
            lines.append(f"*********** {name}() *********** \n\n {doc}\n\n")

        return InfoText("\n".join(lines))
