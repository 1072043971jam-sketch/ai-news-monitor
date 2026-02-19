"""飞书 Webhook 推送模块。"""

import json
import logging
from datetime import datetime
from urllib import request

logger = logging.getLogger(__name__)

FEISHU_WEBHOOK = "https://open.feishu.cn/open-apis/bot/v2/hook/403e6dd7-bde5-4e8d-9449-5f96294fd6a8"


def push_text(text: str) -> bool:
    """POST 纯文本消息到飞书 webhook。"""
    payload = json.dumps({"msg_type": "text", "content": {"text": text}}).encode("utf-8")
    req = request.Request(
        FEISHU_WEBHOOK,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=10) as resp:
            result = json.loads(resp.read().decode("utf-8"))
            if result.get("code", 0) != 0:
                logger.warning("飞书推送失败: %s", result)
                return False
            return True
    except Exception:
        logger.exception("飞书 push_text 请求异常")
        return False


def push_digest(articles: list[dict]) -> bool:
    """格式化摘要并推送到飞书（最多推前5篇）。"""
    now = datetime.now().strftime("%H:%M")
    lines = [f"🤖 AI 新闻摘要 - {now}"]

    for article in articles[:5]:
        score = article.get("importance_score", 5)
        category = article.get("category", "research")
        title = article.get("title_zh") or article.get("title", "")
        summary = article.get("summary", "")
        url = article.get("url", "")
        lines.append(
            f"\n🔥{score}分 [{category}] {title}\n{summary}\n{url}"
        )

    text = "\n".join(lines)
    return push_text(text)
