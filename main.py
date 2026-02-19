"""FastAPI 入口：AI 新闻监控服务，端口 8888。"""

import logging
import threading
import sys
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse

# 将 worker-1 目录加入路径，复用共享模块
_WORKER1 = os.path.join(os.path.dirname(__file__), "..", "worker-1")
if _WORKER1 not in sys.path:
    sys.path.insert(0, os.path.abspath(_WORKER1))

import database
import scheduler as sched_module

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger(__name__)

_scheduler = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _scheduler
    # 初始化数据库
    database.init_db()
    logger.info("数据库初始化完成")

    # 启动调度器
    _scheduler = sched_module.create_scheduler()
    _scheduler.start()
    logger.info("调度器已启动")

    # 立即执行一次（在后台线程中运行，避免阻塞启动）
    t = threading.Thread(target=sched_module.hourly_job, daemon=True)
    t.start()
    logger.info("初始 hourly_job 已在后台启动")

    yield

    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("调度器已关闭")


app = FastAPI(title="AI News Monitor", version="1.0.0", lifespan=lifespan)


CATEGORY_ZH = {
    "research": "研究",
    "product": "产品",
    "industry": "行业",
    "policy": "政策",
}


def _to_chinese(article: dict) -> dict:
    """将文章字段名和部分值转换为中文表示。"""
    return {
        "编号": article.get("id"),
        "标题": article.get("title_zh") or article.get("title", ""),
        "原标题": article.get("title", ""),
        "链接": article.get("url", ""),
        "来源": article.get("source", ""),
        "发布时间": article.get("published_at", ""),
        "摘要": article.get("summary", ""),
        "重要性评分": article.get("importance_score", 5),
        "分类": CATEGORY_ZH.get(article.get("category", ""), article.get("category", "")),
        "收录时间": article.get("created_at", ""),
    }


@app.get("/news")
async def get_news(hours: int = 24):
    """返回最近 N 小时的新闻，按重要性降序排列。"""
    articles = database.get_recent(hours=hours)
    return {"数量": len(articles), "新闻列表": [_to_chinese(a) for a in articles]}


@app.get("/digest")
async def get_digest():
    """返回今日 top10 新闻。"""
    articles = database.get_today_top(limit=10)
    return {"数量": len(articles), "今日精华": [_to_chinese(a) for a in articles]}


@app.get("/health")
async def health():
    """健康检查：返回状态和数据库新闻总条数。"""
    try:
        all_news = database.get_recent(hours=24 * 365)
        count = len(all_news)
    except Exception:
        count = -1
    return {"status": "ok", "db": count}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8888)
