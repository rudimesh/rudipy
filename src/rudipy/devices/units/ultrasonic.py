from __future__ import annotations
from dataclasses import dataclass

from ...core import InfoText, expose_in_info
from .base import BaseUnit


@dataclass
class UltraSonicUnit(BaseUnit):
    """Driver for the M5Stack Ultrasonic Unit."""

    prefix: str = "UltraSonic"

    @expose_in_info()
    def get_distance(self) -> float:
        """Return the measured distance in centimetres."""

        return float(self._call("GetValue", "Distance"))

    def help(self) -> InfoText:
        """Return information about available helper methods."""

        methods = [
            UltraSonicUnit.get_distance,
        ]

        lines = ["Ultrasonic unit functions:\n"]
        for method in methods:
            doc = method.__doc__ if method.__doc__ else ""
            name = method.__name__
            lines.append(f"*********** {name}() *********** \n\n {doc}\n\n")

        return InfoText("\n".join(lines))
