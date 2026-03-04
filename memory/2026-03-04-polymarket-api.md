# Session: 2026-03-04 03:10:08 UTC

- **Session Key**: agent:main:main
- **Session ID**: 9dab5cb9-e89f-4e79-8489-a9cf1e5f03bb
- **Source**: webchat

## Conversation Summary

user: Sender (untrusted metadata):
```json
{
  "label": "openclaw-control-ui",
  "id": "openclaw-control-ui"
}
```

[Wed 2026-03-04 09:42 GMT+8] https://docs.polymarket.com/cn/api-reference/introduction Polymarket API 能干嘛，需要付费吗，可以直接调取预测数据？
assistant: 根据 Polymarket API 文档：

## Polymarket API 能做什么？

**三个 API：**

| API | 端点 | 用途 |
|-----|------|------|
| **Gamma API** | `gamma-api.polymarket.com` | 市场、事件、标签、搜索、公开资料 |
| **Data API** | `data-api.polymarket.com` | 用户持仓、交易记录、排行榜、持仓数据 |
| **CLOB API** | `clob.polymarket.com` | 订单簿、实时价格、下单/撤单（交易操作） |

## 是否付费？

- **Gamma API 和 Data API：完全公开，免费使用，无需认证**
- CLOB API：公开端点（价格、订单簿）免费，交易端点需要认证

## 能否直接调取预测数据？

**可以。** 你可以通过 API 获取：
- 市场列表和详情 (`List markets`, `Get market by id`)
- 实时价格 (`Get market price`, `Get last trade price`)
- 价格历史 (`Get prices history`)
- 事件信息 (`List events`, `Get event by slug`)

比如查询 "特朗普是否当选2024总统" 这种预测市场的当前概率，直接调 API 就行。

**注意：** API 有速率限制，且不对中国用户提供服务（Geographic Restrictions）。
