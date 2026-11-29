from __future__ import annotations
from dataclasses import dataclass

from ...core import InfoText, expose_in_info
from .base import BaseUnit


@dataclass
class AMeterUnit(BaseUnit):
    """Driver for the M5Stack AMeter Unit."""

    prefix: str = "AMeter"

    @expose_in_info()
    def get_value_current(self) -> float:
        """Return the measured current."""

        return float(self._call("GetValue", "Current"))

    @expose_in_info()
    def get_value_rawadc(self) -> int:
        """Return the raw ADC value."""

        return int(self._call("GetValue", "RawADC"))

    def initialize(self) -> str:
        """Initialize the unit."""

        return self._call("Initialize")

    def help(self) -> InfoText:
        """Return information about available helper methods."""

        methods = [
            AMeterUnit.get_value_current,
            AMeterUnit.get_value_rawadc,
            AMeterUnit.initialize,
        ]

        lines = ["AMeter unit functions:\n"]
        for method in methods:
            doc = method.__doc__ if method.__doc__ else ""
            name = method.__name__
            lines.append(f"*********** {name}() *********** \n\n {doc}\n\n")

        return InfoText("\n".join(lines))
