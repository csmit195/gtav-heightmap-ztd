import struct
import numpy as np
import zstandard as zstd
import os

HEADER_FMT  = "<4sB3x4i2Iff"
HEADER_SIZE = struct.calcsize(HEADER_FMT)  # 40 bytes

_DEFAULT_DATA_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "data_file", "GTAV_HeightMap_Data.bin"
)

_cache: dict = {}  # path -> (x_min, y_min, width, height, q, scale, h_min)


def _load(path: str):
    if path in _cache:
        return _cache[path]
    with open(path, "rb") as f:
        hdr        = f.read(HEADER_SIZE)
        compressed = f.read()
    magic, version, x_min, x_max, y_min, y_max, width, height, scale, h_min = struct.unpack(HEADER_FMT, hdr)
    assert magic == b"GTAH" and version == 2, f"unsupported file: magic={magic} version={version}"
    raw   = zstd.ZstdDecompressor().decompress(compressed)
    delta = np.frombuffer(raw, dtype="<i2").reshape(height, width)
    q     = np.cumsum(delta, axis=1).astype(np.uint16)  # undo row delta, ~194 MB RAM
    _cache[path] = (x_min, y_min, width, height, q, scale, h_min)
    return _cache[path]


def get_height_at_xy(pos_x: float, pos_y: float, data_file: str = _DEFAULT_DATA_FILE) -> float:
    x_min, y_min, width, height, q, scale, h_min = _load(data_file)
    xi = int(pos_x) - x_min
    yi = int(pos_y) - y_min
    if xi < 0 or yi < 0 or xi >= width or yi >= height:
        return 0.0
    return float(q[yi, xi]) * scale + h_min


if __name__ == "__main__":
    import time
    print("Loading heightmap (decompresses on first call)...")
    t0     = time.perf_counter()
    test_x, test_y, expected_z = -391.732, 6479.398, 3.109
    result = get_height_at_xy(test_x, test_y)
    t1     = time.perf_counter()
    diff   = abs(result - expected_z)
    print(f"get_height_at_xy({test_x}, {test_y}) = {result:.3f}  (expected ~{expected_z})")
    print(f"{'PASS' if diff < 1.1 else 'FAIL'} — diff={diff:.4f}  first-call time={t1-t0:.2f}s")
    t2 = time.perf_counter()
    get_height_at_xy(test_x, test_y)
    t3 = time.perf_counter()
    print(f"Subsequent lookup time: {(t3-t2)*1000:.3f}ms")
