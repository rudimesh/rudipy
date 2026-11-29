from __future__ import annotations
from dataclasses import dataclass

from ...core import InfoText
from .base import BaseUnit


@dataclass
class PbHUBUnit(BaseUnit):
    """Driver for the M5Stack PbHUB Unit."""

    prefix: str = "PbHUB"

    def initialize(self) -> str:
        """Initialize the unit."""

        return self._call("Initialize")

    def analog_read(self, port: int | None = None) -> int:
        """Read an analog value."""

        return int(self._call("AnalogRead", PORT=port))

    def digital_read(self, port: int | None = None, dataline: str | None = None) -> int:
        """Read a digital value."""

        return int(self._call("DigitalRead", PORT=port, DATALINE=dataline))

    def analog_write(
        self,
        port: int | None = None,
        dataline: str | None = None,
        value: int | None = None,
    ) -> str:
        """Write an analog value."""

        return self._call("AnalogWrite", PORT=port, DATALINE=dataline, VALUE=value)

    def digital_write(
        self,
        port: int | None = None,
        dataline: str | None = None,
        value: int | None = None,
    ) -> str:
        """Write a digital value."""

        return self._call("DigitalWrite", PORT=port, DATALINE=dataline, VALUE=value)

    def help(self) -> InfoText:
        """Return information about available helper methods."""

        methods = [
            PbHUBUnit.initialize,
            PbHUBUnit.analog_read,
            PbHUBUnit.digital_read,
            PbHUBUnit.analog_write,
            PbHUBUnit.digital_write,
        ]

        lines = ["PbHUB unit functions:\n"]
        for method in methods:
            doc = method.__doc__ if method.__doc__ else ""
            name = method.__name__
            lines.append(f"*********** {name}() *********** \n\n {doc}\n\n")

        return InfoText("\n".join(lines))
