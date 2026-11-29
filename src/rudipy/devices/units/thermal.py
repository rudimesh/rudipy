from __future__ import annotations
from dataclasses import dataclass

from ...core import InfoText, expose_in_info
from .base import BaseUnit


@dataclass
class ThermalUnit(BaseUnit):
    """Driver for the M5Stack Thermal Unit (MLX90640)."""

    prefix: str = "MLX90640"

    @expose_in_info()
    def get_image(self) -> bytes:
        """Return 768 colour indices for the fixed 24--35 °C display range."""

        return self._exec_binary(
            "Get_Image()", 768, timeout=15, trailer="frame_count"
        )  # type: ignore[return-value]

    @expose_in_info()
    def get_frame(self) -> tuple[bytes, int]:
        """Return thermal colour indices together with the firmware frame number."""

        return self._exec_binary(
            "Get_Image()",
            768,
            timeout=15,
            trailer="frame_count",
            return_frame_count=True,
        )  # type: ignore[return-value]

    def help(self) -> InfoText:
        """Return information about available helper methods."""

        methods = [
            ThermalUnit.get_image,
            ThermalUnit.get_frame,
        ]

        lines = ["Thermal unit functions:\n"]
        for method in methods:
            doc = method.__doc__ if method.__doc__ else ""
            name = method.__name__
            lines.append(f"*********** {name}() *********** \n\n {doc}\n\n")

        return InfoText("\n".join(lines))
