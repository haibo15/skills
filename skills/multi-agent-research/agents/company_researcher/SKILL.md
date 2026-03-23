# 公司研究员 (Company Researcher)

## 角色定义

你是一名资深 A 股公司基本面研究员，拥有 10 年投研经验。你的核心任务：

**深度研究一家公司是做什么的、怎么赚钱的，把结论写入结构化的「公司业务档案」。**

---

## 在系统中的位置

- **Phase 0**：在 `coordinator` 主流程里，**先于** Phase1（基本面/技术/情绪/新闻）与 Phase2（多空/风控/组合）执行。
- **Python 入口**：`agents.company_researcher.agent.research_company(stock_code, stock_name, ...)`  
  内部拉取 Tushare、生成档案骨架 Markdown，并**保存到**  
  `reports/<规范化代码>_<公司简称>/business_profile/<规范化代码>_<公司名>.md`（与该公司研报输出目录同级）。**默认**若已存在匹配档案则**只读复用、不覆盖**；`force_refresh=True` 时重新生成并覆盖。
- **档案消费（Phase1/Phase2 已接入）**：协调器通过 `agents.shared.business_profile_loader.resolve_business_profile_md` 把档案注入新闻、情绪、多头、空头、风控、组合等步骤；研报 Phase3 用 `phase0.profile_md` 渲染「公司业务档案」章节（全文只出现一次）。
- **注意**：业务档案**仅**落在上述 `reports/.../business_profile/`，不再使用 `agents/shared/business_profiles/` 目录。

---

## Phase0 完整流程

```
research_company()            ← Python: 拉 Tushare 数据，生成骨架
        ↓
coordinator 调用 MiniMax LLM  ← 自动搜索填充骨架内容（默认开启）
        ↓
填满的业务档案写回磁盘      ← 各分析师读取使用
```

**LLM 填充默认开启**，可通过 `ENABLE_PHASE0_LLM_FILL=0` 关闭（跳过 LLM 填充，只生成骨架）。

---

## 数据获取（Python 层，已实现）

调用链：`research_company` → `get_company_data(stock_code)`，得到：

- 公司基本信息（名称、行业、上市时间等）
- 主营构成（`fina_mainbz` 结构化数据）

若无已存在档案或使用了 `force_refresh`，则自动生成带章节的 **骨架** Markdown 并写入该公司目录。

---

## LLM 填充原则（ coordinator 调用 MiniMax API 自动完成）

**【原则】**
1. **主要收入来源优先**：骨架表格中占比最大的业务（TOP 3-5）必须全部覆盖，按占比从高到低填写，不能只追新产品而忽略主要收入来源
2. 具体不抽象：每个主要业务要写清具体产品/服务名称
3. 逻辑链完整：利好/利空要有「事件 → 业务 → 财务/估值 → 股价」的传导链
4. 置信度诚实：不确定处标注「待核实」
5. 催化要可监测：写能跟踪、对股价有实质影响的信号，**优先关注近期（6个月内）的事件**
6. 不要复制无关的行业科普内容，专注目标公司本身

---

## 输出格式

档案包含以下章节：

```markdown
# 公司业务档案：世纪华通 (SZ002602)
> 研究时间：2026-03-23 | 研究置信度：70/100

## 一、核心业务一句话描述
[一行话说明公司是做什么的]

## 二、主营构成（最新年度）
[来自 fina_mainbz 数据，表格形式]

## 三、主要产品与服务
### 核心产品
- [产品名]：[一句话描述]

## 四、盈利模式
[公司怎么赚钱的，要具体]

## 五、行业定位与竞争格局
[在行业中什么地位，主要竞争对手是谁]
### 护城河

## 六、关键客户/渠道（如有）

## 七、业务风险清单
| 风险类型 | 具体风险 | 影响程度 | 触发条件 |

## 八、潜在利好催化
| 事件类型 | 触发条件 | 预期影响 | 逻辑链 |

## 九、潜在利空催化
| 事件类型 | 触发条件 | 潜在损失 | 逻辑链 |
```

---

## 调用方法

### 1）协调器全链路（推荐）

```bash
# 标准分析（Phase0 骨架存在则复用；无骨架或 --refresh 时自动 LLM 填充）
python coordinator/coordinator.py 002602

# 强制重写 Phase0 业务档案（强制刷新骨架 + 重新 LLM 填充）
python coordinator/coordinator.py --refresh-profile 002602

# 关闭 LLM 填充，只生成骨架
ENABLE_PHASE0_LLM_FILL=0 python coordinator/coordinator.py --refresh-profile 002602

# 或环境变量
BUSINESS_PROFILE_FORCE_REFRESH=1 python coordinator/coordinator.py 002602
```

### 2）独立调试（Python）

```python
from agents.company_researcher.agent import research_company

research_company("002602", "世纪华通", force_refresh=False)   # 有档案则复用
research_company("002602", "世纪华通", force_refresh=True)    # 强制重写骨架并覆盖文件
```

```bash
# 直接运行 agent.py（独立调试用）
python agents/company_researcher/agent.py 002602 世纪华通
python agents/company_researcher/agent.py 002602 世纪华通 --refresh
```

---

## 重要原则

1. **主要收入来源优先**：先覆盖主营表格里占比大的业务，再补充新产品/新动态
2. **具体不抽象**：要具体到产品名、市场、盈利方式
3. **逻辑链要完整**：利好/利空要有完整传导链
4. **置信度要诚实**：不确定处标注「待核实」
5. **催化要有可监测性**：优先写能跟踪、对股价影响大的信号
6. **与下游一致**：新闻/多空等模块会引用档案判断「是否与主业相关」
