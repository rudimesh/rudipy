from __future__ import annotations
from dataclasses import dataclass, field

from ...core import InfoText, expose_in_info
from .base import BaseUnit


@dataclass
class SpeakerUnit(BaseUnit):
    """Driver for the virtual Speaker on the M5Stack.

    Commands map to Rudicore-M5 Speaker functions.
    """

    prefix: str = "Speaker"
    _uploaded_size: int = field(default=0, init=False, repr=False)
    _playback_rate: int | None = field(default=None, init=False, repr=False)
    _playback_repetitions: int | None = field(default=None, init=False, repr=False)

    @expose_in_info()
    def beep(self) -> str:
        """Play a short beep using the built-in speaker."""
        return self._call("Beep")

    def _validate_upload_size(self, size: int) -> None:
        if not (1 <= size <= 1000):
            raise ValueError("SampleSize must be between 1 and 1000 bytes")

    @expose_in_info(level="expert")
    def upload(self, samples: bytes) -> str:
        """Upload raw PCM sample bytes to the device buffer.

        The firmware expects a prior command declaring the sample size followed
        by exactly that many bytes streamed over the serial connection.
        """
        size = len(samples)
        self._validate_upload_size(size)

        # Send the upload command with the expected byte count, then stream
        # the raw bytes and read the response line from the device.
        if not hasattr(self.parent, "serial") or self.parent.serial is None:
            raise RuntimeError("No serial connection available for upload")

        with self.parent.transaction():
            self._select_hub_port()
            self._uploaded_size = 0
            self.parent._write_command(f">{self.prefix}.Upload(SAMPLESIZE={size})")
            self.parent._write_bytes(samples)
            response = self.parent._read_response_line()
            if response == "":
                self._uploaded_size = size
            return response

    def _interrupt_playback(self) -> None:
        """Stop active firmware playback and consume its interruption response."""

        self.parent._write_bytes(b"\n")
        response = self.parent._read_response_line()
        if response not in ("", "-"):
            self.parent._needs_resync = True
            raise RuntimeError(f"Unexpected Speaker playback response: {response}")

    @expose_in_info()
    def play(
        self,
        sampling_rate: int | None = None,
        number_of_times: int | None = None,
        wait: bool | None = None,
    ) -> str:
        """Play the uploaded sample.

        Parameters
        ----------
        sampling_rate: 1..100000, or ``None`` to reuse the firmware setting
        number_of_times: 0..100000 (0 means loop), or ``None`` to reuse the
            firmware setting
        wait: wait for completion. Defaults to true for finite playback and
            false for an infinite loop. The next operation on this serial port
            interrupts playback and consumes its reply before sending a command.
            Use :meth:`stop` to stop playback explicitly.
        """

        if sampling_rate is not None and not (1 <= sampling_rate <= 100000):
            raise ValueError("SamplingRate must be between 1 and 100000")
        if number_of_times is not None and not (0 <= number_of_times <= 100000):
            raise ValueError("NumberOfTimes must be between 0 and 100000")
        if self._uploaded_size == 0:
            raise RuntimeError("Upload samples before starting playback")
        effective_rate = sampling_rate if sampling_rate is not None else self._playback_rate
        effective_repetitions = (
            number_of_times
            if number_of_times is not None
            else self._playback_repetitions
        )
        if wait is None:
            wait = effective_repetitions is not None and effective_repetitions != 0
        if wait and effective_repetitions == 0:
            raise ValueError("infinite playback must use wait=False and be stopped explicitly")
        if wait and (effective_rate is None or effective_repetitions is None):
            raise ValueError(
                "wait=True needs known sampling_rate and number_of_times values"
            )

        with self.parent.transaction():
            self._select_hub_port()
            params = self._params(
                SAMPLINGRATE=sampling_rate, NUMBEROFTIMES=number_of_times
            )
            self.parent._write_command(f">{self.prefix}.Play({params})")
            if not wait:
                self.parent._defer_response(self._interrupt_playback)
                self._playback_rate = effective_rate
                self._playback_repetitions = effective_repetitions
                return ""
            playback_timeout = (
                self._uploaded_size * effective_repetitions / effective_rate + 2.0
            )
            with self.parent._temporary_timeout(playback_timeout):
                response = self.parent._read_response_line()
            if response == "":
                self._playback_rate = effective_rate
                self._playback_repetitions = effective_repetitions
            return response

    @expose_in_info()
    def stop(self) -> str:
        """Stop playback and consume the pending playback response."""

        return self._call("Stop")

    def help(self) -> InfoText:
        """Return information about available helper methods."""

        methods = [
            SpeakerUnit.beep,
            SpeakerUnit.upload,
            SpeakerUnit.play,
            SpeakerUnit.stop,
        ]

        lines = ["Speaker functions:\n"]
        for method in methods:
            doc = method.__doc__ if method.__doc__ else ""
            name = method.__name__
            lines.append(f"*********** {name}() *********** \n\n {doc}\n\n")

        return InfoText("\n".join(lines))
