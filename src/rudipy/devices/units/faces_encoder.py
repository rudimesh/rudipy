from __future__ import annotations
from dataclasses import dataclass

from ...core import InfoText, expose_in_info
from .base import BaseUnit


@dataclass
class FacesEncoderUnit(BaseUnit):
    """Driver for the M5Stack Faces Encoder module."""

    prefix: str = "FacesEncoder"

    def initialize(self) -> str:
        """Initialize the unit."""

        return self._call("Initialize")

    @expose_in_info()
    def get_value_encoder(self) -> int:
        """Return the encoder increment value."""

        return int(self._call("GetValue", "Encoder"))

    @expose_in_info()
    def get_value_button(self) -> int:
        """Return the button state."""

        return int(self._call("GetValue", "Button"))

    @expose_in_info()
    def set_led(self, index: int, r: int, g: int, b: int) -> str:
        """Set an LED color.

        Parameters
        ----------
        index:
            Index of the LED (0-11).
        r:
            Red value (0-255).
        g:
            Green value (0-255).
        b:
            Blue value (0-255).
        """

        return self._call("SetLED", INDEX=index, R=r, G=g, B=b)

    def help(self) -> InfoText:
        """Return information about available helper methods."""

        methods = [
            FacesEncoderUnit.initialize,
            FacesEncoderUnit.get_value_encoder,
            FacesEncoderUnit.get_value_button,
            FacesEncoderUnit.set_led,
        ]

        lines = ["Faces encoder functions:\n"]
        for method in methods:
            doc = method.__doc__ if method.__doc__ else ""
            name = method.__name__
            lines.append(f"*********** {name}() *********** \n\n {doc}\n\n")

        return InfoText("\n".join(lines))
