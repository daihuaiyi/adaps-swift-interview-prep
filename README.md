# ADAPS Swift Interview Prep

面试前三天发放的数据与示例代码。请先熟悉数据格式，面试时讲解解题思路。

## 环境

```text
pip install -r requirements.txt
python "sample code/load_bin.py"
```

## 目录

```text
setup/spots.bin
setup/factor.bin
database/reference/target/1p5_reflectivity/<距离mm>/
database/reference/target/17p_reflectivity/<距离mm>/
database/reference/target/88p_reflectivity/<距离mm>/
database/reference/temperature/<设定温度>degree/
database/scenarios/scenario_1_target/
database/scenarios/scenario_2_corner/
questions/q1_target_ranging.md
questions/q2_temperature.md
questions/q3_scene_reconstruction.md
sample code/load_bin.py
```

- `setup/spots.bin`：全库共用的点坐标，各帧直方图都按这份坐标对齐
- `setup/factor.bin`：全库共用的镜头系数 `factor_x, factor_y, factor_z`
- `frame_XX.bin`：一帧直方图
- `frame_XX_temp.bin`：该帧温度

靶面标定和温度参考每个距离/温度保留前 10 帧：`frame_00` … `frame_09`。  
场景数据每个场景保留前 5 帧：`frame_00` … `frame_04`。

距离文件夹名带 `mm`，例如 `1000mm`。温度文件夹名带 `degree`，例如 `40degree`。

## 数据格式

全部为小端二进制。直方图第 `i` 行对应 `spots.bin` 里 `ID == i` 的点，也对应 `factor.bin` 的第 `i` 行。

### 坐标 `setup/spots.bin`

`int32`，按行存放 `ID, X, Y`，共 3840 行。

- `ID`：`0 .. 3839`
- `X`、`Y`：像素坐标
- `(X, Y) = (0, 0)` 表示空槽，使用时请跳过

读取示例：

```python
import numpy as np
spots = np.fromfile("setup/spots.bin", dtype="<i4").reshape(3840, 3)
spot_id, x, y = spots[:, 0], spots[:, 1], spots[:, 2]
```

### 镜头系数 `setup/factor.bin`

`float32`，按行存放 `factor_x, factor_y, factor_z`，共 3840 行。这三个系数都相对径向距离 `r`：

```text
x = r * factor_x
y = r * factor_y
z = r * factor_z
```

空槽对应的三个系数是 `0`。

```python
factor = np.fromfile("setup/factor.bin", dtype="<f4").reshape(3840, 3)
factor_x, factor_y, factor_z = factor[:, 0], factor[:, 1], factor[:, 2]
```

### 直方图 `frame_XX.bin`

`uint8`，按行存放，形状为 `3840 × 512`。文件大小固定为 `1966080` 字节。

```python
hist = np.fromfile("frame_00.bin", dtype=np.uint8).reshape(3840, 512)
```

原始 512 bin 直方图前后两段的 bin 宽不同：

| 原始 bin | 时间范围 | bin 宽 |
| --- | --- | --- |
| `0 .. 255` | `[0, 32) ns` | 125 ps |
| `256 .. 511` | `[32, 96) ns` | 250 ps |

测距前请先做直方图初始化，把 512 bin 收成 **384 bin**。初始化后的 384 直方图，**每个 bin 宽都是 250 ps**，整段覆盖 `[0, 96) ns`。

初始化规则：

1. 原始 `0 .. 255`：相邻两个 125 ps bin 相加，得到 128 个 250 ps bin，写入新直方图的 `0 .. 127`
2. 原始 `256 .. 511`：本身已是 250 ps，原样接到新直方图的 `128 .. 383`

对应关系：

| 原始直方图 | 原始 bin 宽 | 初始化后 |
| --- | --- | --- |
| `0 .. 255` | 125 ps | 两两相加 → `0 .. 127`，250 ps |
| `256 .. 511` | 250 ps | 原样复制 → `128 .. 383`，250 ps |

```python
def init_hist(hist512):
    hist = hist512.astype(np.int32, copy=False)
    hist384 = np.empty((hist.shape[0], 384), dtype=np.int32)
    hist384[:, :128] = hist[:, 0:256:2] + hist[:, 1:256:2]
    hist384[:, 128:] = hist[:, 256:]
    return hist384
```

- 输入形状：`3840 × 512`
- 输出形状：`3840 × 384`
- 相加前先转成 `int32`，避免 `uint8` 相加溢出
- 完整示例见 `sample code/load_bin.py` 中的 `init_hist`

### 温度 `frame_XX_temp.bin`

`float32`，4 字节，只保存该帧温度。

```python
temp = float(np.fromfile("frame_00_temp.bin", dtype="<f4")[0])
```

## 参考数据

### 靶面标定 `database/reference/target`

三档反射率：

| 文件夹 | 反射率 | 距离 |
| --- | --- | --- |
| `1p5_reflectivity` | 1.5% | 100, 200, 300, 400, 500 mm |
| `17p_reflectivity` | 17% | 50–100 mm（步进 10 mm），以及 200–1000 mm（步进 100 mm）、2000 mm |
| `88p_reflectivity` | 88% | 与 17% 相同 |

**标定数据在导轨上采集。距离较远时，靶面无法覆盖全部光点。** 做标定或评估时，请只使用落在靶面上的点。

### 温度 `database/reference/temperature`

温箱设定温度从 `0degree` 到 `80degree`，步进 5°C。文件夹名是设定温度；真实传感器温度请读对应的 `frame_XX_temp.bin`。

## 场景数据

`database/scenarios` 下有两组待分析场景：

- `scenario_1_target`
- `scenario_2_corner`

## 题目

请先熟悉上文的数据格式，再阅读各题题面。面试时请讲解解题思路。

1. [第 1 题：靶面标定与未知目标测距](questions/q1_target_ranging.md)
2. [第 2 题：温度数据与温度干扰消除](questions/q2_temperature.md)
3. [第 3 题：还原场景 `scenario_2_corner`](questions/q3_scene_reconstruction.md)
