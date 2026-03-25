# HEARTBEAT.md

## 工作日北京高峰期检查
- 规则：工作日北京时间 15:00-17:30 禁止发起多智能体投研
- 判断逻辑：见 is_peak() 函数

## 批处理完成检测
每次心跳时执行以下检查：

1. 检查文件 `D:\openclaw_workspace\output\batch_completion_report.json` 是否存在
2. 如果存在：
   - 读取 JSON 内容
   - 提取 completed、failed、profile_complete、profile_incomplete、last_completed_code、reason 字段
   - 组装飞书消息内容（使用俏皮语气）
   - 调用 message 工具发送到用户（target: ou_536316328b000126323df9245999a0bd）
   - 发送成功后删除该文件

3. 如果不存在：不处理

**飞书消息模板：**
- 窗口结束：🐷 批处理到窗口时间自然结束啦！完成 {completed} 只，失败 {failed} 只，档案完整 {profile_complete} 只，档案骨架 {profile_incomplete} 只～最新完成：{last_completed_code}
- 全部完成：🎉 全部股票分析完成！共 {completed} 只，失败 {failed} 只，档案完整 {profile_complete} 只～
- 被中断：⚠️ 批处理被中断了！已完成 {completed} 只，失败 {failed} 只，下次启动会从断点继续～
- 运行异常：❌ 批处理运行异常！已完成 {completed} 只，失败 {failed} 只，请检查日志～

**reason 对应的消息：**
- window_end: 窗口时间到自然结束
- all_done: 全部股票分析完成
- interrupted: 被中断
- error: 运行异常

## 其他心跳检查
（现有邮件日历等检查保持不变）
