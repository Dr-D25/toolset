import streamlit as st
import struct
import capstone
from io import BytesIO

st.set_page_config(page_title="Dr.D25 Toolset", layout="wide")

st.markdown("""
<style>
    .stApp {
        background-color: #0b0f1a;
        font-family: 'Courier New', monospace;
    }
    h1, h2, h3, .stMarkdown, .stTextInput, .stSelectbox, .stRadio, .stButton, .stInfo, .stSuccess, .stWarning, .stError {
        color: #00ff41 !important;
        font-family: 'Courier New', monospace !important;
    }
    html, body, .stApp, .stMarkdown, .stTextInput, .stSelectbox, .stRadio, .stButton, .stInfo, .stSuccess, .stWarning, .stError {
        font-size: 18px !important;
    }
    h1 { font-size: 32px !important; }
    h2 { font-size: 26px !important; }
    h3 { font-size: 22px !important; }
    .stTextInput input, .stTextArea textarea {
        background-color: #111827 !important;
        color: #00ff41 !important;
        border: 1px solid #00ff41 !important;
        font-size: 18px !important;
        font-family: 'Courier New', monospace !important;
    }
    .stTextArea textarea {
        background-color: #111827 !important;
        color: #00ff41 !important;
        border: 1px solid #00ff41 !important;
    }
    .stButton button {
        background-color: #111827 !important;
        color: #00ff41 !important;
        border: 1px solid #00ff41 !important;
        font-size: 18px !important;
        font-family: 'Courier New', monospace !important;
    }
    .stButton button:hover {
        background-color: #00ff41 !important;
        color: #0b0f1a !important;
    }
    .stSelectbox select {
        background-color: #111827 !important;
        color: #00ff41 !important;
        border: 1px solid #00ff41 !important;
        font-size: 18px !important;
        font-family: 'Courier New', monospace !important;
    }
    .stRadio label {
        color: #00ff41 !important;
        font-size: 18px !important;
        font-family: 'Courier New', monospace !important;
    }
    .stMarkdown code, .stMarkdown pre {
        background-color: #111827 !important;
        color: #00ff41 !important;
        border: 1px solid #00ff41;
        padding: 10px;
        border-radius: 5px;
        font-size: 18px !important;
        font-family: 'Courier New', monospace !important;
    }
    .stInfo, .stSuccess, .stWarning, .stError {
        background-color: #111827 !important;
        border-color: #00ff41 !important;
        color: #00ff41 !important;
        font-size: 18px !important;
    }
    .flag-block {
        background-color: #111827 !important;
        padding: 8px 12px;
        border-radius: 5px;
        border: 1px solid #00ff41;
        text-align: center;
        font-weight: bold;
        font-size: 18px !important;
    }
    .caption {
        color: #00ff41 !important;
        font-size: 16px !important;
        opacity: 0.8;
    }
</style>
""", unsafe_allow_html=True)

st.title("💀 Dr.D25 Toolset")
st.markdown("### 32‑bit ASM Calculator & x64 Assembler/Disassembler & File Disassembler")

tab_calc, tab_asm, tab_disasm = st.tabs(["🧮 Калькулятор", "⚙️ ASM Tool", "📁 File Disassembler"])


