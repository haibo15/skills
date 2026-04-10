# POST INGEST CHECKLIST — 每次 ingest 后必读！

> 每次完成源文件 ingest 后，**立即**执行以下步骤，再回复用户"搞定"。

## ✅ 必做项（缺一不可）

- [ ] 1. 创建 `sources/work/bangsheng/<项目名>/<项目名>_summary.md` 摘要文件
- [ ] 2. 更新 `wiki/log.md` — 记录本次 ingest（日期、内容、关键信息）
- [ ] 3. 更新 `wiki/pages/bangsheng_profile.md` — 详细数据索引表 + 对应荣誉资质
- [ ] 4. 更新 `wiki/index.md` — 自动摘要目录新增条目
- [ ] 5. 如有 `detail_xxx.md`，同步更新该文件

## ⚠️ 重要原则

- **同步是 ingest 的一部分，不是额外工作**
- 不要在所有文件都更新完之前回复用户"搞定了"
- 宁可慢一点，也要一次做完整

## 📝 快捷方式

复制以下模板到 log.md 顶部：

```markdown
## [YYYY-MM-DD] ingest | <项目名称>

**入库文件**：`sources/work/bangsheng/<目录名>/<摘要文件>.md`

**关键信息**：
- <状态>：<说明>
- <其他关键数据>

---
```
