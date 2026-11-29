from __future__ import annotations
from dataclasses import dataclass

from ...core import InfoText, expose_in_info
from .base import BaseUnit


@dataclass
class JoystickUnit(BaseUnit):
    """Driver for the M5Stack Joystick Unit."""

    prefix: str = "Joystick"

    def initialize(self) -> str:
        """Initialize the unit."""

        return self._call("Initialize")

    @expose_in_info()
    def get_value_x(self) -> int:
        """Return the X-axis value."""

        return int(self._call("GetValue", "X"))

    @expose_in_info()
    def get_value_y(self) -> int:
        """Return the Y-axis value."""

        return int(self._call("GetValue", "Y"))

    @expose_in_info()
    def get_value_button(self) -> int:
        """Return the button state."""

        return int(self._call("GetValue", "Button"))

    @expose_in_info()
    def get_values(self) -> tuple[int, int, int]:
        """Return X-axis, Y-axis and button values."""

        resp = self._call("GetValues")
        return self._fixed_values(resp, 3, int, "Joystick values")  # type: ignore[return-value]

    def help(self) -> InfoText:
        """Return information about available helper methods."""

        methods = [
            JoystickUnit.initialize,
            JoystickUnit.get_value_x,
            JoystickUnit.get_value_y,
            JoystickUnit.get_value_button,
            JoystickUnit.get_values,
        ]

        lines = ["Joystick unit functions:\n"]
        for method in methods:
            doc = method.__doc__ if method.__doc__ else ""
            name = method.__name__
            lines.append(f"*********** {name}() *********** \n\n {doc}\n\n")

        return InfoText("\n".join(lines))
