"""测试注入修复"""
import sys, re
sys.path.insert(0, r'D:\openclaw_workspace\skills\multi-agent-research')
from coordinator.phase0 import _inject_llm_content_into_skeleton

# 读取骨架
skeleton_path = r'D:\openclaw_workspace\skills\multi-agent-research\reports\SZ000010_美丽生态\business_profile\SZ000010_美丽生态.md'
skeleton = open(skeleton_path, encoding='utf-8', errors='replace').read()

# 模拟 LLM 生成的完整档案
llm_fake = """
## 一、核心业务一句话描述
美丽生态是一家专注于园林绿化和生态修复的公司，主要从事市政园林、地产景观、生态修复等业务。

## 二、主营构成
公司主营包括园林工程施工、园林景观设计、生态修复工程等。

## 三、主要产品与服务
- 园林绿化工程
- 生态修复
- 景观设计

## 四、盈利模式
公司通过承接园林绿化工程项目获取工程收入，以施工承包为主。

## 五、行业定位与竞争格局
公司在华东地区园林绿化市场具有一定市场份额，属于区域性龙头企业。

## 六、关键客户/渠道
主要客户为地方政府和房地产开发商。

## 七、业务风险清单
| 风险类型 | 具体风险 | 影响程度 |
|---------|---------|---------|
| 行业风险 | 房地产调控影响 | 中 |
| 应收账款 | 回款周期长 | 高 |

## 八、潜在利好催化
| 事件类型 | 触发条件 | 预期影响 | 逻辑链 |
|---------|---------|---------|-------|
| 政策利好 | 生态投资加码 | 订单增加 | 政策→投资→订单→收入 |

## 九、潜在利空催化
| 事件类型 | 触发条件 | 潜在损失 | 逻辑链 |
|---------|---------|---------|-------|
| 房地产风险 | 客户违约 | 应收账款减值 | 违约→减值→利润下降 |

## 十、最新财务数据
公司2024年营收约15亿元，净利润约0.8亿元。（数据截至2024年年报）
""".strip()

result = _inject_llm_content_into_skeleton(skeleton, llm_fake, "2026-03-25", 70)

# 检查结果
sections_found = re.findall(r'## \d+、', result)
print(f"Sections found: {sections_found}")
print(f"Total length: {len(result)}")
print(f"Count of '（待研究填写）': {result.count('（待研究填写）')}")
print(f"Count of '## 一、': {result.count('## 一、')}")

# 显示开头和结尾
print("\n--- 开头 300 字 ---")
print(result[:300])
print("\n--- 结尾 300 字 ---")
print(result[-300:])
