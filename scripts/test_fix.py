"""测试当前注入函数"""
import sys, re
sys.path.insert(0, r'D:\openclaw_workspace\skills\multi-agent-research')
from coordinator.phase0 import _inject_llm_content_into_skeleton

# 读取骨架（20行版本）
skeleton_path = r'D:\openclaw_workspace\skills\multi-agent-research\reports\SZ000010_美丽生态\business_profile\SZ000010_美丽生态.md'
with open(skeleton_path, encoding='utf-8', errors='replace') as f:
    skeleton = f.read()

# 模拟 LLM 输出的完整档案（所有章节都有内容）
llm_content = """## 一、核心业务一句话描述
美丽生态主营业务为园林绿化工程施工、园林景观设计及生态修复业务。

## 二、主营构成
公司主营构成包括园林绿化工程（占比约70%）、景观设计（占比约20%）及其他业务（占比约10%）。

## 三、主要产品与服务
1. 园林绿化工程
2. 地产景观工程
3. 生态修复工程

## 四、盈利模式
公司通过承接市政园林和地产景观项目获取工程承包收入。

## 五、行业定位与竞争格局
美丽生态是华东地区领先的园林绿化企业，在市政园林细分市场具有较强竞争力。

## 六、关键客户/渠道
主要客户为地方政府（市政项目）和万科、绿地等房地产企业。

## 七、业务风险清单
| 风险类型 | 具体风险 | 影响程度 |
|---------|---------|---------|
| 应收账款风险 | 回款周期长、应收账款高 | 中高 |
| 行业风险 | 房地产调控影响园林需求 | 中 |

## 八、潜在利好催化
| 事件类型 | 触发条件 | 预期影响 | 逻辑链 |
|---------|---------|---------|-------|
| 政策利好 | 新型城镇化建设提速 | 市政园林订单增加 | 政策→投资→订单→收入 |

## 九、潜在利空催化
| 事件类型 | 触发条件 | 潜在损失 | 逻辑链 |
|---------|---------|---------|-------|
| 房地产风险 | 主要客户流动性紧张 | 应收账款减值 | 违约→减值→利润下降 |

## 十、最新财务数据
公司2024年年报：营收约15.3亿元，同比下降约8%；净利润约0.75亿元。（数据截至2024-12-31）"""

result = _inject_llm_content_into_skeleton(skeleton, llm_content, "2026-03-25", 70)

# 统计
print(f"Total length: {len(result)}")
sections = re.findall(r'## \d+、', result)
print(f"Section headers found: {sections}")
print(f"Count '（待研究填写）': {result.count('（待研究填写）')}")
print(f"Count '## 一、': {result.count('## 一、')}")

# 显示开头和结尾各300字
print("\n--- 开头 300 字 ---")
print(result[:300])
print("\n--- 结尾 300 字 ---")
print(result[-300:])
