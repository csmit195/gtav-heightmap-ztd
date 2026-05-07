# gtav-heightmap

GTA V terrain heightmap — returns the Z value for any (X, Y) coordinate across San Andreas.

Height data was originally captured in 2018 by teleporting a player across the map in a grid pattern and sampling `entity.getHeight()` via the RAGE:MP API. Not perfect, but covers the full playable area including surrounding water.

## Coverage

| | Min | Max |
|---|---|---|
| X | -4100 | 4300 |
| Y | -4300 | 7825 |

## Data file

`data_file/GTAV_HeightMap_Data.bin` — 33 MB, ships to players.

The `.bin` format is int16 delta-encoded + zstd compressed. 40-byte little-endian header followed by the compressed payload:

| Offset | Size | Type | Field |
|---|---|---|---|
| 0 | 4 | char[4] | magic `GTAH` |
| 4 | 1 | uint8 | version (`2`) |
| 5 | 3 | — | padding |
| 8 | 4 | int32 | x_min |
| 12 | 4 | int32 | x_max |
| 16 | 4 | int32 | y_min |
| 20 | 4 | int32 | y_max |
| 24 | 4 | uint32 | width |
| 28 | 4 | uint32 | height |
| 32 | 4 | float32 | quant_scale (0.05 m/unit) |
| 36 | 4 | float32 | h_min (dequantisation offset) |
| 40 | N | bytes | zstd-compressed int16 array |

**Encoding:** quantise heights to uint16 at 5 cm precision, then store each row as an absolute first value followed by per-cell int16 deltas.

**Decoding:** zstd decompress → reshape to `[height][width]` int16 → `cumsum` each row → cast to uint16 → `float(q) * scale + h_min`.

The raw float32 source (`GTAV_HeightMap_Data.data`, 389 MB) is kept locally as a master copy and is not committed.

## Usage (Python)

```python
from heightmap import get_height_at_xy

z = get_height_at_xy(-391.732, 6479.398)  # returns ~2.07 (terrain floor)
```

Decompresses into memory (~194 MB) on the first call, then all subsequent lookups are O(1) array indexing (~0.01 ms).

## Dependencies

```
pip install numpy zstandard
```
