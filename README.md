# riscv-board-wandering

RISC-V Development Boards Wandering Project. It is part of the Jiachen Project.

请先阅读 [甲辰计划RISC-V开发板随缘漂流计划启动通知](https://mp.weixin.qq.com/s/lv6ucPFo3AmgUBW1MVfbUg) 或 [漂流计划章程](wandering-guidelines.cn.md) 以确保自己理解了这个漂流项目的目标和原理。

甲辰计划RISC-V开发板随缘漂流计划的表格设计好了第一版，[请想要捐赠或认领开发板的伙伴填写](https://www.wenjuan.com/s/UZBZJvWx2p/)。请在填写前确保自己在 [points.md](points.md) 中提交了自己的昵称和 GitHub ID。

## 查表与核对

[设备及库存](boards.md) · [漂流基地](dockbases.md) · [申请进度](applications.md) · [成员积分](points.md)

这个副本由 [rv2036 上游](https://github.com/rv2036/riscv-board-wandering) 的记录同步而来。表格反映对应提交时的状态，申请前请到上游核实余量。新增登记或申请请遵循上游章程。

在本副本根目录可用 Python 3.10 或更新版本离线查找设备，无需安装依赖。

```sh
python3 tools/board_tables.py
python3 tools/board_tables.py --find LicheePi
python3 tools/board_tables.py --find 杭州 --json
python3 -m unittest discover -s tests
```

- 默认校验四份表格的列数、申请编号、详情链接和库存数字。编号允许留空档，重复申请可以引用原单说明。
- `--find` 可按型号、配置或基地筛选。结果只列设备库存，数量未填写的行会单列，汇总只统计有数字的记录。查询不会读取网络、提交表单或修改积分。
- 在单元格内输入竖线时用 `\|` 转义。行尾空白备注也应保留对应的列。

## 相关报道和文章

- [甲辰漂流｜RISC-V开发板随缘漂流计划6月回忆](https://mp.weixin.qq.com/s/HOOta9YclwifDRDOsTJ-SA)
