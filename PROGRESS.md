# PROGRESS.md

记录开发过程中的经验教训，供 Claude Code worker 参考。

## 项目启动
- 2026-02-18：项目初始化
- 2026-02-18：实现 crawler.py
  - 使用 feedparser 解析 RSS，用 run_in_executor 包装同步调用实现 async
  - 三个源：VentureBeat、The Verge、arXiv cs.AI
  - 按 published_parsed/updated_parsed 过滤最近 24 小时文章
  - 无发布时间的文章视为新文章保留
  - 单源失败 try/except 捕获后跳过，不影响其他源
  - 测试通过：The Verge 5 篇，arXiv 225 篇，共 230 篇
