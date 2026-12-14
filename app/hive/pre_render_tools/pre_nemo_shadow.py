import string
from random import randint, choice
#from app.global_config import WORM_VARIABLE_DEFAULT_EMPTY_VALUE

class NemoShadow:
    def __init__(self, randomize: int = 0, key_len: int = 10, power: int = None, key: str = None, str_key: str = None):
        if not key:
            self.key = "abcd"
        else:
            self.key = key
        if not power:
            self.power = 34
        else:
            self.power = power
        if not str_key:
            self.str_key = self.key
        else:
            self.str_key = str_key
        
        
        self.TEMP_char = string.ascii_letters + string.digits

        self._default_rva_pe_export_table = [0x3c, 0x88]
        self._default_in_memory_module_list = [0x60, 0x18, 0x20]
        self._default_trash_size = 24
        self._default_trash_min_size = 3
        if randomize > 0:
            self.randomizeShadow(key_len, self.power, randomize)

    
    @property
    def KEY(self) -> list:
        key = [ord(x) * self.power for x in self.key]
        return key
    
    @property
    def STR_KEY(self) -> list:
        key = [ord(x) * self.power for x in self.str_key]
        return key
    
    def setKey(self, new_key: str) -> None:
        self.key = new_key
    
    def setStrKey(self, new_key: str) -> None:
        self.str_key = new_key
    
    def setPowerKey(self, power: int) -> None:
        self.power = int(power)
    
    def showKey(self, key: list = None) -> str:
        if not key:
            key = self.KEY
        hkey = [hex(x) for x in key]
        hkey.append("0x00")
        return hkey
    
    def showStrKey(self, key: list = None) -> str:
        if not key:
            key = self.STR_KEY
        hkey = [hex(x) for x in key]
        hkey.append("0x00")
        return hkey
    
    def showKeyHexPart(self, kindex: int = None, klen: int = None, add_zero: bool = False) -> str:
        if (klen == 0 or not klen):
            pkey = self.KEY[kindex:]
        else:
            pkey = self.KEY[kindex:klen]
        key = [hex(x) for x in pkey]
        if add_zero:
            key.append("0x00")
        return ", ".join(key)
    
    def showKeyHex(self, key: list = None) -> str:
        return ", ".join(self.showKey(key))
    
    def showStrKeyHex(self, key: list = None) -> str:
        return ", ".join(self.showStrKey(key))
    
    def generate_trash(self, key_id: int, trash_size: int = None) -> list:
        if not trash_size:
            trash_size = self._default_trash_size
        min_trash = int(trash_size / self._default_trash_min_size)
        max_trash = trash_size * 2
        trash_len = randint(min_trash, max_trash)
        key_len = len(self.key)
        trash = []
        key = self.KEY
        for _ in range(trash_len):
            if key_id == key_len:
                key_id = 0
            trash.append(ord(choice(self.TEMP_char)) + key[key_id])
            key_id += 1
        return trash
    
    def _generate_key(self, key_len: int) -> str:
        key = ""
        while len(key) < key_len:
            key += choice(self.TEMP_char)
        return key

    def randomizeShadow(self, key_len: int, power_base: int, randomize: int = 0) -> None:
        if randomize > 0:
            if randomize < 2:
                min_rand = 1
                max_rand = int(randomize) * 2
            else:
                min_rand = int(randomize / 2)
                max_rand = int(randomize * 2)
            key_len += randint(min_rand, max_rand)
            power_base += randint(min_rand, max_rand)
        self.key = self._generate_key(key_len)
        self.str_key = self._generate_key(key_len)
        self.power = power_base
    
    def shadow_main_key(self, text: str, trash_size: int = None) -> list:
        text_size = len(text)
        key = self.KEY
        etext = [text_size + key[0]]
        key_id = 0
        key_size = len(key)
        for c in text:
            if key_id == key_size:
                key_id = 0
            etext.append(ord(c) + key[key_id])
            key_id += 1
        etext.extend(self.generate_trash(key_id, trash_size))
        return etext
    
    def shadow_main_key_int(self, data: list, trash_size: int = None) -> list:
        data_size = len(data)
        key_id = 0
        key = self.KEY
        key_size = len(key)
        etext = [data_size + key[0]]
        for d in data:
            if key_id == key_size:
                key_id = 0
            etext.append(d + key[key_id])
            key_id += 1
        etext.extend(self.generate_trash(key_id, trash_size))
        return etext
    
    def shadowText(self, text: str, trash_size: int = None) -> str:
        stext = self.shadow_main_key(text, trash_size)
        htext = []
        for c in stext:
            htext.append(hex(c))
        return ", ".join(htext)
    
    def shadowInt(self, data: list, trash_size: int = None) -> str:
        stext = self.shadow_main_key_int(data, trash_size)
        htext = [hex(x) for x in stext]
        return ", ".join(htext)
    
    def genRvaExpTab(self) -> str:
        return self.shadowInt(self._default_rva_pe_export_table)
    
    def genInMemModList(self) -> str:
        return self.shadowInt(self._default_in_memory_module_list)
    
    def encode_str_key(self, text: str) -> list:
        key_id = 0
        key = self.STR_KEY
        key_size = len(key)
        etext = []
        for c in text:
            if key_id == key_size:
                key_id = 0
            etext.append(ord(c) + key[key_id])
            key_id += 1
        return etext
    
    def encodeStrText(self, text: str) -> str:
        etext = self.encode_str_key(text)
        htext = [hex(c) for c in etext]
        return ", ".join(htext)
        
    
    def TEMPLATE_food_part_func(self, fname: str, raw_data: str) -> str:
        temp = f"""pNEMO_FOOD_DATA {fname}(void) {{
    uint16_t raw_data[] = {{
        {raw_data}
    }};
    uint16_t rdata_size = sizeof(raw_data);
    pNEMO_FOOD_DATA fdata = nemo_MakeFoodData();
    fdata->b_size = rdata_size;
    fdata->e_size = rdata_size / sizeof(uint16_t);
    fdata->data = malloc(rdata_size);
    memset(fdata->data, 0, rdata_size);
    memcpy(fdata->data, raw_data, rdata_size);
    return fdata;
}}\n\n"""
        return temp


    def TEMPLATE_food_load_func(self, fname: str, floads: list) -> str:
        code = f"pNEMO_FOOD_DATA_LIST {fname}(void) {{\n"
        code += f"\tuint16_t func_count = {len(floads)};\n"
        code += "\tpNEMO_FOOD_DATA_LIST flist = nemo_MakeFoodDataList(func_count);\n"
        for fl in floads:
            code += f"\tflist->add({fl}, flist);\n"
        code += "\treturn flist;\n}\n"
        return code
    
    def shadow_list(self, tbase: list, func_name: str, trash_size: int = None) -> str:
        func_count = 1
        code = ""
        floads = []
        for tb in tbase:
            fname = f"{func_name}_{func_count}"
            floads.append(fname)
            rdata = self.shadowText(tb, trash_size)
            code += self.TEMPLATE_food_part_func(fname, rdata)
            func_count += 1
        code += self.TEMPLATE_food_load_func(func_name, floads)
        return code
    
    def shadowList(self, tbase: list, func_name: str, trash_size: int = None) -> str:
        return self.shadow_list(tbase, func_name, trash_size)
    
    def funcRvaExpTab(self, func_name: str) -> str:
        return self.TEMPLATE_food_part_func(func_name, self.genRvaExpTab())
    
    def funcInMemModList(self, func_name: str) -> str:
        return self.TEMPLATE_food_part_func(func_name, self.genInMemModList())
    
    def funcPartData(self, func_name: str, raw_data: str) -> str:
        return self.TEMPLATE_food_part_func(func_name, raw_data)
    
    def encode_str_list(self, tbase: list, func_name: str) -> str:
        func_count = 1
        code = ""
        floads = []
        for tb in tbase:
            fname = f"{func_name}_{func_count}"
            floads.append(fname)
            rdata = self.encodeStrText(tb)
            code += self.TEMPLATE_food_part_func(fname, rdata)
            func_count += 1
        code += self.TEMPLATE_food_load_func(func_name, floads)
        return code
    
    def encodeStrList(self, tbase: list, func_name: str) -> str:
        return self. encode_str_list(tbase, func_name)
    
    

