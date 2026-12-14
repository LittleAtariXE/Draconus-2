import base64
from typing import Union

class CTemplate:
    def __init__(self, coder: object):
        self.coder = coder
    
    def buildTableChar(self, data: str, separator: str, add_null: bool = False) -> str:
        raw = data.split(separator)
        out = ''
        for r in raw:
            out += f'"{r}", '
        if add_null:
            out += "NULL"
        else:
            out = out.rstrip(", ")
        return out
    
    
    def binaryToHex(self, data: bytes, decode_base: bool = True) -> str:
        if decode_base:
            data = base64.b64decode(data.encode("ascii"))
        hex_list = [hex(b) for b in data]
        return ", ".join(hex_list)
    
    def encodeXorKey(self, data: Union[bytes, str], key_int: list, key_size: int = None) -> str:
        if isinstance(data, str):
            data = data.encode("utf-8")
        if not key_size:
            key_size = len(key_int)
            if key_int[-1] == 0:
                key_size = key_size - 1
        edata = []
        key_id = 0
        for bd in data:
            if key_id == key_size:
                key_id = 0
            edata.append(bd ^ key_int[key_id])
            key_id += 1
        edata = [hex(e) for e in edata]
        return ", ".join(edata)