# Jina Reader Skill

使用 jina.ai Reader 抓取网页内容，返回干净的 Markdown 格式。

## 功能

- 绕过付费/登录限制抓取网页
- 支持 X (Twitter) 推文
- 返回干净的 Markdown 格式
- 免费，无需 API Key

## 使用方法

在任何网址前加上 `https://r.jina.ai/` 前缀即可。

### 示例

```
原始URL: https://xueqiu.com/u/7143769715
抓取URL: https://r.jina.ai/https://xueqiu.com/u/7143769715

原始URL: https://twitter.com/user/status/123456
抓取URL: https://r.jina.ai/https://twitter.com/user/status/123456
```

## 脚本

使用 `scripts/jina-read.js` 脚本：

```bash
node D:\openclaw_workspace\scripts\jina-read.js <URL>
```

或直接在浏览器访问：
```
https://r.jina.ai/<目标URL>
```
