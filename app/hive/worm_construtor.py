from __future__ import annotations
import os
import shutil
import json
from pathlib import Path
from typing import Union, Callable, TYPE_CHECKING, Optional
from collections import ChainMap
from jinja2 import Template

from .worm_constructor_mods.master_raw import MasterRaw
from .worm_constructor_mods.raw_compiler import RawCompiler
from .mod_tool.mod_wrapper import ModWrapper
from .worm_constructor_mods.templates import SHELLCODE_PAYLOAD_TEMPLATE, RAW_PAYLOAD_TEMPLATE, BIN_PAYLOAD_TEMPLATE, SHELLCODE_FOOD_TEMPLATE

from .chain_tools.chain_tools import ChainTools
from .worm_tools.worm_tools import WormTools

if TYPE_CHECKING:
    from .raw_worm_builder import RawWormBuilder
    from .coder import Coder
    from .queen import Queen
    from .worm_constructor_mods.raw_exe import RawExe
    from .compilers.master_compiler import MasterCompiler
    from .worm_constructor_mods.master_raw import MasterRaw


class WormConstructor:
    def __init__(self, queen: Queen, raw_worm_builder: RawWormBuilder, coder: Coder, master_compiler: MasterCompiler):
        self.name = "WormConstructor"
        self.queen = queen
        self.msg = self.queen.msg
        self.RWB = raw_worm_builder
        self.Coder = coder
        self.renderSingleTemplate = self.Coder.renderSingleTemplate
        self.masterCompiler = master_compiler
        self.SpecialModules = ModWrapper(self)
        self.chainTOOLS = ChainTools(self)
        

        self.DIR_OUTPUT = self.queen.DIR_HIVE_OUTPUT
        self.DIR_READY_APP_SUFFIX = "_ready"
        self.DIR_HIVE_IN_DOCKER_IMAGE = self.queen.conf.DIR_HIVE_IN_DOCKER_IMAGE
        self.DIR_LIB_PAYLOAD = self.queen.library.DIR_LIB_ITEM_PAYLOADS
        self.DIR_LIB_BIN = self.queen.library.DIR_LIB_ITEMS_BINARY
        self.DIR_LIB_FOOD = self.queen.library.DIR_LIB_ITEM_FOOD

        self.SHELLCODE_PAYLOAD_TEMPLATE = SHELLCODE_PAYLOAD_TEMPLATE
        self.RAW_PAYLOAD_TEMPLATE = RAW_PAYLOAD_TEMPLATE
        self.BIN_PAYLOAD_TEMPLATE = BIN_PAYLOAD_TEMPLATE
        self.SHELLCODE_FOOD_TEMPLATE = SHELLCODE_FOOD_TEMPLATE

        self.wormTools = WormTools(self)
    

    def _build_options(self) -> dict:
        opt = {}
        opt["WORM_NAME"] = self.RWB.wormName
        opt["DIR_OUTPUT"] = os.path.join(self.DIR_OUTPUT, self.RWB.wormName)
        opt["DIR_READY_SUFFIX"] = self.DIR_READY_APP_SUFFIX
        return opt
    
    def _build_variables(self) -> dict:
        return self.Coder.buildVariable()
    
    def _build_worm_tools(self, master_raw: MasterRaw) -> MasterRaw:
        self.msg("dev", "Prepare Worm Tools", sender=self.name)
        for mod in master_raw.allMods:
            for vname, tname in mod.wormTool.items():
                tool = self.wormTools.getTool(tname)
                if not tool:
                    self.msg("error", f"[!!] ERROR: Worm Tool: {tname} does not exist. [!!]", sender=self.name)
                    continue
                master_raw.VAR[vname] = tool
            for tname, args in mod.wormToolArg.items():
                tool = master_raw.VAR.get(tname)
                if not tool:
                    self.msg("error", f"[!!] Cant find Variable WormTool type: {tname} [!!]", sender=self.name)
                    continue
                master_raw.VAR[tname] = self.wormTools.executeTool(tool, master_raw, args)

    
    def _prepare_dirs(self, master_raw: MasterRaw) -> bool:
        if not os.path.exists(master_raw.dir_output):
            try:
                os.mkdir(master_raw.dir_output)
            except Exception as e:
                self.msg("error", f"[!!] ERROR Making directory for worm: {e} [!!]", sender=self.name)
                return False
        
        if not os.path.exists(master_raw.dir_ready_app):
            try:
                os.mkdir(master_raw.dir_ready_app)
            except Exception as e:
                self.msg("error", f"[!!] ERROR Making ready worm directory: {e} [!!]", sender=self.name)
                return False
        
        return True
    
    def _add_icon(self, master_raw: MasterRaw) -> MasterRaw:
        if master_raw.worm_icon:
            try:
                shutil.copy2(master_raw.worm_icon_fpath, os.path.join(master_raw.dir_output, master_raw.worm_icon))
            except Exception as e:
                self.msg("error", f"[!!] ERROR Copying icon: {e} [!!]", sender=self.name)
        return master_raw
    
    def saveFile(self, fpath: str, data: str) -> bool:
        try:
            with open(fpath, "w") as file:
                file.write(data)
            return True
        except Exception as e:
            self.msg("error", f"[!!] ERROR Save file: {fpath}. {e} [!!]", sender=self.name)
            return False
    
    def saveFileBin(self, fpath: str, data: bytes) -> bool:
        try:
            with open(fpath, "wb") as file:
                file.write(data)
            return True
        except Exception as e:
            self.msg("error", f"[!!] ERROR Save bin file: {fpath}. {e} [!!]", sender=self.name)
            return False
    
    def loadCode(self, fpath: str) -> Union[str, None]:
        try:
            with open(fpath, "r") as file:
                data = file.read()
            return data
        except Exception as e:
            self.msg("error", f"[!!] ERROR Load code: {fpath}. {e} [!!]", sender=self.name)
            return None
    
    def loadCodeBin(self, fpath: str) -> Union[bytes, None]:
        try:
            with open(fpath, "rb") as file:
                data = file.read()
            return data
        except Exception as e:
            self.msg("error", f"[!!] ERROR Load binary code: {fpath}. {e} [!!]", sender=self.name)
            return None



    def buildWorm(self, module_list: list = None, options: dict = {}) -> None:
        # options:
        # FLAG_NO_COMPILE - worm will not be compiled
        # BUILD_SHELLCODE_PAYLOAD - save shellcode to payload library
        # BUILD_SHELLCODE_FOOD - save shellcode to food library
        # MODULE_INFO - Your own description of the module being built
        # BUILD_PAYLOAD - save worm to payload
        self.msg("msg", f"  START BUILDING WORM: <<< {self.RWB.wormName} >>> ....   ", color="white", sender=self.name)
        ## build worm options
        opt = self._build_options()
        opt.update(options)
        #######
        worm_var = self._build_variables()
        master = MasterRaw(self, opt, worm_var)

        

        ### new 
        if not master.FLAG_NO_COMPILE:
            self.msg("msg", "Start Compiler....", sender=self.name)
            self.masterCompiler.compilerCore.compiler.start()
        else:
            self.msg("msg", "NO_COMPILE FLAG.", sender=self.name)

        if master.BUILD_PAYLOAD:
            master.worm_process_step.append("add_to_payload")

        # making directory
        if not self._prepare_dirs(master):
            self.msg("error", "[!!] ABORT BUILDING PROCESS [!!]", sender=self.name)
            return
        self._add_icon(master)

        # prepare worm tools
        self._build_worm_tools(master)

        # prepare worm process
        proc_list = self.prepareProcess(master.worm_process_step)
        master.worm_process_execute = proc_list
        master.worm_raw_child_master = self.executeProcessList(master.worm_MASTER, master.worm_process_execute)

        if not master.FLAG_NO_COMPILE:
            self.msg("msg", "Stoping compiler....", sender=self.name)
            self.masterCompiler.compilerCore.compiler.stop()

        self.msg("msg", "Builiding complete", sender=self.name)


    
    def executeProcessList(self, raw_object: RawExe, process_list: list) -> object:
        for proc in process_list:
            proc(raw_object)
            self.msg("dev", f"Object: {raw_object.NAME} ## Process Name: {raw_object.last_process_name}", sender=self.name)
        return raw_object
        

    def prepareProcess(self, process_list: list) -> list:
        proc_list = []
        for pl in process_list:
            proc_list.append(self.addProcessStep(pl))
        return proc_list

    def addProcessStep(self, process_name: str) -> Callable:
        match process_name.lower():
            case "build_code":
                return self.process_BuildCode
            case "build_lib":
                return self.process_BuildLib
            case "compile":
                return self.process_Compile
            case "done":
                return self.process_FinalStep
            case "payload":
                return self.process_BuildPayload
            case "shadow_code":
                return self.process_ShadowCode
            case "scode_extract":
                return self.process_ExtractShellcode
            case "bin_payload":
                return self.process_BinPayload
            case "add_to_payload":
                return self.process_BuildWormAsPayload
            case "build_worm":
                return self.process_BuildWorm
            case "build_coff":
                return self.process_BuildCoff
            case "raw_module":
                return self.process_BuildRawModule
            case "out_payload":
                return self.process_BuildOutsidePayload
            case "src_to_bin":
                return self.process_SrcToBin
            case _:
                return self.process_Empty

    
    def process_Empty(self, raw_object: Union[RawExe, MasterRaw]) -> Union[RawExe, MasterRaw]:
        raw_object.last_process_name = "Empty Process"
        return raw_object
    
    #################### BUILD CODE PROCESS ######################################

    def _build_nasm_raw_worm(self, raw_object: RawExe) -> RawExe:
        raw_object.last_process_name = "Build NASM Raw Worm"
        raw_code = self.Coder.buildNasmCode(raw_object.modules, raw_object.fpath_dir_output, raw_object.FILE_NAME)
        for fpath, rcode in raw_code.items():
            code = self.renderSingleTemplate(rcode, raw_object.VAR)
            self.saveFile(fpath, code)
            self.msg("dev", f"Save Nasm code: {fpath}", sender=self.name)
        return raw_object
    
    def _build_cpp_raw_worm(self, raw_object: RawExe) -> RawExe:
        raw_object.last_process_name = "Build CPP Raw Worm"
        raw_code = self.Coder.buildCppCode(raw_object.modules, raw_object.fpath_dir_output, raw_object.FILE_NAME)
        for fpath, rcode in raw_code.items():
            code = self.renderSingleTemplate(rcode, raw_object.VAR)
            self.saveFile(fpath, code)
            self.msg("dev", f"Save Cpp code: {fpath}", sender=self.name)
        return raw_object
    
    def _build_unknown_raw_worm(self, raw_object: RawExe) -> RawExe:
        raw_object.last_process_name = "Build Unknown Raw Worm"
        code = self.renderSingleTemplate(raw_object.master_module.raw_code, raw_object.VAR)
        self.saveFile(raw_object.fpath_src_file, code)
        return raw_object

    
    def _build_python_raw_worm(self, raw_exe: RawExe) -> RawExe:
        raw_exe.last_process_name = "Build Python Raw Worm"
        # default get mods from "raw_exe.modules"
        mods = set(raw_exe.modules)
        # add code from child modules
        for mod in raw_exe.modules:
            childs = raw_exe.master_raw.getRawChild(mod)
            for c in childs:
                mods.add(c)
        # py_data = self.Coder.buildPythonCode(raw_exe.modules, raw_exe.fpath_dir_output, raw_exe.FILE_NAME)
        py_data = self.Coder.buildPythonCode(mods, raw_exe.fpath_dir_output, raw_exe.FILE_NAME)
        # UPDATE VARIABLES
        # update pip module for loader if use
        raw_exe.VAR["_PY_PIP_IMPORT"].extend(py_data["pip_import"])
        raw_exe.VAR["_PY_IMPORT"].extend(py_data["py_import"])
        
        code = self.renderSingleTemplate(py_data["raw_code"], raw_exe.VAR)
        self.saveFile(py_data["fpath"], code)

        return raw_exe
    
    def _build_c_raw_worm(self, raw_exe: RawExe) -> RawExe:
        raw_exe.last_process_name = "Build C Raw Worm"
        raw_code = self.Coder.buildC_Code(raw_exe.modules, raw_exe.fpath_dir_output, raw_exe.FILE_NAME)
        for fpath, rcode in raw_code.items():
            code = self.renderSingleTemplate(rcode, raw_exe.VAR)
            self.saveFile(fpath, code)
            self.msg("dev", f"Save C code: {fpath}", sender=self.name)
        return raw_exe

    def process_BuildCode(self, raw_object: RawExe) -> RawExe:
        raw_object.last_process_name = f"Build Code: {raw_object.NAME}"
        # if raw_object.hiveType == "payload":
        #     self.process_BuildPayloadCode(raw_object)
        #     return raw_object
        
        if raw_object.hiveType == "payload":
            if not raw_object.master_module.payloadCodeWrite:
                self.process_BuildPayloadCode(raw_object)
                return raw_object


        # Check the “FLAG_bin” flag to determine whether the file is a binary and cannot be rendered.
        # if raw_object.FLAG_bin:
        #     self.msg("dev", f"Binary object. Skip rendering.", sender=self.name)
        #     return raw_object

        match raw_object.code_lang:
            case "nasm":
                raw_object = self._build_nasm_raw_worm(raw_object)
            case "cpp":
                raw_object = self._build_cpp_raw_worm(raw_object)
            case "c++":
                raw_object = self._build_cpp_raw_worm(raw_object)
            case "python":
                self._build_python_raw_worm(raw_object)
            case "c":
                self._build_c_raw_worm(raw_object)
            case _:
                raw_object = self._build_unknown_raw_worm(raw_object)
        return raw_object
    
    def process_BuildPayloadCode(self, raw_exe: RawExe) -> RawExe:
        raw_exe.last_process_name = "Process Build Payload Code"
        code = self.renderSingleTemplate(raw_exe.processCode, raw_exe.VAR)
        raw_exe.updateProcessCode(code)
        return raw_exe

    #############################################################################################################

    def process_BuildLib(self, raw_exe: RawExe) -> RawExe:
        raw_exe.last_process_name = "Process Build Library"
        self.msg("msg", "Building Library...", sender=self.name)
        slib_count = len(raw_exe.master_raw.worm_list_LIB)
        dlib_count = len(raw_exe.master_raw.worm_list_DLL)
        rmod_count = len(raw_exe.master_raw.worm_list_RMOD)
        if slib_count == 0 and dlib_count == 0 and rmod_count == 0:
            self.msg("msg", "No Library to build.", sender=self.name)
            return raw_exe
        self.msg("msg", f"Static Library to build: {slib_count}", sender=self.name)
        self.msg("msg", f"Dynamic Library to build: {dlib_count}", sender=self.name)
        # self.msg("msg", f"Raw Module to build: {rmod_count}", sender=self.name)
        # first Static Lib
        if slib_count > 0:
            self.process_BuildStaticLib(raw_exe)
        if dlib_count > 0:
            self.process_BuildDynamicLib(raw_exe)
        # if rmod_count > 0:
        #     self.process_BuildRawModule(raw_exe)
        return raw_exe
    
    def process_BuildDynamicLib(self, raw_exe: RawExe) -> RawExe:
        raw_exe.last_process_name = "Process Build Dynamic Library"
        self.msg("msg", "Building Dynamic Library...", sender=self.name)
        for dll in raw_exe.master_raw.worm_list_DLL:
            self._buildDynamicLib(dll)
        return raw_exe
    
    def process_BuildCoff(self, raw_exe: RawExe) -> RawExe:
        raw_exe.last_process_name = "Process Build BIN"
        self.msg("msg", "Building BIN file...", sender=self.name)
        if len(raw_exe.getChildMods) == 0:
            self.msg("msg", "No modules to build BIN file.", sender=self.name)
            return raw_exe
        # check DLL to BIN
        bdll = []
        for var_name, mod_type in raw_exe.master_module.modCOFF.items():
            if mod_type.lower() == "dll":
                bdll.append(var_name)
        raw_exe = self._buildCOFF_DLL(raw_exe, bdll)


        return raw_exe

    def _buildCOFF_DLL(self, raw_exe: RawExe, var_name: list = []) -> RawExe:
        index = 0
        for mdll in raw_exe.master_raw.worm_list_DLL:
            if not mdll.raw_compiler:
                continue
            if index >= len(var_name):
                return raw_exe
            else:
                var = var_name[index]
            raw_exe.VAR[var] = mdll.raw_compiler.buildCoffName(var)
            update = {"__BUILD_COFF_FLAG" : True}
            mdll.raw_compiler.updateConfig(update)
            if not self._buildCOFF_render(raw_exe, mdll.raw_compiler):
                self.msg("error", "Skip BIN file.", sender=self.name)
                index += 1
                continue
            # change module to COFF
            mdll.master_module.fileType = "coff"
            # COFF is not readyAPP
            mdll.master_module.readyApp = False
            if raw_exe.master_raw.FLAG_NO_COMPILE:
                self.msg("msg", "NO COMPILE Flag. Skip Step.", sender=self.name)
                index += 1
            else:
                self.masterCompiler.startCompile(mdll, mdll.raw_compiler)
        return raw_exe
    
    def _buildCOFF_render(self, raw_exe: RawExe, raw_comp: RawCompiler) -> bool:
        # dual-base rendering
        cvar = ChainMap(raw_exe.VAR, raw_comp.conf)
        code = self.renderSingleTemplate(raw_comp.raw_code, cvar)
        check = raw_comp.updateConfig(code)
        if not check:
            self.msg("error", raw_exe.last_process_error, sender=self.name)
            return False
        return True
  

    def _buildDynamicLib(self, raw_exe: RawExe) -> RawExe:
        raw_exe.last_process_name = "Build Dynamic Library"
        self.msg("msg", f"Building Dynamic Library: {raw_exe.FILE_NAME}", sender=self.name)
        self._buildDefFile(raw_exe)
        self.executeProcessList(raw_exe, raw_exe.module_process)
        return raw_exe
    
    def _buildDefFile(self, raw_exe: RawExe) -> RawExe:
        raw_exe.last_process_name = "Build DEF file"
        self.msg("msg", f"Building DEF file: {raw_exe.dll_def_file_name}", sender=self.name)
        def_template = f"LIBRARY {raw_exe.final_output_name}\nEXPORTS\n"
        for ex_func in raw_exe.dll_def_func:
            def_template += f"\t{ex_func}\n"
        self.saveFile(raw_exe.dll_def_file_path, def_template)
        return raw_exe

    def process_BuildStaticLib(self, raw_object: RawExe) -> RawExe:
        raw_object.last_process_name = "Process Build Static Library"
        self.msg("msg", "Building static library....", sender=self.name)
        for lib in raw_object.master_raw.worm_list_LIB:
            lib = self._buildStaticLib(lib)
        return raw_object
    
    def _buildStaticLib(self, raw_object: RawExe) -> RawExe:
        raw_object.last_process_name = "Build Static Library"
        self.msg("msg", f"Build Static Library: {raw_object.FILE_NAME}", sender=self.name)
        self.executeProcessList(raw_object, raw_object.module_process)
        return raw_object
    
    def _buildRawModule(self, raw_exe: RawExe) -> RawExe:
        raw_exe.last_process_name = "Process Build Raw Module"
        self.msg("msg", f"Build Raw Module: {raw_exe.FILE_NAME}", sender=self.name)
        self.executeProcessList(raw_exe, raw_exe.module_process)
        return raw_exe
    
    def process_BuildRawModule(self, raw_exe: RawExe) -> RawExe:
        raw_exe.last_process_name = "Process Build Raw Module"
        self.msg("msg", "Building Raw Modules...", sender=self.name)
        for rmod in raw_exe.master_raw.worm_list_RMOD:
            rmod = self._buildRawModule(rmod)
        return raw_exe

    ###################################################################################################

    ######################################## PAYLOADS #################################################

    def _build_payload_parent(self, raw_exe: RawExe, process_list: list) -> RawExe:
        proc_list = self.prepareProcess(process_list)
        self.executeProcessList(raw_exe, proc_list)
        return raw_exe

    def _build_payload(self, raw_exe: RawExe) -> RawExe:
        self.msg("msg", f"Building PAYLOAD: '{raw_exe.NAME}'....", sender=self.name)
        if len(raw_exe.module_process) == 0:
            raw_exe.updateProcessCode(raw_exe.master_module.raw_code)
        else:
            # check payload process
            self.executeProcessList(raw_exe, raw_exe.module_process)

        # check parent module process
        parent_proc = raw_exe.master_module.owner.payloadProcess.get(raw_exe.NAME)
        if parent_proc:
            self._build_payload_parent(raw_exe, parent_proc)
        # update Variables
        raw_exe.VAR[raw_exe.NAME] = raw_exe.processCode
        return raw_exe

    def process_BuildPayload(self, raw_exe: RawExe) -> RawExe:
        raw_exe.last_process_name = "Process Build Payload"
        self.msg("msg", "Check for payloads...", sender=self.name)
        if len(raw_exe.master_raw.worm_list_PAYLOAD) == 0:
            self.msg("msg", "No Payloads to build. Skip step.", sender=self.name)
            return raw_exe
        for pay in raw_exe.master_raw.worm_list_PAYLOAD:
            self._build_payload(pay)
        return raw_exe
    

    ####### Bin process ##############
    def process_BinPayload(self, raw_exe: RawExe) -> RawExe:
        raw_exe.last_process_name = "Process Bin Payload"
        raw_exe.VAR[raw_exe.NAME] = raw_exe.master_module.raw_code
        return raw_exe


    ############# SAVE WORM AS PAYLOAD #########################
    def process_BuildWormAsPayload(self, raw_exe: RawExe) -> RawExe:
        raw_exe.last_process_name = "Process Build Worm As Payload"
        self.msg("msg", f"Add worm to payload library....", sender=self.name)
        if os.path.exists(raw_exe.final_output_fpath):
            self._build_as_bin_payload(raw_exe)
        else:
            self._build_as_raw_payload(raw_exe)

        return raw_exe
    
    def _build_as_bin_payload(self, raw_exe: RawExe) -> RawExe:
        raw_exe.last_process_name = "Build as bin payload"
        bin_name = f"BIN_{raw_exe.NAME}"
        try:
            shutil.copy2(raw_exe.final_output_fpath, os.path.join(self.DIR_LIB_BIN, bin_name))
            bin_size = os.stat(raw_exe.final_output_fpath).st_size
        except Exception as e:
            self.msg("error", f"[!!] ERROR Copying payload to library: {e} [!!]", sender=self.name)
            return raw_exe
        
        pv = self._get_worm_info(raw_exe)
        pv["INFO"] += f"# {pv['MASTER']} # {pv['MODS']} # Binary Payload created by You. Payload size: {bin_size} bytes."
        pv["BIN_NAME"] = bin_name
        bpay = Template(self.BIN_PAYLOAD_TEMPLATE)
        bpay = bpay.render(pv)
        fname = f"{raw_exe.NAME}.data"
        fpath = os.path.join(self.DIR_LIB_PAYLOAD, fname)
        if os.path.exists(fpath):
            self.msg("error", f"[!!] WARNING: Payload name: {raw_exe.NAME} exist. Will be replaced. [!!]", sender=self.name)
        try:
            with open(fpath, "w") as file:
                file.write(bpay)
        except Exception as e:
            self.msg("error", f"[!!] ERROR Save payload to library: {e} [!!]", sender=self.name)
            return raw_exe
        self.msg("msg", f"Payload: {raw_exe.NAME} was successfully added to the library. You can now find it in the 'payload' section", sender=self.name)

        return raw_exe

    
    def _build_as_raw_payload(self, raw_exe: RawExe) -> RawExe:
        raw_exe.last_process_name = "Build as raw payload"
        code = self.loadCode(raw_exe.fpath_src_file)
        pv = self._get_worm_info(raw_exe)
        pv["INFO"] += f"# {pv['MASTER']} # {pv['MODS']} # Payload created by You. Payload size: {len(code)} bytes."
        pv["CODE"] = code
        new = Template(self.RAW_PAYLOAD_TEMPLATE)
        new = new.render(pv)
        fname = f"{raw_exe.NAME}.data"
        fpath = os.path.join(self.DIR_LIB_PAYLOAD, fname)
        if os.path.exists(fpath):
            self.msg("error", f"[!!] WARNING: Payload name: {raw_exe.NAME} exist. Will be replaced. [!!]", sender=self.name)
        try:
            with open(fpath, "w") as file:
                file.write(new)
        except Exception as e:
            self.msg("error", f"[!!] ERROR Save payload to library: {e} [!!]", sender=self.name)
            return raw_exe
        self.msg("msg", f"Payload: {raw_exe.NAME} was successfully added to the library. You can now find it in the 'payload' section", sender=self.name)

        return raw_exe
    

    def _get_worm_info(self, raw_exe: RawExe) -> dict:
        winfo = {}
        mods = "Module Used: "
        for m in raw_exe.modules:
            mods += f"{m.name} "
        winfo["MODS"] = mods
        winfo["MASTER"] = f"Master Module: {raw_exe.master_module.name}"
        winfo["INFO"] = raw_exe.master_raw.EXTRA_MODULE_INFO
        winfo["NAME"] = raw_exe.NAME
        return winfo

    ####################################################################################################

    ##################### COMPILE ##############################################

    def process_Compile(self, raw_object: RawExe) -> RawExe:
        raw_object.last_process_name = "Process Compile"
        if not raw_object.compilerItem:
            self.msg("error", f"[!!] ERROR: No compiler for module: '{raw_object.master_module.name}'. [!!]", sender=self.name)
            raw_object.last_process_error = f"ERROR: No compiler for module: '{raw_object.master_module.name}'"
            raw_object.last_error = 1
            return raw_object
        comp = RawCompiler(raw_object, raw_object.compilerItem)
        raw_object.raw_compiler = comp
        # dual-base rendering
        cvar = ChainMap(raw_object.VAR, comp.conf)
        code = self.renderSingleTemplate(comp.raw_code, cvar)
        check = comp.updateConfig(code)
        if not check:
            self.msg("error", raw_object.last_process_error, sender=self.name)
            return raw_object
        # check for extra step
        self.build_ResFile(raw_object)
        self._checkExtraStep(raw_object)
        if raw_object.master_raw.FLAG_NO_COMPILE:
            self.msg("msg", "NO COMPILE Flag. Skip Step.", sender=self.name)
        else:
            self.masterCompiler.startCompile(raw_object)
        
        # Additional steps for PAYLOAD
        if raw_object.master_module.itemType == "payload":
            self._setupExePayload(raw_object)
        # Chain Tools
        self.buildChainTool(raw_object)
        return raw_object
    
    def _checkExtraStep(self, raw_exe: RawExe) -> RawExe:
        # check Master Worm
        # if raw_exe == raw_exe.MASTER_WORM:
        #     if raw_exe.master_module.fileType == "dll":
        #         self._buildDefFile(raw_exe)

        if raw_exe.master_module.fileType == "dll":
            self._buildDefFile(raw_exe)

        return raw_exe
    
    
    def _setupExePayload(self, raw_exe: RawExe) -> RawExe:
        # Update Variables
        # Adding binary code to variables
        bin_code = self.loadCodeBin(raw_exe.final_output_fpath)
        if not bin_code:
            bin_code = b""
        raw_exe.updateProcessCode(bin_code)
        self.msg("dev", "Update variables.", sender=self.name)
        return raw_exe
    
    def build_ResFile(self, raw_exe: RawExe) -> RawExe:
        raw_exe.last_process_name = "Build Resources Script"
        self.msg("msg", "Builiding RC file....", sender=self.name)
        if not raw_exe.rcScript:
            self.msg("msg", "No script to build. Skip step.", sender=self.name)
            return raw_exe
        code = self.renderSingleTemplate(raw_exe.rcScript.raw_code, raw_exe.VAR)
        self.saveFile(raw_exe.raw_compiler.RC_script_fpath, code)
        return raw_exe
    

    ###################################################################################

    def process_FinalStep(self, raw_object: RawExe) -> RawExe:
        raw_object.last_process_name = "Process Final Step"
        # copying file
        self.msg("msg", "Copying necessary files for the worm to run...", sender=self.name)
        master = raw_object.master_raw
        tpath = master.dir_ready_app
        error_flag = False
        for name, fpath in master.addReadyApp.items():
            self.msg("msg", f"Copying file: {name}", sender=self.name)
            try:
                shutil.copy2(fpath, os.path.join(tpath, name))
            except Exception as e:
                self.msg("error", f"[!!] ERROR Copying file: '{name}' : {e} [!!]", sender=self.name)
                error_flag = True
        if error_flag:
            self.msg("error", "WARNING: Not all processes were performed correctly.", sender=self.name)
        else:
            self.msg("msg", f"DONE ! Worm and all files necessary for its operation are located in the directory: {tpath}", sender=self.name)
        return raw_object
    
    #####################################################################################

    ###################################### SHADOWS #######################################

    def _shadow_code(self, raw_exe: RawExe, shadow_mod: object) -> RawExe:
        self.msg("msg", f"Process Shadow: {shadow_mod.name}....", sender=self.name)
        sh_mod = self.SpecialModules.getModule("shadow", shadow_mod.name)
        if not sh_mod:
            return raw_exe
        if sh_mod.SHADOW_TYPE == "shellcode":
            return self._shadow_shellcode(raw_exe, shadow_mod, sh_mod)
        code = self.loadCode(raw_exe.fpath_src_file)
        
        code = shadow_mod.raw_code + "\n" + code
        if not code:
            return raw_exe
        code = sh_mod.PROCESS(code, raw_exe.VAR)
        # merge code
        if shadow_mod.shadowRender:
            sh_code = self.renderSingleTemplate(shadow_mod.raw_code, raw_exe.VAR)
            shadow_mod.addCode(sh_code)
        code = shadow_mod.raw_code + "\n" + code
        self.saveFile(raw_exe.fpath_src_file, code)
        self.msg("msg", f"Process Shadow: {shadow_mod.name} done.", sender=self.name)
        return raw_exe
    
    def _shadow_shellcode(self, raw_exe: RawExe, shadow_lib_mod: object, sh_mod: object) -> RawExe:
        self.msg("msg", "Shadow Shellcode.....", sender=self.name)
        ## Process shadow
        raw_exe.updateProcessCode(sh_mod.PROCESS(shadow_lib_mod.raw_code, raw_exe.VAR))
        self.saveFile(raw_exe.fpath_src_file, raw_exe.processCode)
        ## extra Process Step
        if len(sh_mod.EXTRA_PROCESS_STEP) > 0:
            self.msg("msg", "Preapre extra process step for shadow....", sender=self.name)
            extra = self.prepareProcess(sh_mod.EXTRA_PROCESS_STEP)
            self.executeProcessList(raw_exe, extra)
            self.msg("msg", "Shadow complete.", sender=self.name)
        return raw_exe


    def process_ShadowCode(self, raw_exe: RawExe) -> RawExe:
        raw_exe.last_process_name = "Process Shadow Code"
        self.msg("msg", "Check for shadows...", sender=self.name)
        for mod in raw_exe.modules:
            if mod.itemType == "shadow":
                self._shadow_code(raw_exe, mod)
        
        return raw_exe

