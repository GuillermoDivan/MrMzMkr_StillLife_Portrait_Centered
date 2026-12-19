"""Check every shipped UC payload with the standard library and local DBPF module."""
import unittest
from zipfile import ZipFile

from src.dbpf import Key, Package
from src.viewfinder_uc import ARCHIVE, RESOLUTIONS, SIZES, build, filename


class Distribution(unittest.TestCase):
    def test_archive(self):
        expected = {Key(0, group, instance) for group, modes in SIZES.items()
                    for instance in modes}
        with ZipFile(ARCHIVE) as archive:
            self.assertEqual(archive.namelist(), [filename(*r) for r in RESOLUTIONS])
            for width, height in RESOLUTIONS:
                with self.subTest(resolution=(width, height)):
                    data = archive.read(filename(width, height))
                    self.assertEqual(data, build(width, height))
                    package = Package(data)
                    self.assertEqual(set(package.entries), expected)
                    for key in expected:
                        w, h = SIZES[key.group][key.instance]
                        x, y = (width - w) // 2, (height - h) // 2
                        lines = package.get(key).decode("ascii").splitlines()
                        panel, frame, cross = lines[1], lines[3], lines[4]
                        self.assertIn(f"area=({x},{y},{x+w},{y+h})", panel)
                        self.assertIn(f"area=(0,0,{w},{h})", frame)
                        self.assertIn("id=0x6d3388d3", frame)
                        self.assertIn("ac990727", cross)