# ВКЛАДКА 1: КАЛЬКУЛЯТОР
with tab_calc:
    if "calc_op1" not in st.session_state:
        st.session_state.calc_op1 = ""
    if "calc_op2" not in st.session_state:
        st.session_state.calc_op2 = ""
    if "calc_operation" not in st.session_state:
        st.session_state.calc_operation = "ADD"
    if "calc_flags" not in st.session_state:
        st.session_state.calc_flags = {f: 0 for f in ["CF", "ZF", "SF", "OF", "AF", "PF"]}
    if "calc_result" not in st.session_state:
        st.session_state.calc_result = 0
    if "calc_edx" not in st.session_state:
        st.session_state.calc_edx = 0
    if "calc_eax" not in st.session_state:
        st.session_state.calc_eax = 0
    if "calc_show_edx_eax" not in st.session_state:
        st.session_state.calc_show_edx_eax = False

    def parse_input(s: str) -> int:
        s = s.strip()
        if not s:
            return 0
        if s.startswith(("0x", "0X")):
            return int(s, 16) & 0xFFFFFFFF
        if s.startswith(("0b", "0B")):
            return int(s, 2) & 0xFFFFFFFF
        try:
            return int(s, 10) & 0xFFFFFFFF
        except ValueError:
            return int(s, 16) & 0xFFFFFFFF

    def fmt_hex(val: int) -> str:
        return f"0x{val:08X}"

    def fmt_dec_unsigned(val: int) -> str:
        return str(val)

    def fmt_dec_signed(val: int) -> str:
        if val >= 0x80000000:
            return str(val - 0x100000000)
        return str(val)

    def fmt_bin(val: int) -> str:
        s = format(val, "032b")
        return " ".join(s[i:i+4] for i in range(0, 32, 4))

    def fmt_text(val: int) -> str:
        try:
            b = struct.pack("<I", val)
            null_pos = b.find(b'\x00')
            if null_pos == -1:
                if all(32 <= x < 127 for x in b):
                    return b.decode("ascii")
                else:
                    return "⟨непеч.⟩"
            else:
                s = b[:null_pos]
                if s and all(32 <= x < 127 for x in s):
                    return s.decode("ascii")
                else:
                    return "⟨непеч.⟩"
        except:
            return "⟨ошибка⟩"

    def compute(op1_str: str, op2_str: str, operation: str):
        a = parse_input(op1_str)
        b = parse_input(op2_str)
        result = 0
        flags = {f: 0 for f in ["CF", "ZF", "SF", "OF", "AF", "PF"]}
        edx = 0
        eax = 0
        show_edx_eax = False

        if operation == "ADD":
            result = (a + b) & 0xFFFFFFFF
            flags["CF"] = 1 if (a + b) > 0xFFFFFFFF else 0
            a_s = (a >> 31) & 1
            b_s = (b >> 31) & 1
            r_s = (result >> 31) & 1
            flags["OF"] = 1 if (a_s == b_s and a_s != r_s) else 0
        elif operation == "SUB":
            result = (a - b) & 0xFFFFFFFF
            flags["CF"] = 1 if a < b else 0
            a_s = (a >> 31) & 1
            b_s = (b >> 31) & 1
            r_s = (result >> 31) & 1
            flags["OF"] = 1 if (a_s != b_s and a_s != r_s) else 0
        elif operation == "MUL":
            full = a * b
            eax = full & 0xFFFFFFFF
            edx = (full >> 32) & 0xFFFFFFFF
            result = eax
            flags["CF"] = 1 if edx != 0 else 0
            flags["OF"] = 1 if edx != 0 else 0
            show_edx_eax = True
        elif operation == "DIV":
            if b == 0:
                st.error("❌ Деление на ноль!")
                return None, None, None, None, False
            quotient = a // b
            remainder = a % b
            eax = quotient & 0xFFFFFFFF
            edx = remainder & 0xFFFFFFFF
            result = eax
            show_edx_eax = True
            flags["ZF"] = 1 if eax == 0 else 0
            flags["SF"] = (eax >> 31) & 1
            parity = bin(eax & 0xFF).count("1") % 2
            flags["PF"] = 1 if parity == 0 else 0
        elif operation == "AND":
            result = a & b
            flags["CF"] = 0
            flags["OF"] = 0
        elif operation == "OR":
            result = a | b
            flags["CF"] = 0
            flags["OF"] = 0
        elif operation == "XOR":
            result = a ^ b
            flags["CF"] = 0
            flags["OF"] = 0
        elif operation == "NOT":
            result = (~a) & 0xFFFFFFFF
            flags["CF"] = 0
            flags["OF"] = 0
        elif operation == "SHL":
            shift = b & 0x1F
            result = (a << shift) & 0xFFFFFFFF
            flags["CF"] = (a >> (32 - shift)) & 1 if shift > 0 else 0
            if shift == 1:
                flags["OF"] = 1 if ((a >> 31) & 1) != ((result >> 31) & 1) else 0
            else:
                flags["OF"] = 0
        elif operation == "SHR":
            shift = b & 0x1F
            result = (a >> shift) & 0xFFFFFFFF
            flags["CF"] = (a >> (shift - 1)) & 1 if shift > 0 else 0
            if shift == 1:
                flags["OF"] = 1 if ((a >> 31) & 1) != ((result >> 31) & 1) else 0
            else:
                flags["OF"] = 0
        elif operation == "ROL":
            shift = b & 0x1F
            if shift == 0:
                result = a
                flags["CF"] = 0
            else:
                result = ((a << shift) | (a >> (32 - shift))) & 0xFFFFFFFF
                flags["CF"] = (a >> (32 - shift)) & 1
            flags["OF"] = 0
        elif operation == "ROR":
            shift = b & 0x1F
            if shift == 0:
                result = a
                flags["CF"] = 0
            else:
                result = ((a >> shift) | (a << (32 - shift))) & 0xFFFFFFFF
                flags["CF"] = (a >> (shift - 1)) & 1
            flags["OF"] = 0
        else:
            st.warning("Неизвестная операция")
            return None, None, None, None, False

        if operation not in ("DIV", "MUL"):
            flags["ZF"] = 1 if result == 0 else 0
            flags["SF"] = (result >> 31) & 1
            parity = bin(result & 0xFF).count("1") % 2
            flags["PF"] = 1 if parity == 0 else 0
        if operation == "MUL":
            flags["ZF"] = 1 if eax == 0 else 0
            flags["SF"] = (eax >> 31) & 1
            parity = bin(eax & 0xFF).count("1") % 2
            flags["PF"] = 1 if parity == 0 else 0

        return result, flags, edx, eax, show_edx_eax

    col_left, col_right = st.columns([1, 1.5], gap="small")
    with col_left:
        st.subheader("Ввод", anchor=False)
        op1 = st.text_input("OP1", value=st.session_state.calc_op1, key="calc_op1_input")
        op2 = st.text_input("OP2", value=st.session_state.calc_op2, key="calc_op2_input")
        operation = st.selectbox(
            "Операция",
            ["ADD", "SUB", "MUL", "DIV", "AND", "OR", "XOR", "NOT", "SHL", "SHR", "ROL", "ROR"],
            index=["ADD", "SUB", "MUL", "DIV", "AND", "OR", "XOR", "NOT", "SHL", "SHR", "ROL", "ROR"].index(st.session_state.calc_operation),
            key="calc_operation_select"
        )
        if st.button("🧮 Вычислить", type="primary", use_container_width=True):
            res, fl, edx, eax, show = compute(op1, op2, operation)
            if res is not None:
                st.session_state.calc_result = res
                st.session_state.calc_flags = fl
                st.session_state.calc_edx = edx
                st.session_state.calc_eax = eax
                st.session_state.calc_show_edx_eax = show
                st.session_state.calc_op1 = op1
                st.session_state.calc_op2 = op2
                st.session_state.calc_operation = operation
                st.rerun()

        st.divider()
        st.subheader("Флаги", anchor=False)
        flag_names = ["CF", "ZF", "SF", "OF", "AF", "PF"]
        st.caption("CF‑перенос, ZF‑нуль, SF‑знак, OF‑переполнение, AF‑вспом., PF‑чётность")
        cols_flags = st.columns(6, gap="small")
        for i, f in enumerate(flag_names):
            val = st.session_state.calc_flags.get(f, 0)
            color = "#ff4b4b" if val else "#666666"
            with cols_flags[i]:
                st.markdown(
                    f"<div style='text-align:center; font-weight:bold; color:{color}; background:#111827; padding:5px 0; border-radius:5px; border:1px solid #00ff41;'>{f}={val}</div>",
                    unsafe_allow_html=True
                )

    with col_right:
        st.subheader("Результат", anchor=False)
        res = st.session_state.calc_result
        st.markdown(f"**HEX**  `{fmt_hex(res)}`")
        st.markdown(f"**DEC (unsigned)**  `{fmt_dec_unsigned(res)}`")
        st.markdown(f"**DEC (signed)**   `{fmt_dec_signed(res)}`")
        st.markdown(f"**BIN**  `{fmt_bin(res)}`")
        st.markdown(f"**TEXT**  `{fmt_text(res)}`")
        if st.session_state.calc_show_edx_eax:
            st.info(f"**EDX:EAX**  `{fmt_hex(st.session_state.calc_edx)}:{fmt_hex(st.session_state.calc_eax)}`")
        st.divider()
        st.subheader("Конвертер", anchor=False)
        with st.expander("Преобразовать число", expanded=False):
            convert_input = st.text_input("Введите число", value="0x1234")
            if st.button("Конвертировать"):
                try:
                    val = parse_input(convert_input)
                    st.write(f"**HEX** `{fmt_hex(val)}`")
                    st.write(f"**DEC** `{fmt_dec_unsigned(val)}` / `{fmt_dec_signed(val)}`")
                    st.write(f"**BIN** `{fmt_bin(val)}`")
                    st.write(f"**OCT** `{oct(val)}`")
                except Exception as e:
                    st.error(f"Ошибка: {e}")

