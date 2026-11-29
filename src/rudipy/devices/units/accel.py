from __future__ import annotations
from dataclasses import dataclass

from ...core import InfoText, expose_in_info
from .base import BaseUnit


@dataclass
class AccelUnit(BaseUnit):
    """Driver for the M5Stack ACCEL Unit based on the ADXL345."""

    prefix: str = "ADXL345"

    def initialize(self) -> str:
        """Initialize the unit."""

        return self._call("Initialize")

    @expose_in_info()
    def get_value_x(self) -> float:
        """Return the acceleration on the X axis."""
        return float(self._call("GetValue", "X"))

    @expose_in_info()
    def get_value_y(self) -> float:
        """Return the acceleration on the Y axis."""
        return float(self._call("GetValue", "Y"))

    @expose_in_info()
    def get_value_z(self) -> float:
        """Return the acceleration on the Z axis."""
        return float(self._call("GetValue", "Z"))

    @expose_in_info()
    def get_values(self) -> tuple[float, float, float]:
        """Return the acceleration for X, Y and Z axes."""
        resp = self._call("GetValues")
        return self._fixed_values(resp, 3, float, "ACCEL values")  # type: ignore[return-value]

    def help(self) -> InfoText:
        """Return information about available helper methods."""

        methods = [
            AccelUnit.initialize,
            AccelUnit.get_value_x,
            AccelUnit.get_value_y,
            AccelUnit.get_value_z,
            AccelUnit.get_values,
        ]

        lines = ["Accel unit functions:\n"]
        for method in methods:
            doc = method.__doc__ if method.__doc__ else ""
            name = method.__name__
            lines.append(f"*********** {name}() *********** \n\n {doc}\n\n")

        return InfoText("\n".join(lines))
