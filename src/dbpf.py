"""Small DBPF reader and deterministic uncompressed package writer.

The QFS decoder follows the Sims 2 DBPF format used by the existing read-only
audit tools. No routines in this module know an active game/save destination.
"""
from dataclasses import dataclass
from pathlib import Path
import struct

DIRECTORY = 0xE86B1EEF


def decompress_qfs(data: bytes, expected: int) -> bytes:
    if len(data) < 9 or data[4:6] != b"\x10\xfb":
        raise ValueError("Invalid QFS header")
    if int.from_bytes(data[6:9], "big") != expected:
        raise ValueError("QFS length differs from compression directory")
    out = bytearray()
    pos = 9
    while pos < len(data):
        control = data[pos]
        pos += 1
        if control >= 0xFC:
            plain, count, distance = control & 3, 0, 0
        elif control >= 0xE0:
            plain, count, distance = (control - 0xDF) * 4, 0, 0
        elif control >= 0xC0:
            x, y, z = data[pos:pos + 3]
            pos += 3
            plain = control & 3
            count = ((control & 12) << 6) + 5 + z
            distance = ((control & 16) << 12) + (x << 8) + y + 1
        elif control >= 0x80:
            x, y = data[pos:pos + 2]
            pos += 2
            plain, count = x >> 6, (control & 63) + 4
            distance = ((x & 63) << 8) + y + 1
        else:
            x = data[pos]
            pos += 1
            plain, count = control & 3, ((control & 28) >> 2) + 3
            distance = ((control & 96) << 3) + x + 1
        if pos + plain > len(data) or len(out) + plain + count > expected:
            raise ValueError("Truncated/oversized QFS stream")
        out.extend(data[pos:pos + plain])
        pos += plain
        if count and not 0 < distance <= len(out):
            raise ValueError("Invalid QFS reference")
        for _ in range(count):
            out.append(out[-distance])
        if control >= 0xFC:
            break
    if len(out) != expected:
        raise ValueError("Wrong decompressed size")
    return bytes(out)


@dataclass(frozen=True, order=True)
class Key:
    type: int
    group: int
    instance: int
    high: int = 0

    def words(self):
        return self.type, self.group, self.instance, self.high

    def text(self):
        return "/".join(f"{word:08X}" for word in self.words())


class Package:
    def __init__(self, data: bytes, *, allow_source_duplicates=False):
        if len(data) < 96 or data[:4] != b"DBPF":
            raise ValueError("Not a DBPF package")
        self.data = data
        count, offset, size = struct.unpack_from("<III", data, 36)
        if not count or size % count or size // count not in (20, 24):
            raise ValueError("Unsupported DBPF index")
        if offset + size > len(data):
            raise ValueError("Index outside package")
        stride = size // count
        self.entries = {}
        self.rows = []
        self.duplicates = {}
        for i in range(count):
            row = struct.unpack_from("<" + "I" * (stride // 4), data, offset + i * stride)
            if stride == 20:
                typ, group, instance, start, length = row
                high = 0
            else:
                typ, group, instance, high, start, length = row
            key = Key(typ, group, instance, high)
            if key in self.entries:
                if not allow_source_duplicates:
                    raise ValueError(f"Duplicate resource {key.text()}")
                previous = self.entries[key]
                self.duplicates.setdefault(key, [previous]).append((start, length))
            if start + length > len(data):
                raise ValueError(f"Resource outside package: {key.text()}")
            self.entries.setdefault(key, (start, length))
            self.rows.append((key, start, length))
        self.compressed = {}
        for key, start, length in self.rows:
            if key.type != DIRECTORY:
                continue
            width = stride - 4
            if length % width:
                raise ValueError("Invalid compression directory")
            for pos in range(start, start + length, width):
                row = struct.unpack_from("<" + "I" * (width // 4), data, pos)
                if width == 16:
                    typ, group, instance, expanded = row
                    high = 0
                else:
                    typ, group, instance, high, expanded = row
                self.compressed[Key(typ, group, instance, high)] = expanded

    @classmethod
    def read(cls, path: Path, *, allow_source_duplicates=False):
        try:
            return cls(path.read_bytes(), allow_source_duplicates=allow_source_duplicates)
        except ValueError as error:
            raise ValueError(f"{path}: {error}") from error

    def get(self, key: Key) -> bytes:
        if key in self.duplicates:
            raise ValueError(f"Ambiguous source resource {key.text()}; inspect individual rows")
        start, length = self.entries[key]
        return self.get_row((key, start, length))

    def get_row(self, row) -> bytes:
        key, start, length = row
        data = self.data[start:start + length]
        return decompress_qfs(data, self.compressed[key]) if key in self.compressed else data


def package_bytes(resources: dict[Key, bytes]) -> bytes:
    if not resources or any(key.type == DIRECTORY for key in resources):
        raise ValueError("Development packages require non-directory resources")
    header = bytearray(96)
    header[:4] = b"DBPF"
    struct.pack_into("<II", header, 4, 1, 1)
    struct.pack_into("<I", header, 32, 7)
    struct.pack_into("<I", header, 60, 2)
    body = bytearray()
    rows = []
    for key, data in sorted(resources.items()):
        rows.append((*key.words(), 96 + len(body), len(data)))
        body.extend(data)
    index = b"".join(struct.pack("<IIIIII", *row) for row in rows)
    struct.pack_into("<III", header, 36, len(rows), 96 + len(body), len(index))
    return bytes(header) + bytes(body) + index
