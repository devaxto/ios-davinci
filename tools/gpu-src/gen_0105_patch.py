#!/usr/bin/env python3
"""Build 0105: make the DPU fetch the flip buffer as a physical 1:1 window.

0103 settled the content question and left the address one open. The surface
about to be flipped held a real frame, SRC_ADDR/YSTRIDE/SRC_SIZE/OUT_SIZE all
read back as written, and none of the fetchtest markers reached the panel.

Two things the flip never touched can do that:

  * SM7150 MDSS scans out through the apps SMMU (sm7150.dtsi:
    iommus = <&apps_smmu 0x800 0x440>). ABL wrote the splash PA 0x9c000000
    into SRC_ADDR, so that address is visible to the stream. The flip pool
    lands near 0xb3xxxxxx. If the context bank is translating and only the
    splash was mapped, the register readback still matches and the panel
    shows whatever the unmapped fetch returns. 0105 finds that stream and,
    when SCTLR.M is set and sweetfb_flip is on, clears M. S2CR is left
    alone: Qualcomm firmware turns an S2CR BYPASS write into FAULT.
    sweetfb_smmu=0 logs the SMMU and does not write it.

  * The VIG pipe still carries the bootloader's pixel extension and QSEED3
    state (scaler at +0xa00, OP_MODE bit 0). A 1:1 flip now writes
    SW_PIX_EXT with no extension and REQ_PIXELS = height<<16 | width, and
    clears the scaler enable. The boot values are restored with the splash
    plane.

    python tools/gpu-src/gen_0105_patch.py
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = Path(__file__).resolve().parent
OUT = ROOT / "xnu" / "patches" / "0105-davinci-dpu-smmu-fetch.patch"

FILES = [
    ("iokit/Kernel/arm/SweetDisplay.cpp", "SweetDisplay.0104.cpp",
     "SweetDisplay.cpp"),
]


def file_hunk_replace(path: str, old: str, new: str) -> str:
    old_l, new_l = old.splitlines(), new.splitlines()
    out = [
        f"--- a/{path}\n",
        f"+++ b/{path}\n",
        f"@@ -1,{len(old_l)} +1,{len(new_l)} @@\n",
    ]
    for line in old_l:
        out.append("-" + line + "\n")
    for line in new_l:
        out.append("+" + line + "\n")
    return "".join(out)


def main() -> None:
    parts = []
    for path, old_name, new_name in FILES:
        old = (SRC / old_name).read_text(encoding="utf-8").split("\n")
        new = (SRC / new_name).read_text(encoding="utf-8").split("\n")
        if old == new:
            raise SystemExit(f"{path}: no change, refusing to write an empty hunk")
        parts.append(file_hunk_replace(path, "\n".join(old), "\n".join(new)))
    OUT.write_text("".join(parts), encoding="utf-8", newline="\n")
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
