# tools
from .default_tool import calculator, discount_calculate, get_current_time, update_user_info, get_user_info
from .weather_tool import weather_query
from .smart_search_tool import smart_search_tool
from .arxiv_academic_search_tool import arxiv_academic_search
from .web_crawling_tool import web_crawling

__all__ = [
    "calculator",
    "discount_calculate",
    "get_current_time",
    "weather_query",
    "update_user_info",
    "get_user_info",
    "smart_search_tool",
    "arxiv_academic_search",
    "web_crawling"
]
