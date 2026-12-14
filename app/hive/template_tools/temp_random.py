import string
from random import choice, randint
from typing import Union

class RandomTemplate:
    def __init__(self, coder: object):
        self.coder = coder
        self._choice_random = "_RANDOM"

    def randomStr(self, database: Union[list, tuple, set], variable: str) -> str:
        if variable == self._choice_random:
            return choice(database)
        else:
            return variable
    
    def randomVersion(self, number_count: int, separator: str = ",", min_ver: int = 1, max_ver: int = 4) -> str:
        raw = []
        for _ in range(number_count):
            raw.append(str(randint(min_ver, max_ver)))
        version = str(separator).join(raw)
        return version
    
    def genString(self, string_len: int, use_digits: bool = None) -> str:
        database = string.ascii_letters
        if use_digits:
            database += string.digits
        ret_str = ""
        while len(ret_str) < string_len:
            ret_str += choice(database)
        return ret_str

    def randomNumber(self, min_value: int, max_value: int) -> int:
        return randint(min_value, max_value);
    
    def genByteKey(self, key_len: int, add_zero: bool = True) -> tuple:
        base_str = [c for c in string.ascii_letters + string.digits]
        key = ""
        while len(key) < key_len:
            key += choice(base_str)
        raw_key = [ord(c) for c in key]
        key_size = len(raw_key)
        if add_zero:
            raw_key.append(0x00)
        hex_key = [f"{hex(ord(c))}" for c in key]
        if add_zero:
            hex_key.append("0x00")
        hex_key = ", ".join(hex_key)
        return (raw_key, hex_key, key_size)

        
