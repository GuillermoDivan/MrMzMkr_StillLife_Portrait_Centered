"""Validate packaged UI definitions and emulate Legacy geometry without the ASI.

This does not exercise the Ultimate Collection UI loader or rendering.
"""
import re
import unittest
from zipfile import ZipFile

from tests import test_viewfinder as legacy
from src.viewfinder_uc import ARCHIVE, RESOLUTIONS, build, filename
from src.dbpf import Key, Package


def areas(data):
    return [tuple(map(int, values.split(b",")))
            for values in re.findall(rb"area=\(([\d,]+)\)", data)]


class UCPackages(unittest.TestCase):
    def test_distributed_packages(self):
        # Reuse only the x86 window tree and crop reader. Never attach the ASI.
        controls = legacy.Viewfinder()
        controls.setUpClass()
        controls.setUp()
        source = controls.ui
        groups = (0x08000600, 0xA99D8A11)
        keys = {Key(0, g, i) for g in groups for i in legacy.LAYOUTS}
        with ZipFile(ARCHIVE) as archive:
            self.assertEqual(archive.namelist(), [filename(*r) for r in RESOLUTIONS])
            for width, height in RESOLUTIONS:
                raw = archive.read(filename(width, height))
                self.assertEqual(raw, build(width, height))
                controls.ui = Package(raw)
                self.assertEqual(set(controls.ui.entries), keys)
                for mode, instance in enumerate(legacy.LAYOUTS):
                    for group in groups:
                        with self.subTest(screen=(width, height), mode=mode, group=group):
                            key = Key(0, group, instance)
                            ui = controls.ui.get(key)
                            ref = source.get(key)
                            for pattern in (rb' clsid=(\w+)', rb' id=(\w+)', rb' image=(\S+)',
                                            rb' captionres=(\S+)', rb' wparam=(\S+)'):
                                self.assertEqual(re.findall(pattern, ui), re.findall(pattern, ref))
                            self.assertEqual(ui.count(b'<CHILDREN>'), 1)
                            self.assertEqual(ui.count(b'</CHILDREN>'), 1)
                            l,t,r,b = areas(ref)[1]
                            w,h = r-l,b-t
                            x,y = (width-w)//2, (height-h)//2
                            rects = controls.tree(mode, group, width, height)
                            for a,c,d,f in rects[1:]:
                                self.assertTrue(0 <= a < d <= w and 0 <= c < f <= h)
                            self.assertEqual(controls.get(legacy.SLOT), 0xa0ad21)
                            self.assertEqual(controls.capture(), (x,y,x+w,y+h))
                            left,top,right,bottom = controls.rect(legacy.CROSS+0x24)
                            self.assertLessEqual(abs(left+right-2*x-w), 1)
                            self.assertLessEqual(abs(top+bottom-1-2*y-h), 1)
                            controls.call(0xec7ba0, legacy.PANEL, 12, -4)
                            self.assertEqual(controls.capture(), (x+12,y-4,x+w+12,y+h-4))


if __name__ == "__main__":
    unittest.main()
