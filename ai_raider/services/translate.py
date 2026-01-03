from __future__ import annotations

from dataclasses import dataclass

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential


class TranslationError(RuntimeError):
    pass


def _chunk_markdown(text: str, *, max_chars: int) -> list[str]:
    """
    Best-effort chunker that avoids splitting inside code fences.
    """
    if len(text) <= max_chars:
        return [text]

    lines = text.splitlines(keepends=True)
    chunks: list[str] = []
    buf: list[str] = []
    buf_len = 0
    in_code = False

    def flush() -> None:
        nonlocal buf, buf_len
        if not buf:
            return
        chunks.append("".join(buf).strip() + "\n")
        buf = []
        buf_len = 0

    for line in lines:
        if line.lstrip().startswith("```"):
            in_code = not in_code

        if not in_code and buf_len >= max_chars and line.strip() == "":
            flush()

        buf.append(line)
        buf_len += len(line)

        if not in_code and buf_len >= max_chars * 1.3:
            flush()

    flush()
    return [c for c in chunks if c.strip()]


@dataclass(frozen=True)
class DeepSeekClient:
    token: str
    base_url: str = "https://api.deepseek.com"
    model: str = "deepseek-chat"

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=8))
    async def translate_markdown(self, *, client: httpx.AsyncClient, markdown: str) -> str:
        url = f"{self.base_url.rstrip('/')}/v1/chat/completions"
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "你是专业翻译引擎。请将用户提供的 Markdown 内容翻译为简体中文。"
                        "要求：保留 Markdown 结构、标题层级、列表、引用、表格；"
                        "保留代码块/行内代码原样不翻译；保留链接 URL 原样；"
                        "不要添加额外说明，只输出翻译后的 Markdown。"
                    ),
                },
                {"role": "user", "content": markdown},
            ],
            "temperature": 0.2,
        }

        r = await client.post(
            url,
            json=payload,
            headers={"Authorization": f"Bearer {self.token}"},
            timeout=60,
        )
        r.raise_for_status()
        data = r.json()
        try:
            return data["choices"][0]["message"]["content"]
        except Exception as e:
            raise TranslationError(f"unexpected response: {data}") from e


async def translate_markdown_to_zh(
    *,
    client: httpx.AsyncClient,
    deepseek: DeepSeekClient,
    markdown: str,
    max_chars_per_chunk: int = 6000,
) -> str:
    chunks = _chunk_markdown(markdown, max_chars=max_chars_per_chunk)
    outputs: list[str] = []
    for c in chunks:
        out = await deepseek.translate_markdown(client=client, markdown=c)
        outputs.append(out.strip())
    return "\n\n".join(outputs).strip() + "\n"
