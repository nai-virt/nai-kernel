#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Wrap a Mach-O kernelcache into a bare DER IM4P ('krnl') for Ambrosia.

Usage:
    wrap_im4p.py INPUT.macho OUTPUT.im4p [--lzfse]
"""
import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path


def der_len(n: int) -> bytes:
    if n < 0x80:
        return bytes([n])
    b = n.to_bytes((n.bit_length() + 7) // 8, "big")
    return bytes([0x80 | len(b)]) + b


def der_tlv(tag: int, body: bytes) -> bytes:
    return bytes([tag]) + der_len(len(body)) + body


def der_int(n: int) -> bytes:
    if n == 0:
        b = b"\x00"
    else:
        b = n.to_bytes((n.bit_length() + 8) // 8, "big")
    return der_tlv(0x02, b)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("input", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("--lzfse", action="store_true", help="Compress payload with LZFSE")
    ap.add_argument("--desc", default="KernelCacheBuilder-naiOS-25F71")
    args = ap.parse_args()

    raw = args.input.read_bytes()
    if raw[:4] != b"\xcf\xfa\xed\xfe":
        raise SystemExit(f"{args.input}: not a 64-bit Mach-O")

    extra = b""
    payload = raw
    if args.lzfse:
        tool = shutil.which("compression_tool") or shutil.which("lzfse")
        if not tool:
            raise SystemExit("Neither compression_tool nor lzfse found")
        with tempfile.TemporaryDirectory() as td:
            out_tmp = Path(td) / "payload.lzfse"
            if Path(tool).name == "compression_tool":
                subprocess.run([tool, "-encode", "-a", "lzfse", "-i", str(args.input), "-o", str(out_tmp)], check=True)
            else:
                subprocess.run([tool, "-encode", "-i", str(args.input), "-o", str(out_tmp)], check=True)
            payload = out_tmp.read_bytes()
        # IM4P compression info: SEQUENCE { INTEGER 1 (LZFSE), INTEGER uncompressed_size }
        extra = der_tlv(0x30, der_int(1) + der_int(len(raw)))

    body = (
        der_tlv(0x16, b"IM4P")
        + der_tlv(0x16, b"krnl")
        + der_tlv(0x16, args.desc.encode("ascii"))
        + der_tlv(0x04, payload)
        + extra
    )
    im4p = der_tlv(0x30, body)
    args.output.write_bytes(im4p)
    mode = "LZFSE" if args.lzfse else "RAW"
    print(f"wrote {args.output} ({len(im4p):,} bytes, {mode}, unpacked {len(raw):,} bytes)")


if __name__ == "__main__":
    main()