#####################################################################################


    def process_ExtractShellcode(self, raw_exe: RawExe) -> RawExe:
        raw_exe.last_process_name = "Process Extract Shellcode"
        self.msg("msg", "Extracting shellcode...", sender=self.name)
        if not raw_exe.final_bin_path:
            self.msg("error", "[!!] No Shellcode. [!!]", sender=self.name)
            return raw_exe
        if not os.path.exists(raw_exe.final_bin_path):
            self.msg("error", f"[!!] ERROR: Shellcode file path: '{raw_exe.final_shellcode_path}' does not exists. [!!]", sender=self.name)
            return raw_exe
        
        bin_path = Path(raw_exe.final_bin_path)
        try:
            shell_byte = bin_path.read_bytes()
        except Exception as e:
            self.msg("error", f"[!!] ERROR reading bytes from bin file: {e} [!!]", sender=self.name)
            return raw_exe
        
        # /x01 /xa3 format ( C-style string escapes )
        data = "".join(f"\\x{byte:02x}" for byte in shell_byte)
        fpath = os.path.join(raw_exe.fpath_dir_output, f"{raw_exe.NAME}_shellcode_string_escape.txt")
        self.saveFile(fpath, data)

        # 0x01, 0xA3 format ( C-array / byte array )
        data = ", ".join(f"0x{byte:02x}" for byte in shell_byte)
        fpath = os.path.join(raw_exe.fpath_dir_output, f"{raw_exe.NAME}_shellcode_byte_array.txt")
        self.saveFile(fpath, data)
        if raw_exe.master_raw.FLAG_BUILD_SHELLCODE_PAYLOAD:
            self.saveShellcodeAsPayload(raw_exe, data, len(shell_byte))
        if raw_exe.master_raw.FLAG_BUILD_SHELLCODE_FOOD:
            self.saveShellcodeAsFood(raw_exe, data, len(shell_byte))
        
        # Put shellcode to variables
        raw_exe.VAR["_SHELLCODE"] = data
        raw_exe.VAR["_SHELLCODE_LENGTH"] = len(shell_byte)


        # 31c05068b8 format ( Hex-dump )
        data = "".join(f"{byte:02x}" for byte in shell_byte)
        fpath = os.path.join(raw_exe.fpath_dir_output, f"{raw_exe.NAME}_shellcode_hexdump.txt")
        self.saveFile(fpath, data)

        self.msg("msg", f"Shellcode built. Shellcode length: {len(shell_byte)} bytes.", sender=self.name)
        self.msg("msg", f"Shellcode files saved. Check {raw_exe.fpath_dir_output} directory.", sender=self.name)



        return raw_exe


    def saveShellcodeAsPayload(self, raw_exe: RawExe, shellcode_str: str, shellcode_len: int) -> RawExe:
        pv = {}
        pv["NAME"] = self.RWB.wormName
        pinfo = raw_exe.master_raw.EXTRA_MODULE_INFO
        pinfo += f"# Shellcode generated by Draconus. Shellcode length: {shellcode_len} bytes."
        pv["INFO"] = pinfo
        pv["SHELLCODE"] = shellcode_str
        code = Template(self.SHELLCODE_PAYLOAD_TEMPLATE)
        code = code.render(pv)
        fname = f"{raw_exe.NAME}.data"
        fpath = os.path.join(self.DIR_LIB_PAYLOAD, fname)
        if os.path.exists(fpath):
            self.msg("error", f"[!!] WARNING: Payload name: {raw_exe.NAME} exist. Will be replaced. [!!]", sender=self.name)
        try:
            with open(fpath, "w") as file:
                file.write(code)
        except Exception as e:
            self.msg("error", f"[!!] ERROR Save payload to library: {e} [!!]", sender=self.name)
            return raw_exe
        self.msg("msg", f"Payload: {raw_exe.NAME} was successfully added to the library. You can now find it in the 'payload' section", sender=self.name)

        return raw_exe


    def saveShellcodeAsFood(self, raw_exe: RawExe, shellcode_str: str, shellcode_len: int) -> RawExe:
        pv = {}
        pv["NAME"] = self.RWB.wormName
        pinfo = raw_exe.master_raw.EXTRA_MODULE_INFO
        pinfo += f"# Shellcode generated by Draconus. Shellcode length: {shellcode_len} bytes."
        pv["INFO"] = pinfo
        pv["SHELLCODE"] = shellcode_str
        code = Template(self.SHELLCODE_FOOD_TEMPLATE)
        code = code.render(pv)
        fname = f"{raw_exe.NAME}.data"
        fpath = os.path.join(self.DIR_LIB_FOOD, fname)
        if os.path.exists(fpath):
            self.msg("error", f"[!!] WARNING: FOOD name: {raw_exe.NAME} exist. Will be replaced. [!!]", sender=self.name)
        try:
            with open(fpath, "w") as file:
                file.write(code)
        except Exception as e:
            self.msg("error", f"[!!] ERROR Save Food to library: {e} [!!]", sender=self.name)
            return raw_exe
        self.msg("msg", f"Food: {raw_exe.NAME} was successfully added to the library. You can now find it in the 'food' section", sender=self.name)

        return raw_exe

    
    #########################################################################################################################

    ############### CHAIN TOOLS ############################################

    def _get_chain_tool(self, raw_exe: RawExe, tool_name: str, target_module_name: str, args: list) -> Union[object, None]:
        for target in raw_exe.master_raw.allRawExe:
            if target.master_module.name == target_module_name:
                data = self.loadCodeBin(target.final_output_fpath)
                # if not data:
                #     self.msg("error", f"[!!] ERROR: Can't load data from module: {target_module_name} [!!]", sender=self.name)
                #     return None
                send_args = tuple(args)
                ctool = self.chainTOOLS.getTool(tool_name, data, *send_args)
                if not ctool:
                    self.msg("error", f"[!!] ERROR: ChainTool: {tool_name} does not exist. [!!]", sender=self.name)
                    raw_exe.last_error = 1
                    raw_exe.last_process_error = f"ChainTool: {tool_name} does not exist."
                    return None
                return ctool
    
    def _chain_tool_find_target_dll(self, raw_exe: RawExe, tool_name: str, args: list) -> Union[object, None]:
        for mdll in raw_exe.master_raw.worm_list_DLL:
            if os.path.exists(mdll.final_output_fpath):
                ctool = self._get_chain_tool(raw_exe, tool_name, mdll.master_module.name, args)
                return ctool
                

    def buildChainTool(self, raw_exe: RawExe) -> None:
        for mod in raw_exe.master_raw.allMods:
            for k, i in mod.chainTOOL.items():
                if k in raw_exe.VAR:
                    if raw_exe.VAR[k] != None:
                        continue
                if raw_exe.master_module.name == i[1]:
                    ctool = self._get_chain_tool(raw_exe, i[0], i[1], i[2])
                    # if not ctool:
                    #     return None
                    raw_exe.VAR[k] = ctool
                    continue
                # Searching for linking modules
                if i[1].startswith("_"):
                    ctool = self._chain_tool_find_target_dll(raw_exe, i[0], i[2])
                    raw_exe.VAR[k] = ctool
                    continue
                # Checking if the data is ready
                if raw_exe.VAR.get(i[1]):
                    ctool = self._get_chain_tool(raw_exe, i[0], i[1], i[2])
                    # if not ctool:
                    #     return None
                    raw_exe.VAR[k] = ctool
                    continue
                
    #########################################################################################################################
    ######## OUTSIDE MODULES ####################

    def process_BuildOutsidePayload(self, raw_exe: RawExe) -> RawExe:
        raw_exe.last_process_name = "Process Build Outside Payload"
        self.saveFileBin(raw_exe.final_output_fpath, raw_exe.processCode)
        # update Variables
        raw_exe.VAR[raw_exe.NAME] = raw_exe.processCode
        # Chain Tools
        self.buildChainTool(raw_exe)
        return raw_exe
        
    ######## OTHER BINARY OUTPUT ####################

    def process_SrcToBin(self, raw_exe: RawExe) -> RawExe:
        raw_exe.last_process_name = "Process Source Code to Binary Code"
        try:
            with open(raw_exe.fpath_src_file, "r") as file:
                src_data = file.read()
        except Exception as e:
            raw_exe.last_error = 1
            raw_exe.last_process_error = f"ERROR: Reading source code file: {e}"
            self.msg("error", f"[!!] ERROR: Reading src code {raw_exe.fpath_src_file}. Error: {e} [!!]", sender=self.name)
            return raw_exe
        
        try:
            src_data = src_data.encode("utf-8")
        except Exception as e:
            raw_exe.last_error = 1
            raw_exe.last_process_error = f"ERROR: Convert str data to binary data: {e}"
            self.msg("error", f"[!!] ERROR: Convert str data to bytes data: {e} [!!]", sender=self.name)
            return raw_exe
        
        
        self.saveFileBin(raw_exe.fpath_src_file, src_data)
        return raw_exe

                    

    #########################################################################################################################
    #################### BUILD WORM ####################################

    def process_BuildWorm(self, raw_exe: RawExe) -> RawExe:
        raw_exe.last_process_name = "Process Build Worm"

        # Move the finished PAYLOADs to the "ReadyApp" directory
        for payload in raw_exe.master_raw.worm_list_PAYLOAD:
            if payload.master_module.owner == raw_exe.master_raw.worm_master:
                self.msg("msg", f"Copying ready Payload: {raw_exe.NAME} .", sender=self.name)
                try:
                    shutil.copy2(payload.final_output_fpath, raw_exe.final_output_fpath)
                except Exception as e:
                    self.msg("error", f"[!!] ERROR: Copying ready Payload: {e} [!!]", sender=self.name)

        # ## Saving the code file as final.
        # final_data = self.loadCodeBin(raw_exe.fpath_src_file)
        # # final_data = final_data.lstrip()
        
        # self.saveFileBin(raw_exe.final_output_fpath, final_data)
        return raw_exe




