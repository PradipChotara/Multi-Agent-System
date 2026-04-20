from __future__ import annotations

import json
from typing import Any
from urllib.parse import quote_plus, urlencode
from urllib.request import Request, urlopen

from tools.base import BaseTool, SearchProvider
from tools.cache.tool_cache import ToolCache


class DuckDuckGoSearchProvider(SearchProvider):
	name = "duckduckgo"

	def __init__(self) -> None:
		try:
			from duckduckgo_search import DDGS  # pylint: disable=import-outside-toplevel
		except Exception as exc:  # pylint: disable=broad-except
			raise RuntimeError("duckduckgo-search package is not available") from exc
		self._ddgs = DDGS

	def search(self, query: str, max_results: int = 5) -> list[dict[str, str]]:
		rows: list[dict[str, Any]] = []
		last_error: Exception | None = None
		# 'lite' is generally less likely to be rate-limited in constrained environments.
		for backend in ["lite", "html", "api"]:
			try:
				with self._ddgs() as ddgs:
					for row in ddgs.text(query, max_results=max_results, backend=backend):
						rows.append(row)
				if rows:
					break
			except Exception as exc:  # pylint: disable=broad-except
				last_error = exc
				rows = []

		if not rows:
			if last_error is not None:
				raise last_error
			raise RuntimeError("DuckDuckGo returned no results")

		results: list[dict[str, str]] = []
		for row in rows:
			url = str(row.get("href") or row.get("url") or "")
			title = str(row.get("title") or "Untitled")
			snippet = str(row.get("body") or row.get("snippet") or "")
			if url:
				results.append({"url": url, "title": title, "snippet": snippet})
		return results


class FallbackSearchProvider(SearchProvider):
	name = "fallback"

	def search(self, query: str, max_results: int = 5) -> list[dict[str, str]]:
		safe_query = quote_plus(query)
		results: list[dict[str, str]] = [
			{
				"url": f"https://duckduckgo.com/?q={safe_query}",
				"title": f"DuckDuckGo results for {query}",
				"snippet": "Direct search results page used as resilient fallback source.",
			}
		]
		if max_results > 1:
			results.append(
				{
					"url": f"https://duckduckgo.com/html/?q={safe_query}",
					"title": f"DuckDuckGo HTML results for {query}",
					"snippet": "HTML endpoint fallback for environments with strict network limits.",
				}
			)
		return results


class DuckDuckGoInstantAnswerProvider(SearchProvider):
	name = "duckduckgo_instant"

	def search(self, query: str, max_results: int = 5) -> list[dict[str, str]]:
		params = urlencode(
			{
				"q": query,
				"format": "json",
				"no_html": "1",
				"skip_disambig": "1",
			}
		)
		url = f"https://api.duckduckgo.com/?{params}"
		req = Request(url=url, headers={"User-Agent": "Mozilla/5.0"})

		with urlopen(req, timeout=12) as resp:
			payload = json.loads(resp.read().decode("utf-8"))

		results: list[dict[str, str]] = []
		abstract_url = str(payload.get("AbstractURL", "")).strip()
		abstract_text = str(payload.get("AbstractText", "")).strip()
		heading = str(payload.get("Heading", "")).strip()
		if abstract_url:
			results.append(
				{
					"url": abstract_url,
					"title": heading or query,
					"snippet": abstract_text,
				}
			)

		def _extract_related(items: list[dict[str, Any]]) -> None:
			for item in items:
				if len(results) >= max_results:
					return
				if "Topics" in item and isinstance(item["Topics"], list):
					_extract_related(item["Topics"])
					continue
				item_url = str(item.get("FirstURL", "")).strip()
				item_text = str(item.get("Text", "")).strip()
				if item_url:
					results.append(
						{
							"url": item_url,
							"title": item_text.split(" - ")[0] if item_text else query,
							"snippet": item_text,
						}
					)

		related = payload.get("RelatedTopics", [])
		if isinstance(related, list):
			_extract_related(related)

		return results[:max_results]


class WebSearchTool(BaseTool):
	name = "web_search"

	def __init__(
		self,
		provider: SearchProvider | None = None,
		secondary_provider: SearchProvider | None = None,
		fallback_provider: SearchProvider | None = None,
		cache: ToolCache | None = None,
	) -> None:
		self.secondary_provider = secondary_provider or DuckDuckGoInstantAnswerProvider()
		self.fallback_provider = fallback_provider or FallbackSearchProvider()
		self.cache = cache or ToolCache(ttl_seconds=600)
		if provider is not None:
			self.provider = provider
		else:
			try:
				self.provider = DuckDuckGoSearchProvider()
			except Exception:  # pylint: disable=broad-except
				self.provider = self.fallback_provider

	def run(self, query: str, max_results: int = 3) -> list[dict[str, str]]:
		cache_key = f"{self.provider.name}:{query}:{max_results}"
		cached = self.cache.get(cache_key)
		if cached is not None:
			return cached

		try:
			results = self.provider.search(query=query, max_results=max_results)
			if not results:
				raise RuntimeError("No search results returned")
			self.cache.set(cache_key, results)
			return results
		except Exception:  # pylint: disable=broad-except
			pass

		secondary_cache_key = f"{self.secondary_provider.name}:{query}:{max_results}"
		secondary_cached = self.cache.get(secondary_cache_key)
		if secondary_cached is not None:
			return secondary_cached

		try:
			results = self.secondary_provider.search(query=query, max_results=max_results)
			if results:
				self.cache.set(secondary_cache_key, results)
				return results
		except Exception:  # pylint: disable=broad-except
			pass

		results = self.fallback_provider.search(query=query, max_results=max_results)
		fallback_cache_key = f"{self.fallback_provider.name}:{query}:{max_results}"
		self.cache.set(fallback_cache_key, results)
		return results

