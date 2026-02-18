# AI News Monitor — CLAUDE.md

## 项目目标
监控 AI 领域最新新闻，每10分钟爬取一次，用 Claude API 生成摘要，并按重要性排序，提供每日精华。

## 技术栈
- Python 3.11+
- FastAPI（后端 API + 定时任务）
- SQLite（新闻存储，用 SQLAlchemy）
- httpx + BeautifulSoup4（爬虫）
- Anthropic Python SDK（摘要生成）
- APScheduler（定时任务）

## 项目结构
```
ai-news-monitor/
├── CLAUDE.md
├── PROGRESS.md
├── README.md
├── requirements.txt
├── main.py              # FastAPI 入口 + 定时调度
├── crawler.py           # RSS/网页爬虫，获取原始新闻
├── summarizer.py        # 调用 Claude API 生成摘要 + 打分
├── models.py            # SQLAlchemy 数据模型（NewsItem）
├── database.py          # 数据库连接管理
├── api.py               # REST API 路由
└── config.py            # 配置（API Key、爬取源、间隔等）
```

## 数据来源（RSS 优先）
- https://feeds.feedburner.com/oreilly/radar/atom
- https://rss.arxiv.org/rss/cs.AI
- https://rss.arxiv.org/rss/cs.LG
- https://venturebeat.com/category/ai/feed/
- https://www.theverge.com/rss/ai-artificial-intelligence/index.xml

## 数据模型（NewsItem）
- id, title, url, source, published_at
- raw_content（原始正文）
- summary（Claude 生成的中文摘要，100字以内）
- importance_score（1-10，Claude 打分）
- category（research/product/industry/policy）
- created_at

## API 端点
- GET /news?limit=20&date=today — 按重要性排序的新闻列表
- GET /news/{id} — 新闻详情
- GET /digest/today — 今日精华（top 10，带摘要）
- POST /crawl/trigger — 手动触发一次爬取

## 环境变量
- ANTHROPIC_API_KEY — Claude API Key（必须）
- ANTHROPIC_BASE_URL — 可选，默认 https://api.anthropic.com

## 开发规范
- 所有函数加 async/await（FastAPI + asyncio）
- 爬虫失败不抛异常，记录日志后跳过
- Claude 摘要调用加 try/except，失败时 summary = title
- 每次新建功能，先更新 PROGRESS.md 记录思路

## 当前任务
见 CC Manager 任务队列（http://118.25.107.200）
