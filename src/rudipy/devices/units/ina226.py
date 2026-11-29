from __future__ import annotations
from dataclasses import dataclass

from ...core import InfoText, expose_in_info
from .base import BaseUnit


@dataclass
class INA226Unit(BaseUnit):
    """Driver for the INA226 current and voltage monitor."""

    prefix: str = "INA226"

    def initialize(self) -> str:
        """Initialize the unit."""

        return self._call("Initialize")

    @expose_in_info()
    def get_values(self) -> tuple[float, float] | str:
        """Return bus voltage in mV and current in mA."""

        resp = self._call("GetValues")
        try:
            voltage, current = (part.strip() for part in resp.split(",", 1))
            return float(voltage), float(current)
        except Exception:
            return resp

    def help(self) -> InfoText:
        methods = [INA226Unit.initialize, INA226Unit.get_values]
        lines = ["INA226 functions:\n"]
        for method in methods:
            doc = method.__doc__ if method.__doc__ else ""
            name = method.__name__
            lines.append(f"*********** {name}() *********** \n\n {doc}\n\n")
        return InfoText("\n".join(lines))
