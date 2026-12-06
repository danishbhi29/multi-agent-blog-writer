"""External tools available to agents.Yahan tools banay jaty hn or TOOLS list ke zariya agents ko share kiya jaty hn"""

from langchain_tavily import TavilySearch

from app.config import TAVILY_MAX_RESULTS, TAVILY_SEARCH_DEPTH

search_tool = TavilySearch(
    max_results=TAVILY_MAX_RESULTS,
    search_depth=TAVILY_SEARCH_DEPTH,
)
TOOLS = [search_tool]
