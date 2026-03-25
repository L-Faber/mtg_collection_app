from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Any

import requests
from flask import current_app


@dataclass
class ScryfallCardData:
    """Data class representing card information from Scryfall API."""
    scryfall_id: str
    name: str
    set_code: str
    collector_number: str
    image_small: str | None
    image_large: str | None
    price_eur: float | None
    price_usd: float | None
    price_mkm: float | None


class ScryfallClient:
    """Client for interacting with Scryfall API with rate limiting and error handling."""
    
    def __init__(self, base_url: str | None = None, delay: float | None = None) -> None:
        """
        Initialize Scryfall client.
        
        Args:
            base_url: Custom Scryfall API base URL
            delay: Delay between requests in seconds (rate limiting)
        """
        self.base_url = base_url or current_app.config.get("SCRYFALL_API_BASE", "https://api.scryfall.com")
        self.delay = delay if delay is not None else current_app.config.get("SCRYFALL_RATE_LIMIT_DELAY", 0.12)
        self.session = requests.Session()

    def get_card(self, name: str, set_code: str | None = None, collector_number: str | None = None) -> ScryfallCardData | None:
        """
        Get card information by name, optionally filtered by set and collector number.
        
        Args:
            name: Card name to search for
            set_code: Optional set code to filter results
            collector_number: Optional collector number to filter results
            
        Returns:
            ScryfallCardData if found, None otherwise
        """
        params: dict[str, Any]
        url = f"{self.base_url}/cards/named"
        if set_code and collector_number:
            params = {"set": set_code, "collector_number": collector_number, "exact": name}
        else:
            params = {"exact": name}

        logging.debug("Querying Scryfall: %s params=%s", url, params)
        response = self._request("GET", url, params=params)
        if not response:
            return None

        data = response.json()
        return self._parse_card_data(data)

    def get_card_by_id(self, scryfall_id: str) -> ScryfallCardData | None:
        """
        Get card information by Scryfall ID.
        
        Args:
            scryfall_id: Unique Scryfall card identifier
            
        Returns:
            ScryfallCardData if found, None otherwise
        """
        url = f"{self.base_url}/cards/{scryfall_id}"
        logging.debug("Fetching Scryfall card by ID: %s", scryfall_id)
        response = self._request("GET", url)
        if not response:
            return None
        return self._parse_card_data(response.json())

    def refresh_by_id(self, scryfall_id: str) -> ScryfallCardData | None:
        """Refresh card data by ID (alias for get_card_by_id)."""
        return self.get_card_by_id(scryfall_id)

    def _request(self, method: str, url: str, **kwargs: Any) -> requests.Response | None:
        """
        Make HTTP request to Scryfall API with error handling and rate limiting.
        
        Args:
            method: HTTP method (GET, POST, etc.)
            url: Request URL
            **kwargs: Additional arguments for requests
            
        Returns:
            Response object if successful, None on error
        """
        try:
            response = self.session.request(method, url, timeout=30, **kwargs)
            if response.status_code == 404:
                logging.warning("Scryfall returned 404 for %s", url)
                return None
            response.raise_for_status()
            time.sleep(self.delay)  # Rate limiting
            return response
        except requests.RequestException:
            logging.exception("Scryfall request failed for %s", url)
            return None

    def _parse_card_data(self, data: dict[str, Any]) -> ScryfallCardData:
        """
        Parse Scryfall API response into ScryfallCardData object.
        
        Args:
            data: Raw JSON response from Scryfall API
            
        Returns:
            Parsed ScryfallCardData object
        """
        # Extract image URIs, handling double-faced cards
        image_uris = data.get("image_uris") or {}
        if not image_uris and data.get("card_faces"):
            faces = data["card_faces"]
            if isinstance(faces, list) and faces:
                image_uris = faces[0].get("image_uris", {})

        # Extract pricing information
        prices = data.get("prices", {})
        price_eur = self._parse_price(prices.get("eur"))
        price_usd = self._parse_price(prices.get("usd"))
        mkm_price = prices.get("eur_foil") or prices.get("eur")
        price_mkm = self._parse_price(mkm_price)

        return ScryfallCardData(
            scryfall_id=data.get("id", ""),
            name=data.get("name", ""),
            set_code=data.get("set", "").lower(),
            collector_number=data.get("collector_number", ""),
            image_small=image_uris.get("small"),
            image_large=image_uris.get("large") or image_uris.get("normal"),
            price_eur=price_eur,
            price_usd=price_usd,
            price_mkm=price_mkm,
        )

    @staticmethod
    def _parse_price(value: Any) -> float | None:
        """
        Safely parse price value from API response.
        
        Args:
            value: Price value from API (could be string, number, or None)
            
        Returns:
            Parsed float price or None if invalid
        """
        try:
            return float(value) if value is not None else None
        except (ValueError, TypeError):
            return None
