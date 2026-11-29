from __future__ import annotations
from dataclasses import dataclass

from ...core import InfoText, expose_in_info
from .base import BaseUnit


@dataclass
class BMM150Unit(BaseUnit):
    """Driver for the internal BMM150 magnetometer."""

    prefix: str = "BMM150"

    def calibrate(self) -> str:
        """Calibrate the sensor."""

        return self._call("Calibrate", timeout=15.0)

    @expose_in_info()
    def get_value_x(self) -> float:
        """Return magnetic field strength along the X axis."""

        return float(self._call("GetValue", "X"))

    @expose_in_info()
    def get_value_y(self) -> float:
        """Return magnetic field strength along the Y axis."""

        return float(self._call("GetValue", "Y"))

    @expose_in_info()
    def get_value_z(self) -> float:
        """Return magnetic field strength along the Z axis."""

        return float(self._call("GetValue", "Z"))

    @expose_in_info()
    def get_angle(self) -> float:
        """Return the magnetic heading angle."""

        return float(self._call("GetValue", "Angle"))

    def help(self) -> InfoText:
        """Return information about available helper methods."""

        methods = [
            BMM150Unit.calibrate,
            BMM150Unit.get_value_x,
            BMM150Unit.get_value_y,
            BMM150Unit.get_value_z,
            BMM150Unit.get_angle,
        ]

        lines = ["Internal magnetometer functions:\n"]
        for method in methods:
            doc = method.__doc__ if method.__doc__ else ""
            name = method.__name__
            lines.append(f"*********** {name}() *********** \n\n {doc}\n\n")

        return InfoText("\n".join(lines))
