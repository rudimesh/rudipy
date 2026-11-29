from __future__ import annotations
from dataclasses import dataclass

from ...core import InfoText, expose_in_info
from .base import BaseUnit


@dataclass
class EnvIIUnit(BaseUnit):
    """Driver for the M5Stack ENVII Unit."""

    prefix: str = "ENVII"

    @expose_in_info()
    def get_temperature(self) -> float:
        """Return the temperature in Celsius."""

        return float(self._call("GetTemperature"))

    @expose_in_info()
    def get_humidity(self) -> float:
        """Return relative humidity in percent."""

        return float(self._call("GetHumidity"))

    @expose_in_info()
    def get_pressure(self) -> float:
        """Return barometric pressure in hPa."""

        # The firmware returns the raw BME280 pressure in Pa.
        return float(self._call("GetPressure")) / 100.0

    def initialize(self) -> str:
        """Initialize the unit."""

        return self._call("Initialize")

    def help(self) -> InfoText:
        """Return information about available helper methods."""

        methods = [
            EnvIIUnit.get_temperature,
            EnvIIUnit.get_humidity,
            EnvIIUnit.get_pressure,
            EnvIIUnit.initialize,
        ]

        lines = ["ENVII unit functions:\n"]
        for method in methods:
            doc = method.__doc__ if method.__doc__ else ""
            name = method.__name__
            lines.append(f"*********** {name}() *********** \n\n {doc}\n\n")

        return InfoText("\n".join(lines))
