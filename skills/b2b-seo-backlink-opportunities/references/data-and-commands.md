# 离线计算器

Python 3.11+，标准库，无联网请求。支持 CSV/TSV（UTF-8 BOM、UTF-16 BOM）、常见英文 Semrush 字段以及代码中列明的来源页/目标页别名。其他平台或 XLSX 先由 Codex 使用现有表格工具核列并转换，保留原件；不能宣称所有平台列名均已支持。

Codex 生成 manifest，用户不需要手写：

```json
{
  "exports": [
    {"competitor": "competitor-a.com", "file": "a.csv", "role": "competitor", "completeness": "所选范围行数与界面一致"},
    {"competitor": "competitor-b.com", "file": "b.csv", "role": "competitor", "completeness": "供应商总数未核"},
    {"competitor": "our-site.com", "file": "ours.csv", "role": "own", "completeness": "仅本次导出"}
  ],
  "tenant_suffixes": ["substack.com", "atlassian.net"]
}
```

路径相对 manifest 所在目录，也可使用明确绝对路径。`own` 可省略；空的本站表（仅表头）表示提供了零行导出，与未提供不同。`tenant_suffixes` 是人工核实的独立托管子站后缀，不要随意把普通公司域名加进去。该字段只影响 site-matrix，不改主域矩阵。

```bash
python3 scripts/intersect.py --manifest /path/manifest.json --out /path/run-01 --min-competitors 1
```

输出：
- `domain-matrix.csv`：每个来源主域对各竞品的 0/1、覆盖数、辅助指标与代表页、原始行 ID。
- `site-matrix.csv`：按独立托管子站重算的相同矩阵；并非所有独立经营主体的最终识别。
- `research-queue.csv`：达到门槛的主域，排序规则见 run.json。
- `relationships.csv`：原始行转换后的完整关系与排除原因。
- `rejected-rows.csv`：无法可靠解析的行与原因；不能静默丢弃。
- `run.json`：版本、文件校验值、范围、计数、错误与限制。

首次用1是为了先保留所有覆盖档位；用户选择范围后，按矩阵生成研究批次，或用所选门槛输出到新的运行目录。门槛必须为1到实际不同竞品数N。脚本支持动态N，`run.json`记录`competitor_total`，覆盖分布按数字降序（10、9…1），矩阵同时记录覆盖比例。它不自动替用户决定调查多少个。

重复提供同一文件会报错；同一竞品的不同文件可以汇合但仍只计一个竞品。CSV 行号指逻辑记录编号（含表头），不一定等于文本编辑器中的物理行号。代表页按 Page ascore 高者、URL、行 ID 选定；它不是来源域所有页面。

输出 CSV 保留原始文本用于程序处理，不建议直接双击当阅读表。阅读版 XLSX 把原始字符串明确写成文本，数值列按数字处理，不把 `=...` 等原始值执行为公式。

主域视图使用PSL的ICANN部分，因此会合并托管平台。子站视图另外使用PSL的PRIVATE部分和已核实的`tenant_suffixes`，用于纠正此类汇总；两个视图的计数不能混称。

## 后缀表

`assets/public_suffix_list.dat` 来自 [Public Suffix List](https://publicsuffix.org/list/public_suffix_list.dat)，保留文件内 MPL 2.0 许可说明。本候选包保存 2026-11-08 获取的快照；每次运行记录 SHA256。更新前保留旧文件与既有 run，避免不同后缀规则导致历史结果不可重现。
