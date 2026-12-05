import httpx
from bs4 import BeautifulSoup
from duckduckgo_search import DDGS


def quick_web_search(query: str, max_results: int = 4) -> str:
    results = []
    with DDGS() as ddgs:
        for r in ddgs.text(query, max_results=max_results):
            results.append(f"- {r.get('title')}: {r.get('body')} ({r.get('href')})")
    if not results:
        return "No search results found."
    return "\n".join(results)


def fetch_page_summary_text(url: str, max_chars: int = 2500) -> str:
    try:
        resp = httpx.get(url, timeout=6.0, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0"})
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        text = " ".join(soup.get_text(separator=" ").split())
        return text[:max_chars]
    except Exception as exc:
        return f"Could not fetch {url}: {exc}"
