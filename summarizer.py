import json
import os

from anthropic import Anthropic

client = Anthropic(
    api_key=os.getenv("ANTHROPIC_API_KEY"),
    base_url="https://api.ccodezh.com",
)

MODEL = "claude-sonnet-4-5-20250929"

_SYSTEM = (
    "你是一个 AI 新闻分析助手。给定一批新闻条目，对每篇输出：\n"
    "- summary：中文摘要，50字以内\n"
    "- importance_score：重要性评分 1-10（10最重要）\n"
    "- category：research / product / industry / policy 之一\n\n"
    "以 JSON 数组返回，顺序与输入一致，格式：\n"
    '[{"summary":"...","importance_score":8,"category":"research"}, ...]'
)


def summarize_articles(articles: list[dict]) -> list[dict]:
    results = []
    for i in range(0, len(articles), 10):
        batch = articles[i : i + 10]
        batch_results = _process_batch(batch)
        results.extend(batch_results)
    return results


def _process_batch(batch: list[dict]) -> list[dict]:
    items_text = "\n\n".join(
        f"[{idx}] 标题: {a.get('title', '')}\n内容: {a.get('raw_content', '')[:500]}"
        for idx, a in enumerate(batch)
    )

    try:
        response = client.messages.create(
            model=MODEL,
            max_tokens=2048,
            system=_SYSTEM,
            messages=[{"role": "user", "content": items_text}],
        )
        text = response.content[0].text.strip()
        # Strip markdown code fences if present
        if text.startswith("```"):
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
        parsed = json.loads(text)
    except Exception:
        parsed = []

    output = []
    for idx, article in enumerate(batch):
        base = dict(article)
        if idx < len(parsed) and isinstance(parsed[idx], dict):
            meta = parsed[idx]
            base["summary"] = meta.get("summary", article.get("title", ""))
            base["importance_score"] = int(meta.get("importance_score", 5))
            base["category"] = meta.get("category", "research")
        else:
            base["summary"] = article.get("title", "")
            base["importance_score"] = 5
            base["category"] = "research"
        output.append(base)
    return output
