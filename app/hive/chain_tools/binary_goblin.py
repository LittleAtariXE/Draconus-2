import string
from random import choice, randint



class ContraData:
    def __init__(self, max_size: int):
        self.eat_func = ""
        self.encoded_func = []
        self.header_file = ""
        self._max_size = max_size
        self._size_id = 0
    
    def buildEncFunc(self) -> str:
        code = ""
        for f in self.encoded_func:
            code += f + "\n"
        return code

class Goblin_C_Template:
    def __init__(self, binary_goblin: object):
        self.BG = binary_goblin
    
    def TEMP_CONTRA_encoded_function(self, fname: str, enc_data: list) -> str:
        code = f"pCONTRA_PART_DATA {fname}(void) {{\n"
        code += "\tuint16_t raw_data[] = {\n"
        code += "\t\t" + ", ".join(enc_data) + "\n" + "\t};\n"
        code += "\tuint16_t raw_data_size = sizeof(raw_data);\n"
        code += "\tpCONTRA_PART_DATA cpdata = contra_MakePartData();\n"
        code += "\tcpdata->data = cpdata->make_buff(raw_data_size);\n"
        code += "\tcpdata->data_size = raw_data_size;\n"
        code += "\tcpdata->e_size = raw_data_size / sizeof(uint16_t);\n"
        code += "\tmemcpy(cpdata->data, raw_data, raw_data_size);\n"
        code += "\treturn cpdata;\n"
        code += "}\n"
        return code
    
    def TEMP_CONTRA_make_eat_func(self, fnames: list, store_name: str) -> str:
        code = ""
        for fn in fnames:
            code += f"\t{store_name}->eat_func({fn}, {store_name});\n"
        return code

    def TEMP_CONTRA_header_fname(self, fnames: list) -> str:
        code = ""
        for fn in fnames:
            code += f"pCONTRA_PART_DATA {fn}(void);\n"
        return code

class BinaryGoblin:
    def __init__(self, chain_tools: object, bin_data: bytes, mode_work: str = None, mode_conf: str = None, key_len: int = 32, max_power: int = 256):
        self.TEMPLATE_CHAR = string.ascii_letters + string.digits
        self.chain_tools = chain_tools
        self._mode_conf = mode_conf
        if not bin_data or len(bin_data) == 0:
            self.raw_bin = b""
            self.raw_bin_size = 0
        else:
            self.raw_bin = bin_data
            self.raw_bin_size = len(bin_data)
        self.key_len = int(key_len)
        self.min_power = int(max_power / 4)
        self.max_power = max_power
        self.default_enc_data_size = 128
        self.temp_c = Goblin_C_Template(self)

        self.key = self._build_key()

        self.WORK_CONTRA = None

        self.exec_mode_work(mode_work)

    @property
    def showEncodeData(self) -> str:
        return ", ".join(self._encode_raw_data())
    
    def _read_contra_config(self, conf: str) -> tuple:
        if conf == "None" or conf == "False" or not conf:
            return None
        rconf = conf.split(",")
        iconf = [int(x) for x in rconf]
        return tuple(iconf)
    
    def exec_mode_work(self, mode_work: str) -> None:
        if mode_work == "False" or mode_work == "None" or not mode_work:
            mode_work = None
        match mode_work:
            case "CONTRA":
                conf = self._read_contra_config(self._mode_conf)
                if not conf:
                    self.WORK_CONTRA = self.buildContraData()
                else:
                    self.WORK_CONTRA = self.buildContraData(conf[0], conf[1])
            case _:
                return
    
    def _build_key(self) -> list:
        key_len = 0
        key = []
        while (key_len < self.key_len):
            kpart = ord(choice(self.TEMPLATE_CHAR)) * randint(self.min_power, self.max_power)
            key.append(kpart)
            key_len += 1
        return key
    
    def _encode_raw_data(self) -> list:
        edata = []
        key_id = 0
        for b in self.raw_bin:
            if key_id == self.key_len:
                key_id = 0
            edata.append(hex(b + self.key[key_id]))
            key_id += 1
        return edata
    
    def showKeyHex(self) -> str:
        key = []
        for k in self.key:
            key.append(hex(k))
        key.append(hex(0))
        return ", ".join(key)
    
    def genFuncName(self, name_length: int = 32) -> str:
        c = 1
        fname = choice(string.ascii_lowercase)
        while (c < name_length):
            fname += choice(self.TEMPLATE_CHAR)
            c += 1
        return fname
    
    def genDataSize(self, bsize: int, diff: int) -> int:
        low_diff = bsize - diff
        if low_diff < 1:
            low_diff = 1
        hi_diff = bsize + diff
        return randint(low_diff, hi_diff)

    def buildContraData(self, enc_data_size: int = None, enc_data_diff: int = 0) -> object:
        if not enc_data_size:
            enc_data_size = self.default_enc_data_size
        edata = self._encode_raw_data()
        cdata = ContraData(self.raw_bin_size)
        dsize_id = 0
        dsize_max = self.raw_bin_size
        func_names = []
        while (dsize_id < dsize_max):
            fname = self.genFuncName()
            func_names.append(fname)
            data_get = self.genDataSize(enc_data_size, enc_data_diff)
            if dsize_id + data_get > dsize_max:
                part_data = edata[dsize_id:dsize_max]
            else:
                part_data = edata[dsize_id:dsize_id + data_get]
            cdata.encoded_func.append(self.temp_c.TEMP_CONTRA_encoded_function(fname, part_data))
            dsize_id = dsize_id + data_get
        cdata.eat_func = self.temp_c.TEMP_CONTRA_make_eat_func(func_names, "cstore")
        cdata.header_file = self.temp_c.TEMP_CONTRA_header_fname(func_names)
        return cdata
    

