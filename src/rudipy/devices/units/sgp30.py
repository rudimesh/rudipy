from __future__ import annotations
from dataclasses import dataclass

from ...core import InfoText, expose_in_info
from .base import BaseUnit


@dataclass
class SGP30Unit(BaseUnit):
    """Driver for the M5Stack SGP30 gas sensor Unit."""

    prefix: str = "SGP30"

    def initialize(self) -> str:
        """Initialize the sensor."""

        return self._call("Initialize")

    @expose_in_info()
    def tvoc(self) -> int:
        """Return the total volatile organic compound level."""

        return int(self._call("TVOC"))

    @expose_in_info()
    def eco2(self) -> int:
        """Return the equivalent CO2 level."""

        return int(self._call("ECO2"))

    def baseline_tvoc(self) -> int:
        """Return the baseline value for TVOC."""

        return int(self._call("Baseline-TVOC"))

    def baseline_eco2(self) -> int:
        """Return the baseline value for eCO2."""

        return int(self._call("Baseline-ECO2"))

    @expose_in_info()
    def h2(self) -> int:
        """Return the raw H2 signal; this is not a concentration or ppm value."""

        return int(self._call("H2"))

    @expose_in_info()
    def ethanol(self) -> int:
        """Return the raw ethanol signal; this is not a concentration or ppm value."""

        return int(self._call("ETHANOL"))

    def help(self) -> InfoText:
        """Return information about available helper methods."""

        methods = [
            SGP30Unit.initialize,
            SGP30Unit.tvoc,
            SGP30Unit.eco2,
            SGP30Unit.baseline_tvoc,
            SGP30Unit.baseline_eco2,
            SGP30Unit.h2,
            SGP30Unit.ethanol,
        ]

        lines = ["SGP30 unit functions:\n"]
        for method in methods:
            doc = method.__doc__ if method.__doc__ else ""
            name = method.__name__
            lines.append(f"*********** {name}() *********** \n\n {doc}\n\n")

        return InfoText("\n".join(lines))
