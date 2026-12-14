import string
import random


class DonkeyKong:
    def __init__(self, chain_tools: object, target_module: bytes, key_size: int = 6, part_size: int = 512):
        self.chain_tools = chain_tools
        if not target_module:
            self.raw_bin_data = b""
        else:
            self.raw_bin_data = target_module
        self.raw_bin_data_size = len(self.raw_bin_data)
        self.key_size = int(key_size)
        self.default_part_size = int(part_size)
        self.key = self._generate_key(self.key_size)
        self.raw_encode_data = self._encode_raw_data()
        self.ready_data_part_size = []
        self.ready_data = self._cut_raw_data(self.raw_encode_data)

    
    def _generate_key(self, key_size: int) -> list:
        key = []
        while len(key) < key_size:
            key.append(random.randint(0, 254))
        return key
    
    def _encode_raw_data(self) -> bytes:
        key_id = 0
        data = []
        for b in self.raw_bin_data:
            if key_id == self.key_size:
                key_id = 0
            data.append(b ^ self.key[key_id])
            key_id += 1
        return bytes(data)
    
    def _cut_raw_data(self, src_data: bytes) -> list:
        rcut_data = []
        cut_id = 0
        data_id = 0
        data_size = len(src_data)
        self.ready_data_part_size = []
        while data_id < (data_size - 1):
            if data_id + self.default_part_size > data_size:
                pdata = src_data[data_id:data_size]
            else:
                pdata = src_data[data_id:data_id + self.default_part_size]
            rcut_data.append((cut_id, pdata, len(pdata)))
            self.ready_data_part_size.append(len(pdata))
            data_id += self.default_part_size
            cut_id += 1
        cut_data = random.sample(rcut_data, len(rcut_data))
        return cut_data

    def code_key(self, key_name: str) -> str:
        rkey = [hex(x) for x in self.key]
        key = ", ".join(rkey)
        code = f"uint8_t {key_name}[] = {{{key}}};\n"
        code += f"uint8_t {key_name}_size = {self.key_size};\n\n"
        return code

    def code_cut_data(self, part_name: str, all_data_name: str) -> str:
        code = ""
        for pn in self.ready_data:
            dhex = [f"0x{b:02x}" for b in pn[1]]
            code += f"uint8_t {part_name}{pn[0]}[] = {{{', '.join(dhex)}}};\n"

        pfun = [f"{part_name}{x}" for x in range(0, len(self.ready_data))]
        pfun.append("0x00")
        part_size = [str(x) for x in self.ready_data_part_size]
        code += f"\nuint8_t *{all_data_name}[] = {{{', '.join(pfun)}}};\n"
        code += f"uint32_t {all_data_name}_dk_size = {self.raw_bin_data_size};\n"
        code += f"uint16_t {all_data_name}_part_size[] = {{{', '.join(part_size)}}};\n\n"
        return code

    def codeOutput(self, key_name: str, part_name: str, all_data_name: str) -> str:
        code = self.code_cut_data(part_name, all_data_name)
        code += self.code_key(key_name)
        return code
    
    