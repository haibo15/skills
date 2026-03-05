---
name: wolai
description: wolai 开放 API 操作技能 - 读取/创建页面、块、数据表格等
metadata:
  requires:
    env:
      - WOLAI_APP_ID
      - WOLAI_APP_SECRET
      - WOLAI_TOKEN
---

# wolai API 操作

通过 wolai 开放 API 操作页面和数据。

## wolai 页面 ID

- **工作日志**: wQYRXYTeMGAUmSrVeMZiz7
- **clawbot**: kRT2Sb4gJmBKXxxEmBFDiM

## 使用方式

### 创建文本块
```bash
node {baseDir}/scripts/create-block.js <page_id> "内容"
```

### 创建多行内容（推荐）
```bash
node {baseDir}/scripts/create-blocks.js <page_id> "多行内容"
```

### 读取页面
```bash
node {baseDir}/scripts/get-block.js <page_id>
```

**注意**: 建议在 wolai 页面内手动设置格式（标题、列表等），API 插入纯文本

## 获取 Token

如果 Token 过期或未设置，调用：
```bash
node {baseDir}/scripts/get-token.js
```

## 功能

### 读取页面内容
```bash
node {baseDir}/scripts/get-block.js <page_id>
```

### 创建文本块
```bash
node {baseDir}/scripts/create-block.js <parent_id> "文本内容"
```

### 获取数据表格内容
```bash
node {baseDir}/scripts/get-database.js <database_id>
```

### 插入数据行
```bash
node {baseDir}/scripts/insert-row.js <database_id> <json_data>
```

## 页面 ID 获取

复制 wolai 页面链接，`wolai.com/` 后面的内容即为页面 ID。

例如：`https://www.wolai.com/xxx123` → 页面 ID: `xxx123`
