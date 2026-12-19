"""Offline Legacy integration. Synthetic window tree, real overlay and crop code."""
import hashlib
import os
import re
import struct
import unittest
from pathlib import Path

if not os.environ.get("TS2_LEGACY_ROOT"):
    raise unittest.SkipTest("Set TS2_LEGACY_ROOT to enable offline Legacy integration tests.")

import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX,
                               UC_X86_REG_ECX, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP)

from src.dbpf import Key, Package

ROOT = Path(__file__).resolve().parents[1]
GAME = Path(os.environ["TS2_LEGACY_ROOT"]) / "EP9"
MOD = ROOT / "downloads/Legacy/MrMzMkr_StillLife_Pictures_Centered.asi"
SLOT = 0x137AD60
GRAB, PARENT, PANEL, FRAME, CROSS = (0x2010000 + i*0x1000 for i in range(5))
STACK, END = 0x20F0000, 0x2000100
LAYOUTS = (0x3C605F90, 0x3C605F97, 0x3C605F95)


class Viewfinder(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        exe = (GAME / "TSBin/Sims2EP9.exe").read_bytes()
        if hashlib.sha256(exe).hexdigest() != "47f6a9d2617387f7714498f3663dc81a056eb3f93809842fc57914534361e720":
            raise unittest.SkipTest("This emulator fixture requires the documented Legacy build.")
        cls.game = pefile.PE(data=exe, fast_load=True).get_memory_mapped_image()
        cls.mod = pefile.PE(str(MOD))
        cls.ui = Package.read(GAME / "TSData/Res/UI/ui.package", allow_source_duplicates=True)

    def put(self, addr, *values):
        self.cpu.mem_write(addr, struct.pack("<"+"I"*len(values), *(v & 0xffffffff for v in values)))

    def get(self, addr):
        return int.from_bytes(self.cpu.mem_read(addr, 4), "little")

    def rect(self, addr):
        return struct.unpack("<4i", self.cpu.mem_read(addr, 16))

    def run_code(self, start, end):
        self.cpu.emu_start(start, end, count=30000)
        self.assertEqual(self.cpu.reg_read(UC_X86_REG_EIP), end)

    def call(self, address, this, *args):
        sp = STACK - 4*(1+len(args))
        self.put(sp, END, *args)
        self.cpu.reg_write(UC_X86_REG_ESP, sp)
        self.cpu.reg_write(UC_X86_REG_ECX, this)
        self.run_code(address, END)
        self.assertEqual(self.cpu.reg_read(UC_X86_REG_ESP), STACK)
        return self.cpu.reg_read(UC_X86_REG_EAX) & 255

    def setUp(self):
        cpu = self.cpu = Uc(UC_ARCH_X86, UC_MODE_32)
        cpu.mem_map(0, 0x1000)  # Win32 exception chain
        cpu.mem_map(0x400000, 0x1400000)
        cpu.mem_write(0x400000, self.game)
        cpu.mem_map(0x2000000, 0x100000)
        h = self.mod.OPTIONAL_HEADER
        cpu.mem_map(h.ImageBase, h.SizeOfImage)
        cpu.mem_write(h.ImageBase, self.mod.get_memory_mapped_image())
        self.entry = h.ImageBase + h.AddressOfEntryPoint
        stubs = {b"GetModuleHandleW": "b800004000c20400",
                 b"VirtualProtect": "8b442410c70002000000b801000000c21000"}
        for lib in self.mod.DIRECTORY_ENTRY_IMPORT:
            for i, fn in enumerate(lib.imports):
                ptr = END + 32*(i+1)
                self.put(fn.address, ptr)
                cpu.mem_write(ptr, bytes.fromhex(stubs[fn.name]))
        # Skip focus, visibility notifications and repaint. Geometry, native
        # child lookup, offset, parent traversal and screen rect updates run.
        for slot, pop in [(0x70,0),(0x14c,8),(0x150,4),(0x1b8,0)]:
            cpu.mem_write(self.get(0x14165a8 + slot), bytes([0xc2, pop, 0]))

    def tree(self, mode, group, width, height):
        data = self.ui.get(Key(0, group, LAYOUTS[mode]))
        areas = [tuple(map(int, s.split(b","))) for s in re.findall(rb"area=\(([\d,]+)\)", data)]
        self.assertIn(b"id=0x6d3388d3", data)
        self.assertEqual(len(areas), 8)
        self.put(GRAB, 0x137ad18)
        self.put(GRAB+0xbc, PANEL)
        self.put(GRAB+0xe4, mode)
        for i, area in enumerate([(0,0,width,height), *areas]):
            w = PARENT + i*0x1000
            self.put(w, 0x14165a8 if i<2 else 0x14162b8)
            self.put(w+0xc8, *area)
            self.put(w+0x58, 0 if i==0 else PARENT if i==1 else PANEL)
            self.put(w+0x54, w+0x400)
            head = w+0x500
            self.put(w+0x400, head, 0, 1)
            self.put(head, head)
            if w in (PARENT, PANEL):
                for j in range(1 if w == PARENT else 7):
                    node = head + (j+1)*16
                    self.put(node-16, node)
                    self.put(node, head, 0, w+(j+1)*0x1000)
        self.put(FRAME+0x10, 0x6d3388d3)
        self.call(0xec7055, PARENT)
        return areas

    def capture(self):
        # Execute the game's selection of the rectangle through the final
        # renderer call boundary, with an inert renderer object.
        bp = STACK - 0x400
        self.put(bp-0x18, 0, END)
        self.put(bp+0x10, 600, 450)
        for reg, value in [(UC_X86_REG_EBP,bp),(UC_X86_REG_ESP,bp-0x100),(UC_X86_REG_EBX,GRAB-8)]:
            self.cpu.reg_write(reg, value)
        self.run_code(0xa09f98, 0xa0a021)
        self.assertEqual(self.get(bp-0x18), FRAME)
        source = self.get(self.cpu.reg_read(UC_X86_REG_ESP)+20)
        # Feed the selected rect into the real normalization code. The
        # renderer uses a bottom-left origin and fractional coordinates.
        _, _, width, height = self.rect(PARENT+0x24)
        self.put(bp+0x74, width, 0, source)
        self.cpu.reg_write(UC_X86_REG_EAX, height)
        self.cpu.reg_write(UC_X86_REG_ESI, END)
        self.run_code(0xa0de30, 0xa0dedc)
        args = self.cpu.reg_read(UC_X86_REG_ESP)+4
        x,y,w,h = struct.unpack("<4f", self.cpu.mem_read(args, 16))
        pixels = tuple(round(n) for n in (x*width, (1-y-h)*height, (x+w)*width, (1-y)*height))
        self.assertEqual(pixels, self.rect(source))
        return pixels

    def test_alignment_and_capture(self):
        self.call(self.entry, 0, 0, 1, 0)
        slot = self.get(SLOT)
        self.assertNotEqual(slot, 0xa0ad21)
        for mode in range(3):
            for width, height in [(800,600),(1024,768),(1280,720),(1366,768),(1920,1080),
                                  (2560,1440),(3440,1440),(3840,2160),(1537,865)]:
                with self.subTest(mode=mode, width=width):
                    areas = self.tree(mode, 0x08000600 if width==800 else 0xa99d8a11, width, height)
                    left,top,right,bottom = areas[1]
                    w,h = right-left,bottom-top
                    x,y = (width-w)//2, (height-h)//2
                    expected = (x,y,x+w,y+h)
                    self.assertEqual(self.call(slot, GRAB, mode, 8), 1)
                    self.assertEqual(self.get(GRAB+0xe8), 8)
                    self.assertEqual(self.capture(), expected)
                    l,t,r,b = self.rect(CROSS+0x24)
                    self.assertLessEqual(abs(l+r-2*x-w), 1)
                    self.assertLessEqual(abs(t+b-1-2*y-h), 1)
                    self.call(0xec7ba0, PANEL, 12, -4)
                    self.assertEqual(self.capture(), (x+12,y-4,x+w+12,y+h-4))
                    self.call(0xa0923d, GRAB)
                    self.assertEqual(self.call(slot, GRAB, mode, 0), 1)
                    self.assertEqual(self.capture(), expected)

    def test_native_layout_selection(self):
        # Enter at the native mode switch and stop before loading a UI file.
        for mode, layout in enumerate(LAYOUTS):
            from unicorn.x86_const import UC_X86_REG_EDI
            self.cpu.reg_write(UC_X86_REG_EDI, mode)
            self.run_code(0xa0ada8, 0xa0add1)
            self.assertEqual(self.cpu.reg_read(UC_X86_REG_EDI), layout)

    def test_other_override(self):
        self.put(SLOT, END)
        self.call(self.entry, 0, 0, 1, 0)
        self.assertEqual(self.get(SLOT), END)

    def test_other_build(self):
        self.put(0x400008+self.get(0x40003c), 0)
        self.call(self.entry, 0, 0, 1, 0)
        self.assertEqual(self.get(SLOT), 0xa0ad21)


if __name__ == "__main__":
    unittest.main()
