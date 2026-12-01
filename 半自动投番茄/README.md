# 半自动投番茄

把一张透明背景的 PNG 贴到任意图片上，位置、大小、角度自己定。

## 安装

只需要 Pillow：

```bash
pip install Pillow
```

如果 pip 提示找不到命令，换成：

```bash
python -m pip install Pillow
```

## 使用

先进入项目目录（在资源管理器地址栏输入 `cmd` 回车，会直接开在这里）：

```bash
cd 半自动投番茄
python auto_paste.py
```

默认读同目录的 `sticker.png`（仓库自带一张程序画的番茄）和 `assets/demo_bg.png`，
输出为 `out.png`。想用自己的图，替换 `sticker.png` 或改 `CONFIG` 即可。

## 参数

| 参数 | 说明 |
| --- | --- |
| `x` / `y` | 贴图中心点相对底图的比例，0 = 左/上，1 = 右/下 |
| `width` | 贴图宽度 = 底图宽度 × 该比例 |
| `width_px` | 固定像素宽度，填了会覆盖 `width` |
| `rotate` | 旋转角度，逆时针为正 |
| `shadow` | 是否按 alpha 生成阴影 |
| `remove_white` | 白底图自动抠成透明 |

不改代码也能用命令行覆盖：

```bash
python auto_paste.py --sticker tomato.png --target photo.jpg --out out.png --x 0.5 --y 0.2 --width 0.25 --rotate -8
```

## 文件

- `auto_paste.py` —— 主脚本
- `sticker.png` —— 示例贴图（可替换）
- `sticker要求.txt` —— 贴图尺寸与格式说明
- `assets/demo_bg.png` —— 示例底图

## 说明

本项目的代码由 AI 协助生成，测试与整理由作者完成。

## 许可

MIT
