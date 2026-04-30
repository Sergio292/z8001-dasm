#!/usr/bin/env python3
# Склейка двух 8-битных ПЗУ в 16-битный образ для Z8001
import sys
def main():
    if len(sys.argv) != 4:
        print(f"Usage: {sys.argv[0]} <even.bin> <odd.bin> <output.bin>")
        sys.exit(1)
    with open(sys.argv[1], 'rb') as f: even = f.read()
    with open(sys.argv[2], 'rb') as f: odd = f.read()
    size = min(len(even), len(odd)) * 2
    out = bytearray(size)
    for i in range(size // 2):
        out[i*2] = even[i]
        out[i*2+1] = odd[i]
    with open(sys.argv[3], 'wb') as f: f.write(out)
    print(f"[+] Created {sys.argv[3]}, size={len(out)} bytes")
if __name__ == "__main__": main()
