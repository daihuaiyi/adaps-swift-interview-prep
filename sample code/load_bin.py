#!/usr/bin/env python3
"""Load calibration, temperature, and scenario frames from the interview dataset."""

from __future__ import annotations

from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
N_SPOT = 3840
N_BIN = 512
N_INIT_BIN = 384


def load_spots(path: Path) -> np.ndarray:
    spots = np.fromfile(path, dtype="<i4")
    if spots.size != N_SPOT * 3:
        raise ValueError(f"{path} 长度异常: {spots.size}")
    return spots.reshape(N_SPOT, 3)


def load_factor(path: Path) -> np.ndarray:
    factor = np.fromfile(path, dtype="<f4")
    if factor.size != N_SPOT * 3:
        raise ValueError(f"{path} 长度异常: {factor.size}")
    return factor.reshape(N_SPOT, 3)


def load_hist(path: Path) -> np.ndarray:
    hist = np.fromfile(path, dtype=np.uint8)
    if hist.size != N_SPOT * N_BIN:
        raise ValueError(f"{path} 长度异常: {hist.size}")
    return hist.reshape(N_SPOT, N_BIN)


def load_temp(path: Path) -> float:
    temp = np.fromfile(path, dtype="<f4")
    if temp.size != 1:
        raise ValueError(f"{path} 长度异常: {temp.size}")
    return float(temp[0])


def init_hist(hist512: np.ndarray) -> np.ndarray:
    """Collapse a 512-bin histogram into 384 bins of 250 ps each.

    Raw layout:
      bins 0..255   : 125 ps/bin, covering [0, 32) ns
      bins 256..511 : 250 ps/bin, covering [32, 96) ns

    After initialization, every bin of the 384-bin histogram is 250 ps:
      out[0..127]   = hist[0]+hist[1], hist[2]+hist[3], ...  (125 ps pairs)
      out[128..383] = hist[256..511]                         (already 250 ps)
    """
    hist = hist512.astype(np.int32, copy=False)
    out = np.empty((hist.shape[0], N_INIT_BIN), dtype=np.int32)
    out[:, :128] = hist[:, 0:256:2] + hist[:, 1:256:2]
    out[:, 128:] = hist[:, 256:]
    return out


def first_valid_row(spots: np.ndarray) -> int:
    valid = ~((spots[:, 1] == 0) & (spots[:, 2] == 0))
    index = np.flatnonzero(valid)
    if index.size == 0:
        raise RuntimeError("没有有效点")
    return int(index[0])


def show_frame(
    title: str,
    spots: np.ndarray,
    factor: np.ndarray,
    hist_path: Path,
    temp_path: Path,
) -> None:
    hist512 = load_hist(hist_path)
    hist384 = init_hist(hist512)
    temp = load_temp(temp_path)
    row = first_valid_row(spots)
    spot_id, x, y = (int(v) for v in spots[row])
    fx, fy, fz = (float(v) for v in factor[row])
    print(title)
    print(f"  hist file : {hist_path.relative_to(ROOT)}")
    print(f"  temp      : {temp:.4f}")
    print(f"  raw hist  : {hist512.shape}")
    print(f"  init hist : {hist384.shape}")
    print(f"  sample    : ID={spot_id}, X={x}, Y={y}")
    print(f"  factor    : x={fx:.6f}, y={fy:.6f}, z={fz:.6f}")
    print(f"  raw[:8]   : {hist512[row, :8].tolist()}")
    print(f"  init[:8]  : {hist384[row, :8].tolist()}")
    print()


def main() -> None:
    spots = load_spots(ROOT / "setup" / "spots.bin")
    factor = load_factor(ROOT / "setup" / "factor.bin")
    row = first_valid_row(spots)
    print(f"spots: {spots.shape}, first valid ID/X/Y = {spots[row].tolist()}")
    print(
        "factor: "
        f"{factor.shape}, first valid x/y/z = {factor[row].tolist()}"
    )
    print()

    show_frame(
        "reference target 88% 1000mm frame_00",
        spots,
        factor,
        ROOT / "database" / "reference" / "target" / "88p_reflectivity" / "1000mm" / "frame_00.bin",
        ROOT / "database" / "reference" / "target" / "88p_reflectivity" / "1000mm" / "frame_00_temp.bin",
    )
    show_frame(
        "reference temperature 40degree frame_00",
        spots,
        factor,
        ROOT / "database" / "reference" / "temperature" / "40degree" / "frame_00.bin",
        ROOT / "database" / "reference" / "temperature" / "40degree" / "frame_00_temp.bin",
    )
    show_frame(
        "scenario_1_target frame_00",
        spots,
        factor,
        ROOT / "database" / "scenarios" / "scenario_1_target" / "frame_00.bin",
        ROOT / "database" / "scenarios" / "scenario_1_target" / "frame_00_temp.bin",
    )
    show_frame(
        "scenario_2_corner frame_00",
        spots,
        factor,
        ROOT / "database" / "scenarios" / "scenario_2_corner" / "frame_00.bin",
        ROOT / "database" / "scenarios" / "scenario_2_corner" / "frame_00_temp.bin",
    )


if __name__ == "__main__":
    main()
