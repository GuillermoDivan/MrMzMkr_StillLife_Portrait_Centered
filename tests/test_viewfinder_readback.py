"""Independent DBPF/UI read and synthetic pixel comparison, without running TS2.

Local test dependency only: sims2patcher/{dbpf,uiscript,errors,qfs}.py from
https://github.com/lah7/sims2-4k-ui-patch/tree/03022519477f50877dd04797c1a2916dd2135ce7
UC's executable and resource load order are not available.
"""
import io
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from tests import test_viewfinder as legacy
from src.viewfinder_uc import ARCHIVE, RESOLUTIONS, filename

import numpy as np
from PIL import Image
try:
    from sims2patcher import dbpf, uiscript
except ModuleNotFoundError as exc:
    if exc.name != "sims2patcher":
        raise
    raise unittest.SkipTest("Add the documented 4K UI Patcher checkout to PYTHONPATH.") from exc


def read_package(expansion, path):
    return dbpf.DBPF(str(legacy.GAME.parent / expansion / "TSData/Res" / path))


def parse_area(node):
    return tuple(map(int, node["area"].strip("()").split(",")))


def read_ui(entry):
    return uiscript.serialize_uiscript(entry.data.decode("ascii")).children


class ReaderTest(unittest.TestCase):
    def test_geometry_and_pixels(self):
        sim = legacy.Viewfinder()
        sim.setUpClass()
        sim.setUp()
        base = read_package("Base", "UI/ui.package")
        university = read_package("EP1", "UI/ui.package")
        text = read_package("EP1", "Text/UIText.package")
        descriptions = text.get_entry(0x53545223, 0xffffffff, 0xa9).data
        english = [s[1:] for s in descriptions[68:].split(b"\0")[::2] if s[:1] == b"\x01"]
        self.assertIn(b"choose a subject", english[0x23-1])
        self.assertIn(b"ESC", english[0x24-1])
        images = {}
        for suffix in (0x25, 0x26, 0x27):
            image_id = 0xac990700 | suffix
            data = base.get_entry(0x856ddbac, 0x499db772, image_id).data
            with Image.open(io.BytesIO(data)) as image:
                images[f"{{499db772,{image_id:08x}}}"] = image.size

        with ZipFile(ARCHIVE) as archive, TemporaryDirectory() as work:
            for width, height in RESOLUTIONS:
                # Unique pixel values expose any off-by-one, flip, shift or scale.
                scene = np.arange(width*height, dtype=np.uint32).reshape(height, width)
                path = Path(work) / "one.package"
                path.write_bytes(archive.read(filename(width, height)))
                independent = dbpf.DBPF(str(path))
                sim.ui = legacy.Package.read(path)
                self.assertEqual(len(independent.entries), 6)
                for group in (0x08000600, 0xa99d8a11):
                    for mode, iid in enumerate(legacy.LAYOUTS):
                        with self.subTest(size=(width,height), group=group, mode=mode):
                            root, = read_ui(independent.get_entry(0, group, iid))
                            original, = read_ui(university.get_entry(0, group, iid))
                            self.assertEqual(root["clsid"], "GZWinGen")
                            self.assertEqual(root["winflag_moveable"], "yes")
                            self.assertEqual(len(root.children), 7)
                            for child, ref in zip(root.children, original.children):
                                for attr in ("clsid", "iid", "id", "image", "wparam",
                                             "edgeimage", "captionres", "winflag_moveable"):
                                    self.assertEqual(child.attributes.get(attr), ref.attributes.get(attr))
                                if "image" in child.attributes:
                                    self.assertIn(child["image"], images)
                            crop, cross, hand = root.children[:3]
                            self.assertEqual(crop["id"], "0x6d3388d3")
                            self.assertEqual(crop["edgeimage"], "yes")
                            for node in (cross, hand):
                                a,b,c,d = parse_area(node)
                                self.assertEqual((c-a,d-b), images[node["image"]])
                            l,t,r,b = parse_area(original.children[0])
                            w,h = r-l, b-t
                            x,y = (width-w)//2, (height-h)//2
                            self.assertEqual(parse_area(root), (x,y,x+w,y+h))
                            self.assertEqual(parse_area(crop), (0,0,w,h))
                            # Independent parser and emulated Legacy tree agree.
                            parsed = [parse_area(node) for node in [root, *root.children]]
                            self.assertEqual(parsed, sim.tree(mode, group, width, height))
                            self.assertEqual(sim.get(legacy.SLOT), 0xa0ad21)
                            dx,dy = min(61,x), -min(23,y)
                            def check_pixels(px, py):
                                a,b,c,d = sim.capture()
                                self.assertTrue(np.array_equal(scene[b:d,a:c], scene[py:py+h,px:px+w]))

                            check_pixels(x, y)
                            sim.call(0xec7ba0, legacy.PANEL, dx, dy)
                            check_pixels(x+dx, y+dy)
                            # Same mode: cached panel vs. a new tree from the package.
                            sim.call(0xa0923d, legacy.GRAB)
                            self.assertEqual(sim.call(sim.get(legacy.SLOT), legacy.GRAB, mode, 0), 1)
                            check_pixels(x+dx, y+dy)
                            sim.call(0xa0923d, legacy.GRAB)
                            sim.tree(mode, group, width, height)
                            check_pixels(x, y)
