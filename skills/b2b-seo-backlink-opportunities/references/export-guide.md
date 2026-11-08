# 外链原表怎样下载

## 推荐首轮设置

在用户已授权的 Semrush / Ahrefs 入口查询各竞品根域，统一是否包含子域。选择带具体 **来源页 URL、目标 URL** 的 Backlinks 明细，不只下载域名清单。

| 设置 | 推荐 | 用途与限制 |
|---|---|---|
| 状态 | Active / Live | 找当前可能存在的机会；失效回收任务另做 Lost 数据 |
| 链接属性 | All，保留 Follow/Nofollow/Sponsored/UGC | 事后筛选；只取 Follow 会漏掉部分社区和赞助渠道 |
| 每域条数 | 首轮每域 1 条 | 降低体量，用于交集；它只是一个调查入口 |
| 重要候选 | 补该来源域的全部链接 | 查是否同时存在项目、文章、广告和目录等不同机制 |
| 排序 | 导出前记录；可按页面分数降序选代表页 | 截断会偏向排序靠前者，不能隐藏 |
| 数量 | 导出所选范围内全部可用行 | 记录界面总数、实际行数、是否有套餐上限或分页 |
| 国家/地区 | 记录实际筛选，默认不凭空套用关键词库国家 | 来源站地区和目标受众不能仅由 TLD 判定 |
| 日期 | 尽量同日导出，记录采集日期 | First/Last seen 是工具观察日期，不是创建/成交日期 |

保留原文件名，建议用户在文件名中含竞品域名；不要求重命名表头。20–30 个竞品按同一口径逐个导出。已经拿到的有效导出可以先分析，其他范围作为补数建议。

最少字段：Source URL、Target URL。强烈建议保留来源标题、锚文本、页面分数、外链/内链数、各种链接属性、首次/最近发现、New/Lost。若只有 Referring domains 表，可以算域名交集，但逐页分析前必须补实际来源页。

## 本次 19 个 Semrush 字段怎么用

| 字段 | 作用 | 不应得出的结论 |
|---|---|---|
| Page ascore | 代表来源页的辅助排序指标 | 不是 Domain AS、Google 分数或可获得概率 |
| Source title / Source url | 识别页面主题并打开原页 | 标题相关不证明链接仍在 |
| Target url | 判断链接落在竞品哪个资产 | 域名命中不等于指定 URL 命中 |
| Anchor | 理解引用目的与上下文 | 商业锚文本不能单独证明买链接 |
| External links / Internal links | 看导航、目录和链接密集情况 | 链接多不自动等于垃圾站 |
| Nofollow / Sponsored / Ugc | 工具记录的属性 | false 不证明免费、非赞助或编辑原创 |
| Text / Frame / Form / Image | 链接呈现类型 | iframe、表单、脚本中的 URL 不能当正文 anchor |
| Sitewide | 工具报告的跨页位置线索 | 单条导出不足以核验整个站的分布 |
| First seen / Last seen | 工具发现时间 | 不是付款日期，也不是今日有效证明 |
| New link / Lost link | 观察窗口中的变化 | 新/旧不表示质量或本站获链状态 |

官方依据：
- [Semrush Backlinks Report](https://www.semrush.com/kb/501-backlinks-report-manual)：筛选后导出会保留筛选范围。
- [Semrush Referring Domains](https://www.semrush.com/kb/1616-referring-domains)：引用域及筛选口径。
- [Ahrefs Link Intersect](https://help.ahrefs.com/en/articles/816374-how-to-use-link-intersect-to-find-backlink-ideas-from-competitor-websites)：交集机会研究。

界面和套餐会变化，以实际打开的当前界面为准；这些链接用于理解原则，不固定按钮坐标。
