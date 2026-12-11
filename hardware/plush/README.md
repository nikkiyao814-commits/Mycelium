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