# ВКЛАДКА 2: ASSEMBLER / DISASSEMBLER (x64)
with tab_asm:
    try:
        import keystone
        ASM_LIBS_OK = True
    except ImportError:
        ASM_LIBS_OK = False
        ASM_ERR = "keystone-engine не установлен"

    if not ASM_LIBS_OK:
        st.error(f"❌ {ASM_ERR}")
        st.info("Установите: `pip install keystone-engine capstone`")
    else:
        if "asm_mode" not in st.session_state:
            st.session_state.asm_mode = "Assembler"
        if "asm_input_text" not in st.session_state:
            st.session_state.asm_input_text = "mov eax, 1"
        if "asm_output" not in st.session_state:
            st.session_state.asm_output = ""

        def assemble(code: str) -> str:
            try:
                ks = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_64)
                encoding, count = ks.asm(code)
                if encoding:
                    hex_bytes = " ".join(f"{b:02x}" for b in encoding)
                    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
                    disasm = md.disasm(bytes(encoding), 0x0)
                    disasm_text = "\n".join(f"0x{i.address:x}: {i.bytes.hex()} {i.mnemonic} {i.op_str}" for i in disasm)
                    return f"**Байты:** `{hex_bytes}`\n\n**Дизассемблировано:**\n```\n{disasm_text}\n```"
                else:
                    return "❌ Ошибка: не удалось сгенерировать байты"
            except Exception as e:
                return f"❌ Ошибка ассемблирования: {e}"

        def disassemble(hex_str: str) -> str:
            try:
                hex_str = hex_str.replace(" ", "")
                if len(hex_str) % 2 != 0:
                    return "❌ Ошибка: нечётное количество символов"
                bytes_data = bytes.fromhex(hex_str)
                md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
                disasm = md.disasm(bytes_data, 0x0)
                result = []
                for i in disasm:
                    result.append(f"0x{i.address:x}: {i.bytes.hex()} {i.mnemonic} {i.op_str}")
                if result:
                    return "\n".join(result)
                else:
                    return "❌ Не удалось дизассемблировать"
            except Exception as e:
                return f"❌ Ошибка дизассемблирования: {e}"

        col_left_asm, col_right_asm = st.columns([1, 1.5], gap="small")
        with col_left_asm:
            st.subheader("Ввод", anchor=False)
            mode = st.radio(
                "Режим",
                ["Assembler", "Disassembler"],
                horizontal=True,
                index=0 if st.session_state.asm_mode == "Assembler" else 1,
                key="asm_mode_radio"
            )
            st.session_state.asm_mode = mode

            if mode == "Assembler":
                input_text = st.text_area(
                    "Введите инструкцию (например, `mov eax, 1`)",
                    value=st.session_state.asm_input_text if st.session_state.asm_mode == "Assembler" else "mov eax, 1",
                    height=100,
                    key="asm_input_area"
                )
                st.caption("Поддерживаются инструкции x64 (Intel синтаксис)")
            else:
                input_text = st.text_area(
                    "Введите опкод в hex (например, `b8 01 00 00 00`)",
                    value=st.session_state.asm_input_text if st.session_state.asm_mode == "Disassembler" else "b8 01 00 00 00",
                    height=100,
                    key="disasm_input_area"
                )
                st.caption("Байты разделяйте пробелами")

            if st.button("🚀 Выполнить", type="primary", use_container_width=True):
                st.session_state.asm_input_text = input_text
                if mode == "Assembler":
                    result = assemble(input_text)
                else:
                    result = disassemble(input_text)
                st.session_state.asm_output = result
                st.rerun()

        with col_right_asm:
            st.subheader("Результат", anchor=False)
            if st.session_state.asm_output:
                st.markdown(st.session_state.asm_output)
            else:
                st.info("Введите данные и нажмите «Выполнить»")

