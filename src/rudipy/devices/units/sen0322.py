from __future__ import annotations
from dataclasses import dataclass
from math import isfinite

from ...core import InfoText, expose_in_info
from .base import BaseUnit


@dataclass
class SEN0322Unit(BaseUnit):
    """Driver for the SEN0322 oxygen sensor."""

    prefix: str = "SEN0322"

    @expose_in_info(level="expert")
    def get_value(self, average_sample: int = 1) -> float | str:
        """Return oxygen concentration percentage."""

        resp = self._call("GetValue", AVERAGESAMPLE=average_sample)
        try:
            return float(resp)
        except Exception:
            return resp

    @expose_in_info(level="expert")
    def calibrate(self, oxygen_concentration: float = 20.9) -> str:
        """Calibrate against a known oxygen concentration from 0.1 to 25 %vol."""

        if isinstance(oxygen_concentration, bool):
            raise TypeError("oxygen_concentration must be a finite number from 0.1 to 25")
        try:
            concentration = float(oxygen_concentration)
        except (TypeError, ValueError) as exc:
            raise ValueError(
                "oxygen_concentration must be a finite number from 0.1 to 25"
            ) from exc
        if not isfinite(concentration) or not 0.1 <= concentration <= 25.0:
            raise ValueError("oxygen_concentration must be a finite number from 0.1 to 25")
        return self._call("Calibrate", OXYGENCONCENTRATION=concentration)

    def help(self) -> InfoText:
        methods = [SEN0322Unit.get_value, SEN0322Unit.calibrate]
        lines = ["SEN0322 functions:\n"]
        for method in methods:
            doc = method.__doc__ if method.__doc__ else ""
            name = method.__name__
            lines.append(f"*********** {name}() *********** \n\n {doc}\n\n")
        return InfoText("\n".join(lines))
