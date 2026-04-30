# z8001-dasm

A disassembler for the Zilog Z8001 microprocessor (segmented mode) possibly for Z8002 also but not tested.
Developed for reverse engineering Z8001 like systems. The Olivetti M20 / Italtel UT100 as example.

## Features

- **Segmented addressing** support (32-bit: segment:offset)
- Decodes all major Z8000/Z8001 instructions
- **Block operations**: `LDIR`, `CPIR`, `LDI`, `CPD`, `LDDR`, etc.
- **I/O operations**: `IN/OUT`, `SIN/SOUT` (for MMU Z8010)
- **System instructions**: `LDCTL`, `LDPS`, `EI/DI`, `IRET`, `SC`
- Auto-detection of ASCII strings
- Auto-detection of jump tables (`<<seg>>offset` patterns)

## Installation

No dependencies — pure Python 3 standard library only.

## bash
git clone https://github.com/yourname/z8001-dasm.git
cd z8001-dasm
chmod +x z8001_dasm.py

