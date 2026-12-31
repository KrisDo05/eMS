"""Verify the Windows EXE contains the exact packaged icon image resources."""
import struct
import sys
from pathlib import Path
import pefile

source = Path(sys.argv[1]).read_bytes()
reserved, kind, count = struct.unpack_from("<HHH", source)
assert (reserved, kind) == (0, 1) and count >= 7
expected = []
for i in range(count):
    width, height, _, _, _, _, length, offset = struct.unpack_from("<BBBBHHII", source, 6 + i * 16)
    expected.append((width or 256, height or 256, source[offset:offset+length]))
assert len({(w,h) for w,h,_ in expected}) == count
for exe in sys.argv[2:]:
    pe = pefile.PE(exe)
    image_bytes = set()
    group_count = 0
    for entry in pe.DIRECTORY_ENTRY_RESOURCE.entries:
        if entry.id == 3:  # RT_ICON
            for item in entry.directory.entries:
                for language in item.directory.entries:
                    data = language.data.struct
                    image_bytes.add(pe.get_data(data.OffsetToData, data.Size))
        elif entry.id == 14:  # RT_GROUP_ICON
            group_count += len(entry.directory.entries)
    assert group_count, f"No group icon in {exe}"
    missing = [(w,h) for w,h,payload in expected if payload not in image_bytes]
    assert not missing, f"Missing eMS icon sizes {missing} in {exe}"
    pe.close()
    print(f"Verified {count} exact icon image resources in {exe}")
