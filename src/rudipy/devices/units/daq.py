from __future__ import annotations
from dataclasses import dataclass

from ...core import InfoText, expose_in_info
from .base import BaseUnit


@dataclass
class DAQUnit(BaseUnit):
    """Driver for the Rudicore DAQ virtual unit."""

    prefix: str = "DAQ"

    @staticmethod
    def _digital_state(state: int | bool) -> int:
        if isinstance(state, bool):
            return int(state)
        if isinstance(state, int) and state in (0, 1):
            return state
        raise ValueError("state must be bool or the integer 0 or 1")

    @expose_in_info()
    def get_digital_state(self, port: int) -> int | str:
        """Read digital input state from DAQ port 1 or 2."""

        resp = self._call("GET_DIGITAL_STATE", PORT=port)
        try:
            return int(resp)
        except Exception:
            return resp

    @expose_in_info()
    def set_digital_state(self, port: int, state: int | bool) -> str:
        """Set digital output state on DAQ port 1 or 2."""

        return self._call(
            "SET_DIGITAL_STATE", PORT=port, STATE=self._digital_state(state)
        )

    @expose_in_info()
    def get_analog_voltage(self, port: int) -> float | str:
        """Read analog voltage from DAQ port 1 or 2."""

        resp = self._call("GET_ANALOG_VOLTAGE", PORT=port)
        try:
            return float(resp)
        except Exception:
            return resp

    @expose_in_info()
    def set_analog_voltage(self, port: int, voltage: float) -> str:
        """Set analog output voltage on DAQ port 1 or 2."""

        return self._call("SET_ANALOG_VOLTAGE", PORT=port, VOLTAGE=voltage)

    @expose_in_info()
    def get_photogate(self, port: int) -> int | str:
        """Read photogate state from DAQ port 1 or 2."""

        resp = self._call("GET_PHOTOGATE", PORT=port)
        try:
            return int(resp)
        except Exception:
            return resp

    @expose_in_info()
    def get_force(self) -> float | str:
        """Return the raw GPIO36 ADC value; no force unit or calibration is applied."""

        resp = self._call("GET_FORCE")
        try:
            return float(resp)
        except Exception:
            return resp

    def help(self) -> InfoText:
        methods = [
            DAQUnit.get_digital_state,
            DAQUnit.set_digital_state,
            DAQUnit.get_analog_voltage,
            DAQUnit.set_analog_voltage,
            DAQUnit.get_photogate,
            DAQUnit.get_force,
        ]
        lines = ["DAQ functions:\n"]
        for method in methods:
            doc = method.__doc__ if method.__doc__ else ""
            name = method.__name__
            lines.append(f"*********** {name}() *********** \n\n {doc}\n\n")
        return InfoText("\n".join(lines))
