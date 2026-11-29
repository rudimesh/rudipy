from __future__ import annotations
from dataclasses import dataclass

from ...core import InfoText, expose_in_info
from .base import BaseUnit


@dataclass
class ScalesUnit(BaseUnit):
    """Driver for the M5Stack Scales Unit."""

    prefix: str = "Scales"

    def initialize(self) -> str:
        """Initialize the unit."""

        return self._call("Initialize")

    @expose_in_info()
    def get_weight(self) -> float:
        """Return the current weight measurement."""

        return float(self._call("GetValue", "Weight"))

    @expose_in_info()
    def get_gap_value(self) -> float:
        """Return the configured gap value."""

        return float(self._call("GetValue", "GapValue"))

    @expose_in_info()
    def get_raw_adc(self) -> float:
        """Return the raw ADC reading."""

        return float(self._call("GetValue", "RawADC"))

    @expose_in_info()
    def get_values(self) -> tuple[float, float, float]:
        """Return weight, gap and raw ADC values."""

        resp = self._call("GetValues")
        return self._fixed_values(resp, 3, float, "Scales values")  # type: ignore[return-value]

    def set_gap(self, gap: float) -> str:
        """Set the gap calibration value."""

        return self._call("SetValue", GAP=gap)

    @expose_in_info()
    def tare(self) -> str:
        """Zero the scale."""

        return self._call("Tare")

    def help(self) -> InfoText:
        """Return information about available helper methods."""

        methods = [
            ScalesUnit.initialize,
            ScalesUnit.get_weight,
            ScalesUnit.get_gap_value,
            ScalesUnit.get_raw_adc,
            ScalesUnit.get_values,
            ScalesUnit.set_gap,
            ScalesUnit.tare,
        ]

        lines = ["Scales unit functions:\n"]
        for method in methods:
            doc = method.__doc__ if method.__doc__ else ""
            name = method.__name__
            lines.append(f"*********** {name}() *********** \n\n {doc}\n\n")

        return InfoText("\n".join(lines))
