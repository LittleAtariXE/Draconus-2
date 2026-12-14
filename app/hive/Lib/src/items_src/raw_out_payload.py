import os
from typing import Union
from .raw_lib_item import RawLibItem



class RawOutBinItem(RawLibItem):
    def __init__(self, raw_info_item: object, bin_fpath: str = None):
        super().__init__(raw_info_item)
        self._opt = raw_info_item._opt
        self.bin_fpath = bin_fpath

        # Path to the file with ready data
        self.PATH_FILE_DATA = bin_fpath

        # Write payload code
        # Determines whether the PAYLOAD code should be saved.
        # This is needed if PAYLOAD is to be compiled.
        self.payloadCodeWrite = False

        # A special type for handling binary files. #   'binType' 
        # binType##True
        self.binType = True

        # Name of binary file in the library
        self.binName = None


    @property
    def absFilePath(self) -> Union[str, None]:
        return self.bin_fpath

    
    @property
    def raw_code(self) -> bytes:
        return self._load_code()

    def _load_code(self) -> bytes:
        try:
            with open(self.absFilePath, "rb") as file:
                data = file.read()
            return data
        except:
            return b""
    