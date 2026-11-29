from __future__ import annotations
from dataclasses import dataclass
from numbers import Real

from ...core import InfoText, expose_in_info
from .base import BaseUnit


@dataclass
class RollerUnit(BaseUnit):
    """Driver for the M5Stack Roller unit."""

    prefix: str = "Roller"

    def set_mode(self, mode: int | None = None) -> str:
        """Set the raw Roller mode, or reapply the stored mode when omitted."""

        return self._call("SetMode", MODE=mode)

    def set_speed(self, speed: int | None = None) -> str:
        """Set the raw Roller speed, or reapply the stored value when omitted."""

        return self._call("SetSpeed", SPEED=speed)

    def set_pos(self, pos: int | None = None) -> str:
        """Set the raw Roller position, or reapply the stored value when omitted."""

        return self._call("SetPos", POS=pos)

    def set_output(self, output: int | None = None) -> str:
        """Set the raw Roller output, or reapply the stored value when omitted."""

        return self._call("SetOutput", OUTPUT=output)

    def get_raw_speed(self) -> int:
        """Return the raw Roller speed value."""

        return int(self._call("GetSpeed"))

    def get_raw_pos(self) -> int:
        """Return the raw Roller position value."""

        return int(self._call("GetPos"))

    def get_sys_status(self) -> int:
        """Return the Roller system status."""

        return int(self._call("GetSysStatus"))

    def get_error_code(self) -> int:
        """Return the Roller error code."""

        return int(self._call("GetErrorCode"))

    def get_output_status(self) -> int:
        """Return the Roller output status."""

        return int(self._call("GetOutputStatus"))

    # ------------------------------------------------------------------
    # User friendly helper methods
    # ------------------------------------------------------------------
    @staticmethod
    def _motion_target(value: float, name: str, minimum: int, maximum: int) -> int:
        """Validate a user target before converting it to hundredths."""

        if isinstance(value, bool) or not isinstance(value, Real):
            raise TypeError(f"{name} must be a real number")
        # Comparing before multiplication also rejects NaN, infinity and huge
        # integers without overflowing during conversion to the wire format.
        if not minimum / 100 <= value <= maximum / 100:
            raise ValueError(
                f"{name} must be finite and between {minimum / 100} and {maximum / 100}"
            )
        target = int(value * 100)
        if not minimum <= target <= maximum:
            raise ValueError(f"{name} is outside the supported raw target range")
        return target

    def _start_motion(self, mode: int, target: int) -> str:
        """Disable output, configure the target, then enable output."""

        target_setter = self.set_pos if mode == 2 else self.set_speed
        for setter, value, command in (
            (self.set_output, 0, "SetOutput(0)"),
            (self.set_mode, mode, f"SetMode({mode})"),
            (target_setter, target, f"{'SetPos' if mode == 2 else 'SetSpeed'}({target})"),
        ):
            response = setter(value)
            if response.strip():
                return f"Roller.{command} failed: {response}"
        response = self.set_output(1)
        if response.strip():
            return f"Roller.SetOutput(1) failed: {response}"
        return response

    @expose_in_info()
    def go_to_position(self, position: float) -> str:
        """Move the motor to the specified (absolute!) angle in degrees.

        Parameters
        ----------
        position:
            Absolute angle target position in degrees. The system supports
            absolute positions beyond a single revolution. For example, if
            started at 0°, specifying a position of 720° will cause the motor
            to perform two full rotations.
            Supported range: -21474836.48 to 21474836.47 degrees.

        The target is validated before sending commands. Output is disabled
        while changing mode and target, then enabled again. An error response
        stops the sequence and identifies the failed command.
        """

        target = self._motion_target(position, "Position", -2147483648, 2147483647)
        return self._start_motion(2, target)

    @expose_in_info()
    def spin_at_speed(self, speed: float) -> str:
        """Let the motor rotate at a constant speed, specified in revolutions per minute.

        Parameters
        ----------
        speed:
            Target speed in revolutions per minute, between -1200 and 1200.

        The target is validated before sending commands. Output is disabled
        while changing mode and target, then enabled again. An error response
        stops the sequence and identifies the failed command.

        !!! Warning !!!
        ---------------
        Be aware: running the motor in constant speed mode will still increase
        the internal position value by 360 degrees for each full turn. If, for
        instance, go_to_position(0) is called afterwards, the motor must rotate
        back across all accumulated turns, which can result in an unexpected
        and lengthy return movement.
        """

        target = self._motion_target(speed, "Speed", -120000, 120000)
        return self._start_motion(1, target)

    @expose_in_info()
    def deactivate_motor(self) -> str:
        """Disable the motor output and return the firmware response.

        Parameters
        ----------
        None

        """

        return self.set_output(0)

    @expose_in_info()
    def activate_motor(self) -> str:
        """Enable the motor output and return the firmware response.

        Parameters
        ----------
        None

        !!! Warning !!!
        ---------------
        If the motor was previously in speed or position mode with a target
        set, reactivating the motor will immediately resume motion.
        """

        return self.set_output(1)

    @expose_in_info()
    def get_position(self) -> float:
        """Return the current absolute position in degrees."""

        return self.get_raw_pos() / 100

    @expose_in_info()
    def get_speed(self) -> float:
        """Return the current speed in RPM."""

        return self.get_raw_speed() / 100

    def help(self) -> InfoText:
        """Return information about the Roller unit's helper methods."""

        methods = [
            RollerUnit.go_to_position,
            RollerUnit.spin_at_speed,
            RollerUnit.deactivate_motor,
            RollerUnit.activate_motor,
            RollerUnit.get_position,
            RollerUnit.get_speed,
            RollerUnit.set_mode,
            RollerUnit.set_speed,
            RollerUnit.set_pos,
            RollerUnit.set_output,
            RollerUnit.get_raw_speed,
            RollerUnit.get_raw_pos,
            RollerUnit.get_sys_status,
            RollerUnit.get_error_code,
            RollerUnit.get_output_status,
        ]

        lines = ["Roller unit functions:\n"]
        for method in methods:
            doc = method.__doc__ if method.__doc__ else ""
            name = method.__name__
            lines.append(f"*********** {name}() *********** \n\n {doc}\n\n")

        return InfoText("\n".join(lines))
