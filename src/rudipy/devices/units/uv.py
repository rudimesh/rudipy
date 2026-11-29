from __future__ import annotations
from dataclasses import dataclass

from ...core import InfoText, expose_in_info
from .base import BaseUnit


@dataclass
class UVUnit(BaseUnit):
    """Driver for the LTR390 UV and ambient light sensor."""

    prefix: str = "UV"

    def initialize(self) -> str:
        """Initialize the unit."""

        return self._call("Initialize")

    @expose_in_info()
    def get_als(self) -> float | str:
        """Return ambient light in lux."""

        resp = self._call("GetALS")
        try:
            return float(resp)
        except Exception:
            return resp

    @expose_in_info()
    def get_uvs(self) -> float | str:
        """Return UV index."""

        resp = self._call("GetUVS")
        try:
            return float(resp)
        except Exception:
            return resp

    def help(self) -> InfoText:
        methods = [UVUnit.initialize, UVUnit.get_als, UVUnit.get_uvs]
        lines = ["UV functions:\n"]
        for method in methods:
            doc = method.__doc__ if method.__doc__ else ""
            name = method.__name__
            lines.append(f"*********** {name}() *********** \n\n {doc}\n\n")
        return InfoText("\n".join(lines))
