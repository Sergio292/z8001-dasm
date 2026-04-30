# Z8001 Opcode Quick Reference

## Arithmetic
| Opcode (hi) | Instruction |
|-------------|-------------|
| 0x80-0x87   | ADD/SUB/AND/OR/XOR/CP |

## Branches
| Opcode | Instruction |
|--------|-------------|
| 0x5D   | JP cc, DA   |
| 0x5F   | CALL DA     |
| 0xE0-0xEF| JR cc, disp |

## Data Transfer
| Opcode (hi) | Instruction |
|-------------|-------------|
| 0x21        | LD Rn, #imm16 |
| 0x11        | LD Rn, DA     |
| 0x0F        | LDB Rn, #imm8 |

## System
| Opcode | Instruction |
|--------|-------------|
| 0x3B   | LDCTL       |
| 0x7B00 | IRET        |
| 0x7F   | SC          |
