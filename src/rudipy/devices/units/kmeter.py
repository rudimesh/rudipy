from __future__ import annotations
from dataclasses import dataclass

from ...core import InfoText, expose_in_info
from .base import BaseUnit


@dataclass
class KMeterUnit(BaseUnit):
    """Driver for the M5Stack KMeter Unit."""

    prefix: str = "KMeter"

    @expose_in_info()
    def get_temperature(self) -> float:
        """Return temperature from the K-type probe."""

        return float(self._call("GetValue", "Temperature"))

    @expose_in_info()
    def get_internal_temperature(self) -> float:
        """Return the internal sensor temperature."""

        return float(self._call("GetValue", "InternalTemperature"))

    def help(self) -> InfoText:
        """Return information about available helper methods."""

        methods = [
            KMeterUnit.get_temperature,
            KMeterUnit.get_internal_temperature,
        ]

        lines = ["KMeter unit functions:\n"]
        for method in methods:
            doc = method.__doc__ if method.__doc__ else ""
            name = method.__name__
            lines.append(f"*********** {name}() *********** \n\n {doc}\n\n")

        return InfoText("\n".join(lines))
