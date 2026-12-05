"""External tools available to agents.Yahan tools banay jaty hn or TOOLS list ke zariya agents ko share kiya jaty hn"""

from langchain_tavily import TavilySearch

search_tool = TavilySearch(max_results=5)
TOOLS = [search_tool]
