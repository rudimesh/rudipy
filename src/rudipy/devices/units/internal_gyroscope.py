from __future__ import annotations
from dataclasses import dataclass

from ...core import InfoText, expose_in_info
from .base import BaseUnit


@dataclass
class GyroscopeUnit(BaseUnit):
    """Driver for the internal gyroscope."""

    prefix: str = "MPU6886"

    def initialize(self) -> str:
        """Initialize the sensor."""

        return self._call("Initialize")

    def configure(self, scale_factor: str) -> str:
        """Configure gyroscope full-scale range."""

        if scale_factor not in ("250dps", "500dps", "1000dps", "2000dps"):
            raise ValueError(
                "Scale factor must be one of 250dps, 500dps, 1000dps, 2000dps"
            )
        return self._call("ConfigureGyroscope", SCALEFACTOR=scale_factor)

    def acquire_to_buffer(
        self,
        measuring_interval: int | None = None,
        sampling_rate: int | None = None,
    ) -> int | str:
        """Acquire gyroscope readings into the firmware buffer."""

        resp = self._call(
            "AcquireToGyroscopeBuffer",
            timeout=1000,
            MEASURINGINTERVAL=measuring_interval,
            SAMPLINGRATE=sampling_rate,
        )
        try:
            return int(resp)
        except Exception:
            return resp

    def get_buffer(self) -> list[str]:
        """Return buffered gyroscope readings."""

        return self._exec_lines("GetGyroscopeBuffer()")

    def get_value_x(self) -> float:
        """Return angular velocity on the X axis."""

        return self.get_values()[0]

    def get_value_y(self) -> float:
        """Return angular velocity on the Y axis."""

        return self.get_values()[1]

    def get_value_z(self) -> float:
        """Return angular velocity on the Z axis."""

        return self.get_values()[2]

    @expose_in_info()
    def get_values(self) -> tuple[float, float, float]:
        """Return angular velocity for all axes."""

        resp = self._call("GetGyroscopeValues")
        return self._fixed_values(resp, 3, float, "gyroscope values")  # type: ignore[return-value]

    def help(self) -> InfoText:
        """Return information about available helper methods."""

        methods = [
            GyroscopeUnit.initialize,
            GyroscopeUnit.get_value_x,
            GyroscopeUnit.get_value_y,
            GyroscopeUnit.get_value_z,
            GyroscopeUnit.get_values,
            GyroscopeUnit.configure,
            GyroscopeUnit.acquire_to_buffer,
            GyroscopeUnit.get_buffer,
        ]

        lines = ["Internal gyroscope functions:\n"]
        for method in methods:
            doc = method.__doc__ if method.__doc__ else ""
            name = method.__name__
            lines.append(f"*********** {name}() *********** \n\n {doc}\n\n")

        return InfoText("\n".join(lines))
