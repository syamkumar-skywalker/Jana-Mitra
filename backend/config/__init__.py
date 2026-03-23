"""
Jana Mitra — Configuration Package
Exports settings, government source registries, and helper functions.
"""

from config.settings import settings
from config.govt_sources import (
    # Source dictionaries
    MASTER_PORTALS,
    CENTRAL_CITIZEN_SOURCES,
    KERALA_CITIZEN_SOURCES,
    CENTRAL_SME_SOURCES,
    KERALA_SME_SOURCES,
    INDUSTRIAL_EXPORT_SOURCES,
    LEGAL_SOURCES,
    MINISTRY_DIRECTORY,
    DISCOVERY_PRIORITY_SOURCES,
    ALL_SOURCES,
    DAILY_DISCOVERY_URLS,
    WEEKLY_DISCOVERY_URLS,
    KERALA_FALLBACK_URLS,
    # Helper functions
    get_all_sources,
    get_sources_by_category,
    get_sources_by_keyword,
    get_source_by_key,
    get_ministry_url,
    get_all_ministry_urls,
)

__all__ = [
    "settings",
    "MASTER_PORTALS",
    "CENTRAL_CITIZEN_SOURCES",
    "KERALA_CITIZEN_SOURCES",
    "CENTRAL_SME_SOURCES",
    "KERALA_SME_SOURCES",
    "INDUSTRIAL_EXPORT_SOURCES",
    "LEGAL_SOURCES",
    "MINISTRY_DIRECTORY",
    "DISCOVERY_PRIORITY_SOURCES",
    "ALL_SOURCES",
    "DAILY_DISCOVERY_URLS",
    "WEEKLY_DISCOVERY_URLS",
    "KERALA_FALLBACK_URLS",
    "get_all_sources",
    "get_sources_by_category",
    "get_sources_by_keyword",
    "get_source_by_key",
    "get_ministry_url",
    "get_all_ministry_urls",
]
