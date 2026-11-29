from dataclasses import dataclass
from typing import Optional
import re


_ADDRESS_RE = re.compile(r"(?:0[xX])?[0-9A-Fa-f]{1,2}\Z")
_PORT_RE = re.compile(r"[0-5]\Z")
_VIRTUAL_ADDRESSES = {*range(0xD0, 0xD5), *range(0xF0, 0xF3)}


def _supported_virtual_address(address: int) -> bool:
    if address in _VIRTUAL_ADDRESSES:
        return True
    # Extensions register their discovery token before scanning. Import here to
    # keep the parser independent while the registry module is initialized.
    from ..devices.unit_registry import I2C_UNIT_REGISTRY
    return address in I2C_UNIT_REGISTRY


class I2CScanError(ValueError):
    """A System.ScanI2C response does not describe a valid topology."""


@dataclass
class AddressInfo:
    """Information about an I2C device address."""

    address: int
    port: Optional[int] = None

    @classmethod
    def from_token(cls, token: str) -> "AddressInfo":
        token = token.strip()
        if not token:
            raise ValueError("empty token")
        if token.count(".") > 1:
            raise ValueError(f"invalid token: {token!r}")
        if "." in token:
            p_str, addr_str = token.split(".", 1)
            if not _PORT_RE.fullmatch(p_str):
                raise ValueError(f"invalid PaHUB port: {p_str!r}")
            port = int(p_str)
        else:
            addr_str = token
            port = None
        if not _ADDRESS_RE.fullmatch(addr_str):
            raise ValueError(f"invalid I2C address: {addr_str!r}")
        address = int(addr_str, 16)
        if address > 0x7F and not _supported_virtual_address(address):
            raise ValueError(f"unsupported I2C address: {addr_str!r}")
        return cls(address=address, port=port)

    def to_token(self) -> str:
        if self.port is not None:
            return f"{self.port}.{hex(self.address)}"
        return hex(self.address)


def parse_i2c_response(resp: str) -> list[AddressInfo]:
    """Parse the response from Rudicore's I2C scan."""

    if not isinstance(resp, str):
        raise I2CScanError("I2C scan response must be text")
    resp = resp.strip()
    if not resp:
        return []
    if resp == "-":
        raise I2CScanError("Rudicore rejected the I2C scan")
    tokens = resp.split(",")
    if any(not token.strip() for token in tokens):
        raise I2CScanError("I2C scan response contains an empty token")
    addresses: list[AddressInfo] = []
    for token in tokens:
        try:
            addresses.append(AddressInfo.from_token(token.strip()))
        except ValueError as exc:
            raise I2CScanError(f"Invalid I2C scan token {token!r}") from exc
    return addresses
