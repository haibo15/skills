---
name: multi-agent-research-manifest-scripts
description: batch_manifest 磁盘同步（sync）与 JSON 结构统一（normalize）。
---

# Manifest 脚本说明

## 格式统一（`normalize_batch_manifests.py`）

将五个 `reports/batch_manifest_*.json` 规范为**同一套根结构与每条 `stocks` 的字段集合、字段顺序**：

**根对象（顺序固定）**：`stocks` → `completed` → `pending` → `failed` → `total` → `last_updated`

**每条股票（顺序固定）**：`status`、`name`、`stock_name`、`market`、`ts_code`、`attempts`、`last_attempt`、`error`、`report_path`、`profile_complete`

- 去掉单条记录里多余键（例如沪市曾有个别 `last_updated: null`）。
- `name` / `stock_name` 互相补全（缺一则复制另一项或代码）。
- 顶层计数按 `status` 重新汇总；`last_updated` 写为运行时的北京时间。

```powershell
py -3 scripts/normalize_batch_manifests.py
```

---

# 从磁盘同步 Manifest（`sync_manifests_from_disk.py`）

## 作用

在 `multi-agent-research` 技能内，批量扫描 `reports/` 下的单股工作目录（命名形如 `SH600482_中国动力`、`SZ300031_宝通科技`、`BJ920964_润农节水`），并**按磁盘事实**回写五个拆分 manifest 里对应代码的字段，使台账与本地文件一致。

## 会更新的字段（仅当该代码在磁盘上存在匹配目录时）

| 字段 | 规则 |
|------|------|
| `profile_complete` | 存在 `…/business_profile/*.md` → `true`，否则 `false` |
| `report_path` | `…/reports/*.md` 中取 **修改时间最新** 一篇的绝对路径（Windows 反斜杠）；无研报则 `""` |
| `status` | 上述 profile 与研报**同时具备** → `completed`，否则 → `pending` |

## 不会动的情况

- **没有**对应 `SH/SZ/BJ + 六位代码_*` 目录的 manifest 行：整行不改（避免误清历史状态）。
- `status == "running"`：**只**更新 `profile_complete` 与 `report_path`，**不**改 `status`（避免打断正在跑批的任务）。

每次运行还会重算各 manifest 顶层的 `total` / `completed` / `pending` / `failed`，并写入北京时间 `last_updated`。

## 市场与目录前缀对应

| Manifest 文件 | 在 `reports/` 下匹配的目录前缀 |
|----------------|-------------------------------|
| `batch_manifest_科创板.json` | `SH` + `688xxx` |
| `batch_manifest_沪市主板.json` | `SH` + `600/601/603/605/689…` |
| `batch_manifest_创业板.json` | `SZ` + `300xxx` |
| `batch_manifest_深市主板.json` | `SZ` + `000/001/002/003/301/302…` |
| `batch_manifest_北交所.json` | `BJ` + `92xxxx` |

同一 `(前缀, 六位代码)` 若存在多个文件夹（历史误建），脚本取**目录名字典序最前**的一个。

## 用法

在技能根目录（含 `reports/` 与 `scripts/` 的目录）执行：

```powershell
py -3 scripts/sync_manifests_from_disk.py
```

或：

```bash
python3 scripts/sync_manifests_from_disk.py
```

无需参数。标准输出为每个 manifest 的 `folder_hits` 与汇总计数，便于快速核对。

## 何时使用

- 手工整理、合并或删除 `reports` 下股票目录之后；
- 批量跑批之外单独生成了 `business_profile` 或 `reports` 里的 md，希望 manifest 与之一致；
- 科创板/北交所新建了 `SH688*` / `BJ92*` 目录后，需要把 `pending` 与路径一次性对齐。

## 注意事项

- 脚本以**磁盘为准**覆盖上述三字段；若目录里暂时缺研报，会把该行标为 `pending`（`running` 除外）。
- 不修改 `name`、`stock_name`、`ts_code`、`market`、`attempts`、`last_attempt`、`error` 等；需要时可另做脚本或在 `batch_runner` 里维护。

---

## Coordinator 写回（`coordinator/file_ops.py`）

单股研报成功路径会调用 **`update_manifest_for_stock()`**：按纯数字代码解析市场、写入与上表一致的十条字段，并对该文件 **全表重算** `completed` / `pending` / `failed` / `total`。与 `normalize_batch_manifests.py` 产出的 JSON 结构一致；不再写入根级 `last_completed_code`（与当前五个 manifest 统一 schema 对齐）。
