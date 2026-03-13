# 知识星球 (zsxq) Skill

通过API获取知识星球星球内容。

## 环境配置

在 `skills/zsxq/.env` 文件中配置：

```
ZSXQ_TOKEN=你的token值
```

获取token方法：
1. 登录知识星球网页版 https://www.zsxq.com
2. F12 → Application → Cookies → 找到 `zsxq_access_token`
3. 复制value值

## 功能

### 获取星球帖子

获取指定星球（group_id）的最新帖子列表。

**参数**：
- `group_id`: 星球ID（从星球URL获取，如 https://wx.zsxq.com/group/88882288128442 中的 88882288128442）
- `count`: 获取数量，默认20

**使用方式**：
```
获取知识星球帖子：group_id=88882288128442, count=10
```

### 整理帖子内容（问答类）

将帖子整理成可读的摘要格式，**不带提问者和点赞数**。

**汇总模板**：
```
## 📅 YYYY年MM月DD日

**问题标题/关键词**
- 问题内容
- 回复回答（要点整理）

---

**问题标题/关键词**
- 问题内容
- 回复回答（要点整理）
```

---

*注：此skill使用知识星球开放API*
