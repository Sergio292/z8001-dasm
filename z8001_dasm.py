#!/usr/bin/env python3
"""
Z8001 Segmented Mode Disassembler for Italtel UT100 / Olivetti M20 ROM
Based on Zilog PLZ/ASM Manual
"""

import sys
import string

class Z8001Disasm:
    def __init__(self, data, start_addr=0):
        self.data = data
        self.pc = start_addr
        self.segmented = True

    def fetch_word(self):
        if self.pc + 1 >= len(self.data):
            return None
        word = (self.data[self.pc] << 8) | self.data[self.pc+1]
        self.pc += 2
        return word

    def get_reg_word(self, n):
        return f"R{n & 0xF}"

    def get_reg_byte(self, n):
        regs = ['RL0','RH0','RL1','RH1','RL2','RH2','RL3','RH3',
                'RL4','RH4','RL5','RH5','RL6','RH6','RL7','RH7']
        return regs[n & 0xF]

    def get_reg_pair(self, n):
        return f"RR{n & 0xE}"

    def get_cc(self, code):
        cc = ['F','LT','LE','ULE','OV','MI','EQ','C',
              'T','GE','GT','UGT','NOV','PL','NE','NC']
        return cc[code & 0xF]

    def get_ctrl_reg(self, n):
        ctrl = {0:"FLAGS", 1:"FCW", 2:"REFRESH", 3:"PSAPSEG",
                4:"PSAPOFF", 5:"NSPSEG", 6:"NSPOFF"}
        return ctrl.get(n, f"CTRL{n}")

    def decode_address(self):
        addr_high = self.fetch_word()
        if addr_high is None:
            return "???"
        if self.segmented and (addr_high & 0x8000):
            addr_low = self.fetch_word()
            if addr_low is None:
                return f"{addr_high:04X}"
            seg = (addr_high >> 8) & 0x7F
            return f"<<{seg:02X}>>{addr_low:04X}"
        return f"{addr_high:04X}"

    def is_ascii(self, addr, min_len=3):
        if addr + min_len >= len(self.data):
            return False
        for i in range(min_len):
            c = self.data[addr + i]
            if c < 32 or c > 126:
                return False
        return True

    def disasm_instr(self):
        start_pc = self.pc

        # ASCII STRINGS
        if self.is_ascii(start_pc):
            s = ""
            while self.pc < len(self.data) and 32 <= self.data[self.pc] <= 126:
                s += chr(self.data[self.pc])
                self.pc += 1
            if self.pc % 2 != 0:
                self.pc += 1
            return f"{start_pc:04X}: DB      \"{s}\""

        op = self.fetch_word()
        if op is None:
            return None

        hi = (op >> 8) & 0xFF
        lo = op & 0xFF

        # NOP / HALT
        if op == 0x0000:
            return f"{start_pc:04X}: NOP"
        if op == 0x7E00:
            return f"{start_pc:04X}: HALT"

        # IRET / RET
        if op == 0x7B00:
            return f"{start_pc:04X}: IRET"
        if op == 0x0500:
            return f"{start_pc:04X}: RET"
        if (op & 0xFF00) == 0x0500 and lo != 0:
            return f"{start_pc:04X}: RET     {self.get_cc(lo >> 4)}"

        # System Call
        if hi == 0x7F:
            return f"{start_pc:04X}: SC      #{lo:02X}"

        # EI / DI
        if hi == 0x7A:
            return f"{start_pc:04X}: {'EI' if ((lo >> 4) & 1) == 0 else 'DI'}"

        # LD Rn, #imm16
        if hi == 0x21:
            imm = self.fetch_word()
            if imm is None:
                return f"{start_pc:04X}: .word   {op:04X}"
            return f"{start_pc:04X}: LD      {self.get_reg_word(lo >> 4)}, #{imm:04X}"

        # LDB Rn, #imm8
        if hi == 0x0F:
            imm = self.fetch_word() & 0xFF
            return f"{start_pc:04X}: LDB     {self.get_reg_byte(lo & 0xF)}, #{imm:02X}"

        # LD R, DA
        if hi == 0x11:
            addr = self.decode_address()
            return f"{start_pc:04X}: LD      {self.get_reg_word(lo >> 4)}, {addr}"

        # LD R, @R
        if (op & 0xF000) == 0x0000 and (lo & 0xF0) != 0:
            dst = self.get_reg_word((op >> 4) & 0x0F)
            src = self.get_reg_word(lo & 0x0F)
            return f"{start_pc:04X}: LD      {dst}, @{src}"

        # LD @R, R
        if (op & 0xF000) == 0x2000 and (lo & 0xF0) != 0:
            dst = self.get_reg_word((op >> 4) & 0x0F)
            src = self.get_reg_word(lo & 0x0F)
            return f"{start_pc:04X}: LD      @{dst}, {src}"

        # JR cc, disp8
        if (op & 0xF000) == 0xE000:
            disp = lo if lo < 128 else lo - 256
            target = (start_pc + 2) + (disp * 2)
            return f"{start_pc:04X}: JR      {self.get_cc(hi)}, {target:04X}"

        # JP cc, DA
        if hi == 0x5D:
            addr = self.decode_address()
            return f"{start_pc:04X}: JP      {self.get_cc(lo >> 4)}, {addr}"

        # CALL DA
        if hi == 0x5F:
            addr = self.decode_address()
            return f"{start_pc:04X}: CALL    {addr}"

        # CALR
        if (op & 0xF000) == 0xD000:
            disp = op & 0x0FFF
            if disp & 0x0800:
                disp -= 0x1000
            target = (start_pc + 2) + (disp * 2)
            return f"{start_pc:04X}: CALR    {target:04X}"

        # INTERSEGMENT JUMP
        if hi == 0x1F:
            return f"{start_pc:04X}: JP      @{self.get_reg_pair(lo)}"

        # ARITHMETIC R-R (ADD/SUB/AND/OR/XOR/CP)
        if (hi & 0xF8) == 0x80:
            idx = hi & 0x07
            if idx < 6:  # ADD, SUB, AND, OR, XOR, CP
                mne = ["ADD", "SUB", "AND", "OR", "XOR", "CP"][idx]
                dst = self.get_reg_word(lo >> 4)
                src = self.get_reg_word(lo & 0x0F)
                return f"{start_pc:04X}: {mne}     {dst}, {src}"

        # INC / DEC
        if hi == 0x91:
            cnt = lo & 0x0F
            if cnt == 0:
                cnt = 1
            return f"{start_pc:04X}: INC     {self.get_reg_word(lo >> 4)}, #{cnt}"
        if hi == 0x92:
            cnt = lo & 0x0F
            if cnt == 0:
                cnt = 1
            return f"{start_pc:04X}: DEC     {self.get_reg_word(lo >> 4)}, #{cnt}"

        # CLR / COM
        if hi == 0x1A:
            return f"{start_pc:04X}: CLR     {self.get_reg_word(lo)}"
        if hi == 0x18:
            return f"{start_pc:04X}: COM     {self.get_reg_word(lo)}"

        # BLOCK INSTRUCTIONS (LDIR, CPIR, etc.)
        if (op & 0xFE00) == 0x3A00:
            op2 = self.fetch_word()
            if op2 is not None:
                mne_table = ["LDI", "LDIR", "LDD", "LDDR", "CPI", "CPIR", "CPD", "CPDR"]
                idx = op2 & 0x07
                if idx < len(mne_table):
                    mne = mne_table[idx]
                    size = "B" if not (op & 0x0100) else ""
                    return f"{start_pc:04X}: {mne}{size}"

        # INPUT/OUTPUT (short form)
        if (hi & 0xFC) == 0x3C:
            is_out = (hi & 0x01) != 0
            is_word = (hi & 0x02) != 0
            mne = "OUT" if is_out else "IN"
            size = "" if is_word else "B"
            reg = self.get_reg_word(hi & 0x0F) if is_word else self.get_reg_byte(hi & 0x0F)
            return f"{start_pc:04X}: {mne}{size}    #{lo:02X}, {reg}"

        # INPUT/OUTPUT (indirect)
        if (hi & 0xFC) == 0x7C and op != 0x7E00:
            is_out = (hi & 0x01) != 0
            is_word = (hi & 0x02) != 0
            mne = "OUT" if is_out else "IN"
            size = "" if is_word else "B"
            reg_data = self.get_reg_word(lo >> 4) if is_word else self.get_reg_byte(lo >> 4)
            reg_port = self.get_reg_word(lo & 0x0F)
            return f"{start_pc:04X}: {mne}{size}    @{reg_port}, {reg_data}"

        # LDCTL
        if hi == 0x3B:
            ctrl = self.get_ctrl_reg(lo & 0x0F)
            reg = self.get_reg_word(lo >> 4)
            return f"{start_pc:04X}: LDCTL   {ctrl}, {reg}"

        # LDPS
        if hi == 0x36:
            reg = self.get_reg_word(lo & 0x0F)
            return f"{start_pc:04X}: LDPS    @{reg}"

        # PUSH / POP
        if hi == 0x04:
            return f"{start_pc:04X}: PUSH    {self.get_reg_word(lo)}"
        if hi == 0x05 and lo != 0:
            return f"{start_pc:04X}: POP     {self.get_reg_word(lo)}"

        # UNKNOWN
        return f"{start_pc:04X}: .word   {op:04X}"


def main():
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <rom.bin>")
        sys.exit(1)

    with open(sys.argv[1], "rb") as f:
        data = f.read()

    dasm = Z8001Disasm(data)

    print(f"; Disassembly of {sys.argv[1]}")
    print("; Processor: Zilog Z8001 (Segmented mode)")
    print(";")

    while dasm.pc < len(data):
        instr = dasm.disasm_instr()
        if instr:
            print(instr)
        else:
            break


if __name__ == "__main__":
    main()
