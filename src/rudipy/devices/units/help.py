from __future__ import annotations
from dataclasses import dataclass

from ...core import InfoText, expose_in_info
from .base import BaseUnit


@dataclass
class HelpUnit(BaseUnit):
    """Driver for the Rudicore HELP command."""

    prefix: str = "HELP"

    @expose_in_info(level="expert")
    def command_help(self) -> str:
        """Return Rudicore firmware help text."""

        return "\n".join(self._exec_lines("HELP()"))

    def help(self) -> InfoText:
        methods = [HelpUnit.command_help]
        lines = ["Help functions:\n"]
        for method in methods:
            doc = method.__doc__ if method.__doc__ else ""
            name = method.__name__
            lines.append(f"*********** {name}() *********** \n\n {doc}\n\n")
        return InfoText("\n".join(lines))
