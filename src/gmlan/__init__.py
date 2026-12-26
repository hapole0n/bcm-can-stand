"""Helper code of the BCM stand: GMLAN identifiers, frames on the wire, logs, photos of the oscilloscope, a panel model.

The program that runs on the stand itself is not published and is not a part of this package.
"""

from gmlan.ids import Identifier
from gmlan.wire import Frame, WireError, crc15, decode, stuff, unstuff

__version__ = "1.0.0"
__all__ = ["Frame", "Identifier", "WireError", "crc15", "decode", "stuff", "unstuff"]
