from __future__ import annotations

import os
from typing import TYPE_CHECKING

from .zip_bomb_gen import ZipBombGenerator

if TYPE_CHECKING:
    from ..worm_construtor import WormConstructor



class WormTools:
    def __init__(self, worm_constructor: WormConstructor):
        self.WC = worm_constructor
        self.msg = self.WC.msg

        self.DIR_OUTPUT = self.WC.DIR_OUTPUT
    
    def getTool(self, tool_name: str) -> object:
        match tool_name:
            case "ZipBomb":
                return ZipBombGenerator
            case _:
                self.msg("error", f"[!!] ERROR: WormTool: {tool_name} does not exist. [!!]", sender=self.WC.name)
                return None
                
    def executeTool(self, tool: object, master_raw: object, args: list) -> object:
        return tool(self, master_raw, *tuple(args))
    