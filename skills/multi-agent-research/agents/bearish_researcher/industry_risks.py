"""
行业风险数据模块
包含全部111个行业的风险描述映射

数据来源：Tushare Pro stock_basic 全部行业（2026-03-20）

与 ``fundamental_analyst/industry_percentile.py`` 的关系：
- 本文件：用 ``get_industry_risk(industry)`` 返回**定性**风险文案（与 ``stock_basic.industry`` 字符串一致）；
- ``industry_percentile``：用**同一** ``industry`` 字段 + 单日全市场 ``daily_basic``，算 PE/PB **粗分位**（定量、横截面）。
"""

from typing import Dict, Any

# 行业-风险映射（全部111个行业）
_INDUSTRY_RISK_MAP: Dict[str, Dict[str, Any]] = {
    # ---- 化工/材料 ----
    "化工原料": {
        "risk": "化工原料行业周期下行",
        "severity": "高", "probability": 50, "potential_impact": "-15%",
        "early_warning_signals": ["大宗商品价格下跌", "产能过剩", "原材料成本上升"]
    },
    "化学制品": {
        "risk": "化工制品行业景气承压",
        "severity": "高", "probability": 50, "potential_impact": "-15%",
        "early_warning_signals": ["原材料价格波动", "环保政策收紧", "产能过剩"]
    },
    "化学制药": {
        "risk": "化学制药行业竞争加剧",
        "severity": "中", "probability": 45, "potential_impact": "-15%",
        "early_warning_signals": ["集采降价压力", "仿制药价格战", "原料药成本上涨"]
    },
    "农药化肥": {
        "risk": "化肥农药行业景气下行",
        "severity": "高", "probability": 50, "potential_impact": "-15%",
        "early_warning_signals": ["农产品价格下跌", "原材料成本上升", "出口需求下滑"]
    },
    "橡胶": {
        "risk": "橡胶行业周期波动",
        "severity": "中", "probability": 45, "potential_impact": "-15%",
        "early_warning_signals": ["下游汽车需求下滑", "原材料价格波动"]
    },
    "塑料制品": {
        "risk": "塑料制品行业需求承压",
        "severity": "中", "probability": 45, "potential_impact": "-12%",
        "early_warning_signals": ["下游需求疲软", "原材料价格上涨"]
    },
    "玻璃玻纤": {
        "risk": "玻璃玻纤行业周期下行",
        "severity": "中", "probability": 45, "potential_impact": "-15%",
        "early_warning_signals": ["房地产需求下滑", "产能过剩"]
    },
    "化学原料": {
        "risk": "化学原料行业周期波动",
        "severity": "中", "probability": 45, "potential_impact": "-15%",
        "early_warning_signals": ["大宗商品价格下跌", "产能过剩"]
    },
    "非金属材料": {
        "risk": "非金属材料行业需求下行",
        "severity": "中", "probability": 45, "potential_impact": "-15%",
        "early_warning_signals": ["基建投资放缓", "房地产需求下滑"]
    },
    "钢铁行业": {
        "risk": "钢铁行业周期下行",
        "severity": "高", "probability": 55, "potential_impact": "-20%",
        "early_warning_signals": ["下游需求疲软", "铁矿石价格波动", "产能过剩"]
    },
    "有色金属": {
        "risk": "有色金属行业波动加剧",
        "severity": "中", "probability": 50, "potential_impact": "-18%",
        "early_warning_signals": ["全球需求下滑", "大宗商品价格下跌", "海外政策风险"]
    },
    "贵金属": {
        "risk": "贵金属价格波动风险",
        "severity": "中", "probability": 50, "potential_impact": "-15%",
        "early_warning_signals": ["美元指数波动", "避险情绪消退", "央行抛售"]
    },
    "稀土": {
        "risk": "稀土行业政策与价格波动",
        "severity": "中", "probability": 45, "potential_impact": "-15%",
        "early_warning_signals": ["出口管制政策变化", "下游需求不及预期"]
    },
    "钨稀": {
        "risk": "钨稀金属价格波动",
        "severity": "中", "probability": 40, "potential_impact": "-12%",
        "early_warning_signals": ["下游需求疲软", "价格管制风险"]
    },
    "煤炭行业": {
        "risk": "煤炭行业景气下行",
        "severity": "高", "probability": 55, "potential_impact": "-20%",
        "early_warning_signals": ["新能源替代加速", "下游电力需求下滑", "价格管制"]
    },
    "石油行业": {
        "risk": "石油行业价格波动",
        "severity": "高", "probability": 55, "potential_impact": "-20%",
        "early_warning_signals": ["国际油价下跌", "地缘政治风险", "新能源替代"]
    },
    "燃气": {
        "risk": "燃气行业价格波动",
        "severity": "中", "probability": 40, "potential_impact": "-12%",
        "early_warning_signals": ["上游气价波动", "需求季节性下滑"]
    },
    "电力行业": {
        "risk": "电力行业盈利能力承压",
        "severity": "中", "probability": 45, "potential_impact": "-15%",
        "early_warning_signals": ["电价下调压力", "煤价高企", "利用小时数下降"]
    },
    "水务": {
        "risk": "水务行业盈利受限",
        "severity": "低", "probability": 35, "potential_impact": "-10%",
        "early_warning_signals": ["水价管制", "污水处理成本上升"]
    },
    "公用事业": {
        "risk": "公用事业政策与成本风险",
        "severity": "低", "probability": 35, "potential_impact": "-10%",
        "early_warning_signals": ["价格管制", "投资回报受限"]
    },
    "造纸行业": {
        "risk": "造纸行业需求疲软",
        "severity": "中", "probability": 45, "potential_impact": "-12%",
        "early_warning_signals": ["下游包装需求下滑", "纸浆成本波动", "环保限产"]
    },
    "包装材料": {
        "risk": "包装材料行业需求承压",
        "severity": "中", "probability": 45, "potential_impact": "-12%",
        "early_warning_signals": ["下游消费品需求下滑", "原材料价格波动"]
    },
    "印刷": {
        "risk": "印刷行业数字化冲击",
        "severity": "中", "probability": 40, "potential_impact": "-10%",
        "early_warning_signals": ["数字化替代", "下游出版需求下滑"]
    },
    "化纤行业": {
        "risk": "化纤行业周期波动",
        "severity": "中", "probability": 45, "potential_impact": "-15%",
        "early_warning_signals": ["原材料价格波动", "下游纺织需求下滑", "出口受阻"]
    },
    "纺织服装": {
        "risk": "纺织服装行业需求低迷",
        "severity": "中", "probability": 50, "potential_impact": "-15%",
        "early_warning_signals": ["消费需求疲软", "出口下滑", "库存积压"]
    },
    "服装家纺": {
        "risk": "服装家纺行业竞争加剧",
        "severity": "中", "probability": 45, "potential_impact": "-12%",
        "early_warning_signals": ["消费需求疲软", "电商冲击", "库存积压"]
    },
    "饰": {
        "risk": "饰品行业消费低迷",
        "severity": "中", "probability": 45, "potential_impact": "-12%",
        "early_warning_signals": ["消费降级", "金价波动", "出口下滑"]
    },
    "轻工行业": {
        "risk": "轻工行业需求承压",
        "severity": "中", "probability": 45, "potential_impact": "-12%",
        "early_warning_signals": ["消费需求疲软", "出口下滑"]
    },
    "文教休闲": {
        "risk": "文教休闲行业需求波动",
        "severity": "中", "probability": 45, "potential_impact": "-12%",
        "early_warning_signals": ["消费意愿下滑", "行业竞争加剧"]
    },
    "旅游酒店": {
        "risk": "旅游酒店行业复苏不及预期",
        "severity": "高", "probability": 50, "potential_impact": "-18%",
        "early_warning_signals": ["出行需求下滑", "消费降级", "季节性波动"]
    },
    "民航机场": {
        "risk": "民航机场行业客流承压",
        "severity": "高", "probability": 55, "potential_impact": "-20%",
        "early_warning_signals": ["出行需求下滑", "汇率波动", "地缘政治"]
    },
    "高速公路": {
        "risk": "高速公路车流量增速放缓",
        "severity": "中", "probability": 40, "potential_impact": "-12%",
        "early_warning_signals": ["汽车出行意愿下滑", "货车流量下降"]
    },
    "铁路公路": {
        "risk": "铁路公路运输需求承压",
        "severity": "中", "probability": 40, "potential_impact": "-12%",
        "early_warning_signals": ["货运量下滑", "客运需求疲软"]
    },
    "物流行业": {
        "risk": "物流行业价格战加剧",
        "severity": "高", "probability": 55, "potential_impact": "-18%",
        "early_warning_signals": ["价格战加剧", "用工成本上升", "需求增速放缓"]
    },
    "航运港口": {
        "risk": "航运港口行业周期下行",
        "severity": "高", "probability": 55, "potential_impact": "-20%",
        "early_warning_signals": ["全球贸易下滑", "运价下跌", "地缘政治"]
    },
    "商业百货": {
        "risk": "商业百货行业客流下滑",
        "severity": "高", "probability": 55, "potential_impact": "-18%",
        "early_warning_signals": ["电商冲击", "消费降级", "门店客流下滑"]
    },
    "专业连锁": {
        "risk": "专业连锁行业竞争加剧",
        "severity": "中", "probability": 45, "potential_impact": "-15%",
        "early_warning_signals": ["电商分流", "租金成本压力", "同店增速下滑"]
    },
    "一般零售": {
        "risk": "零售行业客流持续下滑",
        "severity": "高", "probability": 55, "potential_impact": "-18%",
        "early_warning_signals": ["电商冲击", "消费降级", "门店盈利下滑"]
    },
    "多元金融": {
        "risk": "多元金融行业风险暴露",
        "severity": "极高", "probability": 60, "potential_impact": "-25%",
        "early_warning_signals": ["资产质量恶化", "监管收紧", "流动性紧张"]
    },
    "证券": {
        "risk": "证券行业业绩波动加剧",
        "severity": "高", "probability": 55, "potential_impact": "-20%",
        "early_warning_signals": ["成交量萎缩", "自营业务亏损", "市场大幅波动"]
    },
    "保险": {
        "risk": "保险行业保费增速承压",
        "severity": "中", "probability": 45, "potential_impact": "-15%",
        "early_warning_signals": ["寿险新单下滑", "投资收益下降", "利率下行"]
    },
    "银行": {
        "risk": "银行资产质量恶化风险",
        "severity": "中", "probability": 45, "potential_impact": "-15%",
        "early_warning_signals": ["不良贷款率上升", "净息差收窄", "房地产风险暴露"]
    },
    "房地产开发": {
        "risk": "房地产行业持续低迷",
        "severity": "极高", "probability": 65, "potential_impact": "-30%",
        "early_warning_signals": ["销售持续下滑", "融资环境紧张", "房价下跌", "现金流断裂"]
    },
    "房地产服务": {
        "risk": "房地产服务业受冲击",
        "severity": "极高", "probability": 60, "potential_impact": "-25%",
        "early_warning_signals": ["二手房交易下滑", "中介关店潮", "信用风险"]
    },
    "建筑材料": {
        "risk": "建材行业需求持续下行",
        "severity": "高", "probability": 55, "potential_impact": "-18%",
        "early_warning_signals": ["房地产投资下滑", "基建投资放缓", "产能过剩"]
    },
    "装修装饰": {
        "risk": "装修装饰行业需求萎缩",
        "severity": "高", "probability": 55, "potential_impact": "-18%",
        "early_warning_signals": ["房地产竣工下滑", "消费降级", "应收账款回收难"]
    },
    "家电行业": {
        "risk": "家电行业需求持续低迷",
        "severity": "高", "probability": 50, "potential_impact": "-15%",
        "early_warning_signals": ["房地产销售下滑", "消费意愿低迷", "出口增速放缓"]
    },
    "装修建材": {
        "risk": "装修建材行业景气下行",
        "severity": "高", "probability": 55, "potential_impact": "-18%",
        "early_warning_signals": ["房地产需求萎缩", "原材料价格波动", "竞争加剧"]
    },
    "工程机械": {
        "risk": "工程机械行业周期下行",
        "severity": "高", "probability": 55, "potential_impact": "-20%",
        "early_warning_signals": ["基建投资放缓", "更新需求下降", "竞争加剧"]
    },
    "通用设备": {
        "risk": "通用设备行业需求放缓",
        "severity": "中", "probability": 45, "potential_impact": "-15%",
        "early_warning_signals": ["下游制造业投资下滑", "出口增速放缓"]
    },
    "专用设备": {
        "risk": "专用设备行业需求波动",
        "severity": "中", "probability": 45, "potential_impact": "-15%",
        "early_warning_signals": ["下游行业投资下滑", "技术迭代风险"]
    },
    "仪器仪表": {
        "risk": "仪器仪表行业需求波动",
        "severity": "中", "probability": 40, "potential_impact": "-12%",
        "early_warning_signals": ["下游工业需求下滑", "出口市场波动"]
    },
    "电气设备": {
        "risk": "电气设备行业竞争加剧",
        "severity": "中", "probability": 45, "potential_impact": "-15%",
        "early_warning_signals": ["原材料价格波动", "竞争加剧", "招标价格下降"]
    },
    "电源设备": {
        "risk": "电源设备行业竞争加剧",
        "severity": "高", "probability": 50, "potential_impact": "-18%",
        "early_warning_signals": ["产能过剩", "招标价格下降", "原材料成本波动"]
    },
    "电机": {
        "risk": "电机行业需求波动",
        "severity": "中", "probability": 40, "potential_impact": "-12%",
        "early_warning_signals": ["下游工业需求下滑", "出口市场波动"]
    },
    "电网设备": {
        "risk": "电网设备行业投资放缓",
        "severity": "中", "probability": 45, "potential_impact": "-15%",
        "early_warning_signals": ["电网投资不及预期", "招标价格下降"]
    },
    "汽车整车": {
        "risk": "汽车行业价格战加剧",
        "severity": "高", "probability": 55, "potential_impact": "-20%",
        "early_warning_signals": ["价格战持续", "新能源转型压力", "出口增速放缓", "库存高企"]
    },
    "汽车零部件": {
        "risk": "汽车零部件行业盈利承压",
        "severity": "高", "probability": 50, "potential_impact": "-18%",
        "early_warning_signals": ["下游整车压价", "原材料成本波动", "新能源转型压力"]
    },
    "无人驾驶": {
        "risk": "无人驾驶商业化不及预期",
        "severity": "高", "probability": 55, "potential_impact": "-20%",
        "early_warning_signals": ["商业化进度慢", "政策法规风险", "技术不成熟"]
    },
    "交运设备": {
        "risk": "交运设备行业需求波动",
        "severity": "中", "probability": 45, "potential_impact": "-15%",
        "early_warning_signals": ["下游需求下滑", "技术迭代风险"]
    },
    "电子元件": {
        "risk": "电子元件行业周期下行",
        "severity": "高", "probability": 55, "potential_impact": "-18%",
        "early_warning_signals": ["下游需求疲软", "产能过剩", "价格战", "出口受阻"]
    },
    "半导体": {
        "risk": "半导体行业周期下行",
        "severity": "高", "probability": 55, "potential_impact": "-20%",
        "early_warning_signals": ["全球芯片需求下滑", "海外出口管制", "产能过剩", "价格下跌"]
    },
    "电子化学品": {
        "risk": "电子化学品行业需求波动",
        "severity": "中", "probability": 45, "potential_impact": "-15%",
        "early_warning_signals": ["下游半导体需求下滑", "原材料价格波动"]
    },
    "光学光电子": {
        "risk": "光学光电子行业竞争加剧",
        "severity": "高", "probability": 50, "potential_impact": "-18%",
        "early_warning_signals": ["产能过剩", "价格战", "技术迭代风险"]
    },
    "消费电子": {
        "risk": "消费电子行业需求低迷",
        "severity": "高", "probability": 55, "potential_impact": "-18%",
        "early_warning_signals": ["下游手机/PC需求下滑", "创新乏力", "库存积压"]
    },
    "IT设备": {
        "risk": "IT设备行业需求放缓",
        "severity": "中", "probability": 45, "potential_impact": "-15%",
        "early_warning_signals": ["企业IT支出下滑", "服务器需求放缓"]
    },
    "软件服务": {
        "risk": "软件服务行业竞争加剧",
        "severity": "高", "probability": 50, "potential_impact": "-18%",
        "early_warning_signals": ["AI颠覆风险", "竞争加剧", "客户预算削减"]
    },
    "互联网服务": {
        "risk": "互联网行业监管与竞争压力",
        "severity": "高", "probability": 55, "potential_impact": "-20%",
        "early_warning_signals": ["监管政策收紧", "用户增长放缓", "广告收入下滑", "竞争加剧"]
    },
    "软件开发": {
        "risk": "软件开发行业竞争加剧",
        "severity": "中", "probability": 45, "potential_impact": "-15%",
        "early_warning_signals": ["AI替代风险", "人力成本上升", "项目交付压力"]
    },
    "互联网电商": {
        "risk": "电商行业竞争加剧与盈利压力",
        "severity": "高", "probability": 55, "potential_impact": "-20%",
        "early_warning_signals": ["价格战", "流量成本上升", "监管压力", "用户增长放缓"]
    },
    "通信设备": {
        "risk": "通信设备行业投资放缓",
        "severity": "高", "probability": 50, "potential_impact": "-18%",
        "early_warning_signals": ["运营商投资下滑", "出口受阻", "竞争加剧"]
    },
    "通信服务": {
        "risk": "通信服务行业用户增长放缓",
        "severity": "中", "probability": 45, "potential_impact": "-15%",
        "early_warning_signals": ["用户增长见顶", "提速降费压力", "ARPU下滑"]
    },
    "电信服务": {
        "risk": "电信服务行业增长放缓",
        "severity": "中", "probability": 45, "potential_impact": "-15%",
        "early_warning_signals": ["提速降费", "用户增长放缓", "ARPU下滑"]
    },
    "小金属": {
        "risk": "小金属价格波动风险",
        "severity": "中", "probability": 50, "potential_impact": "-18%",
        "early_warning_signals": ["下游需求疲软", "大宗商品价格波动"]
    },
    "黄金概念": {
        "risk": "黄金价格波动风险",
        "severity": "中", "probability": 50, "potential_impact": "-15%",
        "early_warning_signals": ["美元指数波动", "避险情绪变化", "央行购金节奏变化"]
    },
    "医疗器械": {
        "risk": "医疗器械行业集采压力",
        "severity": "高", "probability": 55, "potential_impact": "-18%",
        "early_warning_signals": ["集采降价", "进口替代压力", "研发投入大", "医院招标下滑"]
    },
    "医药商业": {
        "risk": "医药商业行业利润率承压",
        "severity": "中", "probability": 45, "potential_impact": "-12%",
        "early_warning_signals": ["集采降价传导", "两票制压力", "资金占用"]
    },
    "中药": {
        "risk": "中药行业政策与价格压力",
        "severity": "中", "probability": 45, "potential_impact": "-12%",
        "early_warning_signals": ["医保控费", "辅助用药限制", "原材料价格波动"]
    },
    "生物制品": {
        "risk": "生物制品行业研发风险",
        "severity": "极高", "probability": 55, "potential_impact": "-25%",
        "early_warning_signals": ["研发失败风险", "审评审批风险", "医保谈判降价"]
    },
    "医药行业": {
        "risk": "医药行业政策压力持续",
        "severity": "高", "probability": 50, "potential_impact": "-15%",
        "early_warning_signals": ["集采扩面", "医保谈判", "审评审批趋严"]
    },
    "农药兽药": {
        "risk": "农药兽药行业出口需求波动",
        "severity": "中", "probability": 45, "potential_impact": "-15%",
        "early_warning_signals": ["农产品价格下跌", "出口需求下滑", "环保限产"]
    },
    "食品饮料": {
        "risk": "食品饮料行业需求增速放缓",
        "severity": "中", "probability": 45, "potential_impact": "-12%",
        "early_warning_signals": ["消费降级", "原材料成本上涨", "竞争加剧", "渠道库存压力"]
    },
    "酿酒行业": {
        "risk": "酿酒行业需求承压",
        "severity": "高", "probability": 50, "potential_impact": "-15%",
        "early_warning_signals": ["消费降级", "动销放缓", "库存压力", "价格倒挂"]
    },
    "饮料乳品": {
        "risk": "饮料乳品行业需求疲软",
        "severity": "中", "probability": 45, "potential_impact": "-12%",
        "early_warning_signals": ["消费意愿下滑", "原材料成本上涨", "竞争加剧"]
    },
    "调味发酵": {
        "risk": "调味发酵行业需求放缓",
        "severity": "中", "probability": 40, "potential_impact": "-10%",
        "early_warning_signals": ["餐饮需求下滑", "原材料成本上涨", "竞争加剧"]
    },
    "乳品": {
        "risk": "乳品行业原奶价格波动",
        "severity": "中", "probability": 40, "potential_impact": "-10%",
        "early_warning_signals": ["原奶价格波动", "消费需求疲软", "婴配粉下滑"]
    },
    "肉制品": {
        "risk": "肉制品行业成本压力",
        "severity": "中", "probability": 40, "potential_impact": "-10%",
        "early_warning_signals": ["原材料价格波动", "消费需求疲软", "猪周期影响"]
    },
    "农业种植": {
        "risk": "农业种植行业收益波动",
        "severity": "中", "probability": 45, "potential_impact": "-15%",
        "early_warning_signals": ["农产品价格下跌", "自然灾害风险", "补贴政策变化"]
    },
    "林业草业": {
        "risk": "林业草业行业收益有限",
        "severity": "低", "probability": 35, "potential_impact": "-10%",
        "early_warning_signals": ["自然风险大", "周期长", "政策依赖"]
    },
    "农牧饲渔": {
        "risk": "农牧饲渔行业周期波动",
        "severity": "高", "probability": 50, "potential_impact": "-18%",
        "early_warning_signals": ["农产品价格波动", "畜禽周期", "自然灾害", "疫病风险"]
    },
    "宠物食品": {
        "risk": "宠物食品行业竞争加剧",
        "severity": "中", "probability": 40, "potential_impact": "-10%",
        "early_warning_signals": ["品牌竞争加剧", "出口市场波动"]
    },
    "公路铁路": {
        "risk": "铁路公路运输需求放缓",
        "severity": "中", "probability": 40, "potential_impact": "-12%",
        "early_warning_signals": ["货运量下滑", "客运需求疲软"]
    },
    "海洋经济": {
        "risk": "海洋经济行业波动大",
        "severity": "中", "probability": 45, "potential_impact": "-15%",
        "early_warning_signals": ["资源波动大", "政策风险", "出口市场波动"]
    },
    "综合行业": {
        "risk": "综合行业多元化风险",
        "severity": "中", "probability": 45, "potential_impact": "-15%",
        "early_warning_signals": ["主业不清晰", "协同效应差", "管理难度大"]
    },
    "环保行业": {
        "risk": "环保行业支付风险",
        "severity": "高", "probability": 50, "potential_impact": "-18%",
        "early_warning_signals": ["政府支付能力下降", "应收账款回收难", "竞争加剧"]
    },
    "电力设备": {
        "risk": "电力设备行业竞争加剧",
        "severity": "中", "probability": 45, "potential_impact": "-15%",
        "early_warning_signals": ["招标价格下降", "原材料成本波动", "出口市场波动"]
    },
    "航天航空": {
        "risk": "航空航天行业订单波动",
        "severity": "高", "probability": 50, "potential_impact": "-18%",
        "early_warning_signals": ["型号研制周期长", "订单波动大", "技术风险"]
    },
    "船舶制造": {
        "risk": "船舶制造行业周期波动",
        "severity": "高", "probability": 55, "potential_impact": "-20%",
        "early_warning_signals": ["新接订单波动", "汇率风险", "造船周期长"]
    },
    "航天装备": {
        "risk": "航天装备行业订单不确定性",
        "severity": "高", "probability": 50, "potential_impact": "-18%",
        "early_warning_signals": ["型号研制周期长", "订单不确定", "技术风险"]
    },
    "航空装备": {
        "risk": "航空装备行业需求波动",
        "severity": "中", "probability": 45, "potential_impact": "-15%",
        "early_warning_signals": ["下游整机需求下滑", "技术迭代快", "竞争加剧"]
    },
    "铁路设备": {
        "risk": "铁路设备行业投资放缓",
        "severity": "中", "probability": 45, "potential_impact": "-15%",
        "early_warning_signals": ["铁路投资不及预期", "招标延迟", "出口市场波动"]
    },
    "教育": {
        "risk": "教育行业政策与出生率风险",
        "severity": "极高", "probability": 60, "potential_impact": "-25%",
        "early_warning_signals": ["出生率持续下降", "监管政策变化", "竞争加剧", "现金流差"]
    },
    "游戏": {
        "risk": "游戏行业监管与竞争压力",
        "severity": "高", "probability": 55, "potential_impact": "-20%",
        "early_warning_signals": ["版号减少", "用户时长被分流", "监管趋严", "研发成本上升"]
    },
    "文化传媒": {
        "risk": "文化传媒行业需求疲软",
        "severity": "高", "probability": 50, "potential_impact": "-18%",
        "early_warning_signals": ["广告需求下滑", "内容监管", "数字化冲击", "票房波动"]
    },
    "影视概念": {
        "risk": "影视行业内容风险与票房波动",
        "severity": "极高", "probability": 55, "potential_impact": "-25%",
        "early_warning_signals": ["内容审查风险", "票房不确定", "明星片酬压力", "现金流差"]
    },
    "广告营销": {
        "risk": "广告营销行业需求持续下滑",
        "severity": "高", "probability": 55, "potential_impact": "-18%",
        "early_warning_signals": ["广告主预算削减", "媒介碎片化", "竞争加剧"]
    },
    "网络安全": {
        "risk": "网络安全行业竞争加剧",
        "severity": "中", "probability": 45, "potential_impact": "-15%",
        "early_warning_signals": ["巨头入场", "技术迭代快", "客户预算削减"]
    },
    "电子信息": {
        "risk": "电子信息行业周期下行",
        "severity": "高", "probability": 50, "potential_impact": "-18%",
        "early_warning_signals": ["下游需求疲软", "竞争加剧", "技术迭代风险"]
    },
    "PCB": {
        "risk": "PCB行业需求波动",
        "severity": "中", "probability": 45, "potential_impact": "-15%",
        "early_warning_signals": ["下游需求疲软", "原材料价格波动", "竞争加剧"]
    },
    "被动元件": {
        "risk": "被动元件行业周期波动",
        "severity": "中", "probability": 45, "potential_impact": "-15%",
        "early_warning_signals": ["下游需求波动", "日韩竞争", "原材料价格波动"]
    },
    "智能穿戴": {
        "risk": "智能穿戴行业创新乏力",
        "severity": "高", "probability": 50, "potential_impact": "-18%",
        "early_warning_signals": ["创新乏力", "用户换机周期拉长", "竞争加剧"]
    },
}


def get_industry_risk(industry: str) -> dict:
    """
    根据行业名称返回风险项
    未收录行业返回默认风险
    """
    if not industry:
        return {
            "risk": "行业风险",
            "severity": "中", "probability": 50, "potential_impact": "-15%",
            "early_warning_signals": ["行业景气下行", "竞争加剧"]
        }
    risk = _INDUSTRY_RISK_MAP.get(industry)
    if risk:
        return risk
    # 未收录行业 → 通用风险描述
    return {
        "risk": f"{industry}行业经营风险",
        "severity": "中", "probability": 50, "potential_impact": "-15%",
        "early_warning_signals": ["行业景气下行", "竞争加剧", "需求下滑"]
    }
