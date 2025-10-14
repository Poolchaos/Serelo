"""Linking utilities for automatic link insertion."""
from app.core.linking.link_processor import (
    process_link_opportunities,
    extract_link_opportunities,
    match_link_library,
    enforce_density_limits,
    insert_links_into_content,
)

__all__ = [
    "process_link_opportunities",
    "extract_link_opportunities",
    "match_link_library",
    "enforce_density_limits",
    "insert_links_into_content",
]
