# 🐷 小猪的 LLM Wiki

> 知识库的核心价值是「知识网络」，不只是存储。

---

## 两套规则

### 工作文档（自己产生的）

- **原件位置**：`D:\BaiduSyncdisk\`（本地已有，不复制到 Wiki）
- **Wiki 存储**：`sources/work/bangsheng/` — 深度摘要存档
- **知识网络**：`pages/notes/` — 跨文档综合分析

```
工作流程：本地已有原件 → 发送申报材料给AI → 生成深度摘要存档
```

### 投资/学习文档（别人的成果）

- **原件位置**：`sources/investment/`、`sources/study/`
- **Wiki 存储**：存原文
- **知识网络**：`pages/` — 从原文提炼的知识网络

```
工作流程：存原文 → 提炼摘要 → 建立知识网络
```

---

## 目录结构

```
wiki/
├── sources/
│   ├── work/bangsheng/    # 工作文档摘要存档（8个分类）
│   ├── investment/         # 投资资料原文
│   └── study/             # 学习资料原文
├── pages/
│   ├── entities/          # 实体页（人物/公司）
│   ├── concepts/          # 概念页（投资/政策/技术）
│   ├── studies/          # 研究分析
│   └── notes/             # 综合笔记（跨文档洞察）
├── index.md               # 总索引
├── schema.md              # 维护规范（v2.0）
└── log.md                 # 操作日志
```

---

## 快速开始

### 存入新工作文档

把申报材料发给小猪，说"处理一下这个文档"

- ❌ 不需要发：通知文件、入选结果文件
- ✅ 需要发：申报材料（自己写的申报书、可研报告等）

### 问问题

直接问，我会先查 Wiki 再回答，好的答案会沉淀回 Wiki

### 查看结构

- `sources/work/bangsheng/01_创新平台/` → 创新平台类
- `sources/work/bangsheng/02_企业荣誉/` → 企业荣誉类
- `sources/work/bangsheng/04_产品推荐/` → 产品推荐类
- `pages/notes/` → 深度综合分析

---

## 最近动态

最近的 ingest 和问答记录：[log.md](log.md)

---

*由小猪维护 🐷 | 最后更新：2026-04-22 | Schema v2.0*