# ВКЛАДКА 3: ДИЗАССЕМБЛЕР ФАЙЛОВ (PE/ELF/Raw)
with tab_disasm:
    try:
        import pefile
        from elftools.elf.elffile import ELFFile
        DISASM_LIBS_OK = True
    except ImportError as e:
        DISASM_LIBS_OK = False
        DISASM_ERR = str(e)

    if not DISASM_LIBS_OK:
        st.error(f"❌ Библиотеки для дизассемблера файлов не установлены: {DISASM_ERR}")
        st.info("Установите: `pip install pefile pyelftools`")
    else:
        if "disasm_file_data" not in st.session_state:
            st.session_state.disasm_file_data = None
        if "disasm_file_type" not in st.session_state:
            st.session_state.disasm_file_type = None
        if "disasm_arch" not in st.session_state:
            st.session_state.disasm_arch = "x86 64-bit"
        if "disasm_output" not in st.session_state:
            st.session_state.disasm_output = ""

        col_left_dis, col_right_dis = st.columns([1, 1.5], gap="small")

        with col_left_dis:
            st.subheader("Загрузка файла", anchor=False)
            uploaded_file = st.file_uploader("Выберите файл (PE, ELF, или raw)", type=["exe", "dll", "sys", "elf", "bin", ""])

            if uploaded_file is not None:
                file_bytes = uploaded_file.read()
                st.session_state.disasm_file_data = file_bytes
                if file_bytes[:2] == b'MZ':
                    file_type = "PE"
                elif file_bytes[:4] == b'\x7fELF':
                    file_type = "ELF"
                else:
                    file_type = "Raw"
                st.session_state.disasm_file_type = file_type
                st.info(f"Формат: {file_type}")

                if file_type == "PE":
                    pe = pefile.PE(data=file_bytes)
                    machine = pe.FILE_HEADER.Machine
                    if machine == pefile.MACHINE_TYPE['IMAGE_FILE_MACHINE_I386']:
                        default_arch = "x86 32-bit"
                    elif machine == pefile.MACHINE_TYPE['IMAGE_FILE_MACHINE_AMD64']:
                        default_arch = "x86 64-bit"
                    else:
                        default_arch = "x86 32-bit"
                elif file_type == "ELF":
                    elffile = ELFFile(BytesIO(file_bytes))
                    if elffile.elfclass == 32:
                        default_arch = "x86 32-bit"
                    elif elffile.elfclass == 64:
                        default_arch = "x86 64-bit"
                    else:
                        default_arch = "x86 32-bit"
                else:
                    default_arch = "x86 64-bit"

                arch_options = ["x86 32-bit", "x86 64-bit"]
                arch_index = arch_options.index(default_arch) if default_arch in arch_options else 0
                selected_arch = st.radio(
                    "Архитектура",
                    arch_options,
                    index=arch_index,
                    key="disasm_arch_radio"
                )
                st.session_state.disasm_arch = selected_arch

                if file_type == "PE":
                    pe = pefile.PE(data=file_bytes)
                    sections = [(s.Name.decode().strip('\x00'), s) for s in pe.sections]
                    if not sections:
                        st.warning("Файл не содержит секций")
                        data = b''
                        base_addr = 0
                    else:
                        section_names = [f"{name} (VA: 0x{section.VirtualAddress:08x}, size: {section.SizeOfRawData})" for name, section in sections]
                        selected_idx = st.selectbox("Выберите секцию", range(len(section_names)), format_func=lambda i: section_names[i])
                        selected_section = sections[selected_idx][1]
                        data = selected_section.get_data()
                        base_addr = selected_section.VirtualAddress
                elif file_type == "ELF":
                    elffile = ELFFile(BytesIO(file_bytes))
                    sections = [s for s in elffile.iter_sections() if s.header.sh_size > 0]
                    if not sections:
                        st.warning("Нет секций с данными")
                        data = b''
                        base_addr = 0
                    else:
                        section_names = [f"{s.name} (адрес: 0x{s.header.sh_addr:x}, размер: {s.header.sh_size})" for s in sections]
                        selected_idx = st.selectbox("Выберите секцию", range(len(section_names)), format_func=lambda i: section_names[i])
                        selected_section = sections[selected_idx]
                        data = selected_section.data()
                        base_addr = selected_section.header.sh_addr
                else:
                    data = file_bytes
                    base_addr = 0
                    st.info("Файл распознан как Raw (без структуры). Дизассемблер покажет весь файл.")

                if data:
                    arch_map = {
                        "x86 32-bit": (capstone.CS_ARCH_X86, capstone.CS_MODE_32),
                        "x86 64-bit": (capstone.CS_ARCH_X86, capstone.CS_MODE_64),
                    }
                    arch, mode = arch_map[st.session_state.disasm_arch]
                    md = capstone.Cs(arch, mode)
                    md.detail = True
                    disasm = md.disasm(data, base_addr)

                    output_lines = []
                    for insn in disasm:
                        addr = f"0x{insn.address:x}"
                        hex_bytes = " ".join(f"{b:02x}" for b in insn.bytes)
                        line = f"{addr:12} {hex_bytes:24} {insn.mnemonic:10} {insn.op_str}"
                        output_lines.append(line)
                    if output_lines:
                        disasm_text = "\n".join(output_lines)
                    else:
                        disasm_text = "❌ Не удалось дизассемблировать (возможно, данные не являются кодом)."

                    st.session_state.disasm_output = disasm_text

        with col_right_dis:
            st.subheader("Результат дизассемблирования", anchor=False)
            if st.session_state.disasm_output:
                st.text_area("Дизассемблер", st.session_state.disasm_output, height=500)
            else:
                st.info("Загрузите файл и выберите секцию.")