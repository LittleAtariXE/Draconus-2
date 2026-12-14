from __future__ import annotations
from typing import Union, TYPE_CHECKING

from .pre_shadow import PreShadowTable
from .pre_robbo_shadow import RobboShadow
from .pre_lil_nemo_shadow import LittleNemoShadow
from .pre_nemo_shadow import NemoShadow

if TYPE_CHECKING:
    from ..coder import Coder


class PreRenderTools:
    def __init__(self, coder: Coder):
        self.coder = coder
        self.msg = self.coder.msg
        self.TOOL_PreShadowTable = PreShadowTable(self)
        # self.TOOL_RobboShadow = RobboShadow(self)

    def getTool(self, tool_name: str, *args) -> any:
        match tool_name:
            case "duckTable":
                return self.TOOL_PreShadowTable.buildDuckTable(*args)
            case "RobboShadow":
                robbo = RobboShadow(self)
                robbo.Build(*args)
                return robbo
            case "LilNemoShadow":
                lns = LittleNemoShadow(*args)
                return lns
            case "NemoShadow":
                ns = NemoShadow(*args)
                return ns
            case _:
                return ""
    
    def emptyTool(self, *args, **kwargs) -> str:
        return ""