"""
Polymarket Gamma API integration.
Provides functions to fetch event and market data from Gamma API.
"""
import requests
from typing import Optional, Dict, Any, List


def fetch_event_by_slug(base_url: str, slug: str) -> Dict[str, Any]:
    """
    Fetch event data by slug from Gamma API.

    Args:
        base_url: Gamma API base URL
        slug: Event slug identifier

    Returns:
        Event data dictionary
    """
    url = f"{base_url}/events/{slug}"
    response = requests.get(url)
    response.raise_for_status()
    return response.json()


def fetch_market_by_slug(base_url: str, slug: str) -> Dict[str, Any]:
    """
    Fetch market data by slug from Gamma API.

    Args:
        base_url: Gamma API base URL
        slug: Market slug identifier

    Returns:
        Market data dictionary
    """
    url = f"{base_url}/markets/{slug}"
    response = requests.get(url)
    response.raise_for_status()
    return response.json()


def fetch_market_by_condition_or_tokens(
    base_url: str,
    condition_id: Optional[str] = None,
    token_ids: Optional[List[str]] = None
) -> Optional[Dict[str, Any]]:
    """
    Fetch market data by conditionId or tokenIds.

    Args:
        base_url: Gamma API base URL
        condition_id: Condition ID to search for
        token_ids: List of token IDs to search for

    Returns:
        Market data dictionary or None if not found
    """
    # Fetch all markets (this is a simplified approach)
    # In production, you'd want pagination or more specific queries
    url = f"{base_url}/markets"
    response = requests.get(url)
    response.raise_for_status()
    markets = response.json()

    # Search for matching market
    for market in markets:
        if condition_id and market.get('conditionId') == condition_id:
            return market
        if token_ids:
            market_tokens = market.get('clobTokenIds', [])
            if any(tid in market_tokens for tid in token_ids):
                return market

    return None


def get_market_condition_info(market_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract condition-related information from market data.

    Args:
        market_data: Market data from Gamma API

    Returns:
        Dictionary with conditionId, questionId, tokens, etc.
    """
    return {
        'conditionId': market_data.get('conditionId'),
        'questionId': market_data.get('questionId'),
        'clobTokenIds': market_data.get('clobTokenIds', []),
        'tokens': market_data.get('tokens', []),
        'question': market_data.get('question'),
        'description': market_data.get('description'),
    }
