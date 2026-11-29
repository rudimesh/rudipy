from __future__ import annotations
from dataclasses import dataclass

from ...utils.logger import logger
from ...core import InfoText, expose_in_info
from .base import BaseUnit


@dataclass
class ExtEncoderUnit(BaseUnit):
    """Driver for the M5Stack Ext Encoder unit."""

    prefix: str = "ExtEncoder"

    # ------------------------------------------------------------------
    # Low level command wrappers
    # ------------------------------------------------------------------

    @expose_in_info()
    def get_encoder_value(self) -> int:
        """Return the encoder value."""

        return int(self._call("GetEncoder"))

    @expose_in_info()
    def get_meter(self, string: bool = False) -> int | str:
        """Return the travelled distance.

        Parameters
        ----------
        string:
            If ``True``, return the meter value including unit as a string.
            Otherwise return the raw integer value.
        """

        if string:
            return self._call("GetMeter", "String")
        return int(self._call("GetMeter"))

    def set_perimeter(self, perimeter: int) -> str:
        """Set the wheel perimeter in millimeters."""

        return self._call("SetPerimeter", PERIMETER=perimeter)

    def get_perimeter(self) -> int:
        """Return the wheel perimeter in millimeters."""

        return int(self._call("GetPerimeter"))

    def set_pulse_per_round(self, ppr: int) -> str:
        """Set the number of pulses per round."""

        return self._call("SetPulsePerRound", PULSEPERROUND=ppr)

    def get_pulse_per_round(self) -> int:
        """Return the number of pulses per round."""

        return int(self._call("GetPulsePerRound"))

    def set_z_trigger_mode(self, mode: int) -> str:
        """Set the Z trigger mode (0-2)."""

        return self._call("SetZTriggerMode", MODE=mode)

    @expose_in_info()
    def reset(self) -> str:
        """Reset the unit."""

        return self._call("Reset")

    @expose_in_info()
    def get_turns(self) -> int:
        """Return the number of turns."""

        return int(self._call("GetTurns"))

    def set_turns(self, turns: int) -> str:
        """Set the number of turns."""

        return self._call("SetTurns", TURNS=turns)

    def get_firmware(self) -> int:
        """Return the firmware version."""

        return int(self._call("GetFirmware"))

    def get_i2c_address(self) -> int:
        """Return the I2C address of the unit."""

        return int(self._call("GetI2CAddress"))

    def initialize(self) -> str:
        """Initialize the unit."""

        return self._call("Initialize")

    # ------------------------------------------------------------------
    # Helper
    # ------------------------------------------------------------------
    def help(self) -> InfoText:
        """Return information about available helper methods."""

        methods = [
            ExtEncoderUnit.get_encoder_value,
            ExtEncoderUnit.get_meter,
            ExtEncoderUnit.set_perimeter,
            ExtEncoderUnit.get_perimeter,
            ExtEncoderUnit.set_pulse_per_round,
            ExtEncoderUnit.get_pulse_per_round,
            ExtEncoderUnit.set_z_trigger_mode,
            ExtEncoderUnit.reset,
            ExtEncoderUnit.get_turns,
            ExtEncoderUnit.set_turns,
            ExtEncoderUnit.get_firmware,
            ExtEncoderUnit.get_i2c_address,
            ExtEncoderUnit.initialize,
        ]

        lines = ["ExtEncoder unit functions:\n"]
        for method in methods:
            doc = method.__doc__ if method.__doc__ else ""
            name = method.__name__
            lines.append(f"*********** {name}() *********** \n\n {doc}\n\n")

        return InfoText("\n".join(lines))
