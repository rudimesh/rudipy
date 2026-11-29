from __future__ import annotations
from dataclasses import dataclass

from ...core import InfoText, expose_in_info
from .base import BaseUnit


@dataclass
class ADCUnit(BaseUnit):
    """Driver for the M5Stack ADC Unit."""

    prefix: str = "ADC"

    @expose_in_info()
    def get_value(self) -> float:
        """Return the ADC reading as a floating point value."""

        return float(self._call("GetValue"))

    @expose_in_info()
    def get_ntc_temp(self) -> float:
        """Return the temperature from the onboard NTC sensor."""

        return float(self._call("GetNTCTemp"))

    def configure(
        self, gain: int | None = None, sampling_rate: int | None = None
    ) -> str:
        """Configure gain and sampling rate."""

        return self._call("Configure", GAIN=gain, SAMPLINGRATE=sampling_rate)

    def initialize(self) -> str:
        """Initialize the unit."""

        return self._call("Initialize")

    def help(self) -> InfoText:
        """Return information about available helper methods."""

        methods = [
            ADCUnit.get_value,
            ADCUnit.get_ntc_temp,
            ADCUnit.configure,
            ADCUnit.initialize,
        ]

        lines = ["ADC unit functions:\n"]
        for method in methods:
            doc = method.__doc__ if method.__doc__ else ""
            name = method.__name__
            lines.append(f"*********** {name}() *********** \n\n {doc}\n\n")

        return InfoText("\n".join(lines))
