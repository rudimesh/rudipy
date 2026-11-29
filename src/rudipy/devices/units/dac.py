from __future__ import annotations
from dataclasses import dataclass

from ...core import InfoText, expose_in_info
from .base import BaseUnit


@dataclass
class DACUnit(BaseUnit):
    """Driver for the M5Stack DAC Unit."""

    prefix: str = "DAC"

    @expose_in_info()
    def set_value(self, value: int) -> str:
        """Set the raw DAC value."""

        return self._call("SetValue", value)

    @expose_in_info()
    def set_voltage(self, value: int) -> str:
        """Set the output voltage."""

        return self._call("SetVoltage", value)

    def initialize(self) -> str:
        """Initialize the unit."""

        return self._call("Initialize")

    def help(self) -> InfoText:
        """Return information about available helper methods."""

        methods = [
            DACUnit.set_value,
            DACUnit.set_voltage,
            DACUnit.initialize,
        ]

        lines = ["DAC unit functions:\n"]
        for method in methods:
            doc = method.__doc__ if method.__doc__ else ""
            name = method.__name__
            lines.append(f"*********** {name}() *********** \n\n {doc}\n\n")

        return InfoText("\n".join(lines))
