# 拼布 Moony

把磁吸方块版的 Moony 体素模型做成布偶的裁片图。主板不变,装在布偶里的 3D 打印内芯上。

```
NODE_PATH=/opt/node22/lib/node_modules node hardware/plush/dump_voxels.cjs     # 用塑形台重算体素 → vox.json
python3 hardware/plush/patchwork.py vox.json out 35 7 printed 2                # 一格 35 mm,缝份 7,印花版,2×2×2 合并
python3 hardware/plush/patchwork.py vox.json out 35 7 blocks 2                 # 拼色版
python3 hardware/plush/patchwork.py vox.json out 20 7 printed 1                # 原尺寸格子(不合并),片数多很多
```

- 竖面按层连成「围条」(布在凸角折过去),台阶面是「平片」;每块四边标着相缝的编号。
- 成品在 `hardware/print/plush/`。

## 像素 Moony(重新画的马赛克外形)

不用方块套件缩出来的形,直接在粗格子上一格一格画:伞盖 · 伞沿 · 方身体 · 带两只脚的底座,每层都是整齐的方块;身体内腔按内芯(74 × 86 × 40,装 56 × 68 主板)留的。一格 32 mm,四种 5 mm 小格子布。

```
python3 hardware/plush/pixel_moony.py out      # patchwork.pdf(封面 · 装配图 · 六面编号图 · 1:1 裁片,A4 横向)+ preview.png
```

外形在脚本顶部的 `LAYERS`(每层一张 ASCII 图,`.` 空 `r` 玫瑰 `l` 丁香 `s` 天蓝 `m` 苔绿),眼睛 / 鼻子 / 12 片铜箔的位置在 `features()`。改完重跑即可。裁片由 patchwork.py 的同一套流程切出来(围条 + 平片 + 邻接编号),脸那条围条上印着眼洞和鼻孔,黄标签是铜箔位置。

`moony_plush.py` 是一个圆顶蘑菇(非马赛克)方案,留着没用。
