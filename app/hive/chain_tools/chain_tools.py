from __future__ import annotations
from typing import Union, TYPE_CHECKING

if TYPE_CHECKING:
    from ..worm_construtor import WormConstructor
    from ..worm_constructor_mods.raw_exe import RawExe

from .binary_goblin import BinaryGoblin
from .donkey_kong import DonkeyKong

class ChainTools:
    def __init__(self, worm_constructor: WormConstructor):
        self.wc = worm_constructor
        self.msg = self.wc.msg
    
    def getTool(self, tool_name: str, target_module: str, *args) -> Union[object, None]:
        match tool_name:
            case "BinGoblin":
                bg = BinaryGoblin(self, target_module, *args)
                return bg
            case "DonkeyKong":
                return DonkeyKong(self, target_module, *args)
            case _:
                return None
    
