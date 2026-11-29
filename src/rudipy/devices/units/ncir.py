from __future__ import annotations
from dataclasses import dataclass

from ...core import InfoText, expose_in_info
from .base import BaseUnit


@dataclass
class NCirUnit(BaseUnit):
    """Driver for the M5Stack NCIR Unit."""

    prefix: str = "NCir"

    @expose_in_info()
    def get_temperature(self) -> float:
        """Return the measured temperature in Celsius."""

        return float(self._call("GetTemperature"))

    def initialize(self) -> str:
        """Initialize the unit."""

        return self._call("Initialize")

    def help(self) -> InfoText:
        """Return information about available helper methods."""

        methods = [
            NCirUnit.get_temperature,
            NCirUnit.initialize,
        ]

        lines = ["NCIR unit functions:\n"]
        for method in methods:
            doc = method.__doc__ if method.__doc__ else ""
            name = method.__name__
            lines.append(f"*********** {name}() *********** \n\n {doc}\n\n")

        return InfoText("\n".join(lines))
