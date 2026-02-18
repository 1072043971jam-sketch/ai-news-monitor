"""RSS 爬虫模块：爬取 AI 新闻源，返回最近 24 小时内的文章列表。"""

import asyncio
import logging
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass
from time import mktime

import feedparser

logger = logging.getLogger(__name__)

RSS_FEEDS = [
    {
        "url": "https://venturebeat.com/category/ai/feed/",
        "source": "VentureBeat",
    },
    {
        "url": "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml",
        "source": "The Verge",
    },
    {
        "url": "https://rss.arxiv.org/rss/cs.AI",
        "source": "arXiv cs.AI",
    },
]


@dataclass
class RawArticle:
    title: str
    url: str
    source: str
    published_at: datetime


def _parse_published(entry) -> datetime | None:
    """从 feed entry 中解析发布时间，返回 UTC datetime。"""
    for attr in ("published_parsed", "updated_parsed"):
        tp = getattr(entry, attr, None)
        if tp:
            return datetime.fromtimestamp(mktime(tp), tz=timezone.utc)
    return None


def _fetch_feed(feed_url: str, source: str, since: datetime) -> list[RawArticle]:
    """同步解析单个 RSS 源，返回 since 之后的文章。"""
    feed = feedparser.parse(feed_url)

    if feed.bozo and not feed.entries:
        logger.warning("RSS 解析失败 [%s]: %s", source, feed.bozo_exception)
        return []

    articles: list[RawArticle] = []
    for entry in feed.entries:
        title = entry.get("title", "").strip()
        link = entry.get("link", "").strip()
        if not title or not link:
            continue

        published_at = _parse_published(entry)
        if published_at is None:
            # 无法判断时间的文章，视为新文章保留
            published_at = datetime.now(timezone.utc)

        if published_at >= since:
            articles.append(
                RawArticle(
                    title=title,
                    url=link,
                    source=source,
                    published_at=published_at,
                )
            )

    logger.info("从 %s 获取 %d 篇文章", source, len(articles))
    return articles


async def crawl_feeds(hours: int = 24) -> list[RawArticle]:
    """爬取所有 RSS 源，返回最近 hours 小时内的文章列表。

    每个源独立处理，单个源失败不影响其他源。
    """
    since = datetime.now(timezone.utc) - timedelta(hours=hours)
    all_articles: list[RawArticle] = []
    loop = asyncio.get_event_loop()

    for feed_cfg in RSS_FEEDS:
        try:
            articles = await loop.run_in_executor(
                None, _fetch_feed, feed_cfg["url"], feed_cfg["source"], since
            )
            all_articles.extend(articles)
        except Exception:
            logger.exception("爬取失败 [%s]，已跳过", feed_cfg["source"])

    # 按发布时间降序排列
    all_articles.sort(key=lambda a: a.published_at, reverse=True)
    logger.info("本次爬取共获取 %d 篇文章", len(all_articles))
    return all_articles


# 直接运行时用于快速测试
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    async def _main():
        articles = await crawl_feeds()
        for i, a in enumerate(articles, 1):
            print(f"{i}. [{a.source}] {a.title}")
            print(f"   {a.url}")
            print(f"   {a.published_at.strftime('%Y-%m-%d %H:%M UTC')}")
            print()
        print(f"共 {len(articles)} 篇")

    asyncio.run(_main())
