from __future__ import annotations
from dataclasses import dataclass

from ...core import InfoText, expose_in_info
from .base import BaseUnit


@dataclass
class AccelerometerUnit(BaseUnit):
    """Driver for the internal accelerometer."""

    prefix: str = "MPU6886"

    def initialize(self) -> str:
        """Initialize the sensor."""

        return self._call("Initialize")

    def configure(self, scale_factor: str) -> str:
        """Configure accelerometer full-scale range."""

        if scale_factor not in ("2g", "4g", "8g", "16g"):
            raise ValueError("Scale factor must be one of 2g, 4g, 8g, 16g")
        return self._call("ConfigureAccelerometer", SCALEFACTOR=scale_factor)

    def acquire_to_buffer(
        self,
        measuring_interval: int | None = None,
        sampling_rate: int | None = None,
    ) -> int | str:
        """Acquire accelerometer readings into the firmware buffer."""

        resp = self._call(
            "AcquireToAccelerometerBuffer",
            timeout=1000,
            MEASURINGINTERVAL=measuring_interval,
            SAMPLINGRATE=sampling_rate,
        )
        try:
            return int(resp)
        except Exception:
            return resp

    def get_buffer(self) -> list[str]:
        """Return buffered accelerometer readings."""

        return self._exec_lines("GetAccelerometerBuffer()")

    def get_value_x(self) -> float:
        """Return acceleration on the X axis."""

        return self.get_values()[0]

    def get_value_y(self) -> float:
        """Return acceleration on the Y axis."""

        return self.get_values()[1]

    def get_value_z(self) -> float:
        """Return acceleration on the Z axis."""

        return self.get_values()[2]

    @expose_in_info()
    def get_values(self) -> tuple[float, float, float]:
        """Return acceleration for all three axes."""

        resp = self._call("GetAccelerometerValues")
        return self._fixed_values(resp, 3, float, "accelerometer values")  # type: ignore[return-value]

    def help(self) -> InfoText:
        """Return information about available helper methods."""

        methods = [
            AccelerometerUnit.initialize,
            AccelerometerUnit.get_value_x,
            AccelerometerUnit.get_value_y,
            AccelerometerUnit.get_value_z,
            AccelerometerUnit.get_values,
            AccelerometerUnit.configure,
            AccelerometerUnit.acquire_to_buffer,
            AccelerometerUnit.get_buffer,
        ]

        lines = ["Internal accelerometer functions:\n"]
        for method in methods:
            doc = method.__doc__ if method.__doc__ else ""
            name = method.__name__
            lines.append(f"*********** {name}() *********** \n\n {doc}\n\n")

        return InfoText("\n".join(lines))
