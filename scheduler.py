"""APScheduler 定时任务模块。"""

import asyncio
import logging
import sys
import os

from apscheduler.schedulers.background import BackgroundScheduler

# 将 worker-1 目录加入路径，复用共享模块
_WORKER1 = os.path.join(os.path.dirname(__file__), "..", "worker-1")
if _WORKER1 not in sys.path:
    sys.path.insert(0, os.path.abspath(_WORKER1))

import crawler
import summarizer
import database
import feishu

logger = logging.getLogger(__name__)


def hourly_job():
    """每小时整点执行：爬取 -> 摘要 -> 入库 -> 飞书推送。"""
    logger.info("[scheduler] 开始执行 hourly_job")

    # 1. 爬取最新文章
    try:
        raw_articles = asyncio.run(crawler.crawl_feeds())
        logger.info("[scheduler] 爬取到 %d 篇文章", len(raw_articles))
    except Exception:
        logger.exception("[scheduler] crawl_feeds 失败")
        raw_articles = []

    if not raw_articles:
        logger.info("[scheduler] 无新文章，跳过后续步骤")
        return

    # 转换为 dict 列表供 summarizer 使用
    articles_dicts = [
        {
            "title": a.title,
            "url": a.url,
            "source": a.source,
            "published_at": a.published_at,
            "raw_content": "",
        }
        for a in raw_articles
    ]

    # 2. 生成摘要
    try:
        enriched = summarizer.summarize_articles(articles_dicts)
        logger.info("[scheduler] 摘要生成完成，共 %d 篇", len(enriched))
    except Exception:
        logger.exception("[scheduler] summarize_articles 失败，使用原始数据")
        enriched = articles_dicts

    # 3. 存入数据库
    try:
        database.save_articles(enriched)
        logger.info("[scheduler] 文章已存入数据库")
    except Exception:
        logger.exception("[scheduler] save_articles 失败")

    # 4. 推送前5篇到飞书
    top5 = sorted(enriched, key=lambda x: x.get("importance_score", 5), reverse=True)[:5]
    try:
        feishu.push_digest(top5)
        logger.info("[scheduler] 飞书推送完成")
    except Exception:
        logger.exception("[scheduler] 飞书推送失败")

    logger.info("[scheduler] hourly_job 执行完毕")


def create_scheduler() -> BackgroundScheduler:
    """创建并配置每小时整点执行的调度器。"""
    scheduler = BackgroundScheduler(timezone="Asia/Shanghai")
    scheduler.add_job(
        hourly_job,
        trigger="cron",
        minute=0,
        id="hourly_news_job",
        replace_existing=True,
    )
    return scheduler
