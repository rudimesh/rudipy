from __future__ import annotations
from dataclasses import dataclass

from ...core import InfoText, expose_in_info
from .base import BaseUnit


@dataclass
class ColorUnit(BaseUnit):
    """Driver for the M5Stack Color Unit."""

    prefix: str = "Color"

    @expose_in_info()
    def get_value_red(self) -> int:
        """Return the red channel value."""
        return int(self._call("GetValue", "Red"))

    @expose_in_info()
    def get_value_green(self) -> int:
        """Return the green channel value."""
        return int(self._call("GetValue", "Green"))

    @expose_in_info()
    def get_value_blue(self) -> int:
        """Return the blue channel value."""
        return int(self._call("GetValue", "Blue"))

    @expose_in_info()
    def get_value_clear(self) -> int:
        """Return the clear channel value."""
        return int(self._call("GetValue", "Clear"))

    @expose_in_info()
    def get_values(self) -> tuple[int, int, int, int]:
        """Return red, green, blue and clear channel values."""
        resp = self._call("GetValues")
        return self._fixed_values(resp, 4, int, "Color values")  # type: ignore[return-value]

    def configure(
        self, gain: int | None = None, integration_time: int | None = None
    ) -> str:
        """Configure gain and integration time."""

        return self._call("Configure", GAIN=gain, INTEGRATIONTIME=integration_time)

    def initialize(self) -> str:
        """Initialize the unit."""

        return self._call("Initialize")

    def help(self) -> InfoText:
        """Return information about available helper methods."""

        methods = [
            ColorUnit.get_value_red,
            ColorUnit.get_value_green,
            ColorUnit.get_value_blue,
            ColorUnit.get_value_clear,
            ColorUnit.get_values,
            ColorUnit.configure,
            ColorUnit.initialize,
        ]

        lines = ["Color unit functions:\n"]
        for method in methods:
            doc = method.__doc__ if method.__doc__ else ""
            name = method.__name__
            lines.append(f"*********** {name}() *********** \n\n {doc}\n\n")

        return InfoText("\n".join(lines))
