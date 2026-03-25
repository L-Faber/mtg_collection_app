from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
from flask import current_app
from sqlalchemy.exc import IntegrityError

from ..models import Card, PriceHistory, db
from .scryfall_client import ScryfallCardData, ScryfallClient


@dataclass
class CSVImportResult:
    """Result of CSV import operation with statistics."""
    total_rows: int
    created: int
    updated: int
    errors: int


class CSVImporter:
    """Handles importing card data from CSV files using Scryfall API."""
    
    REQUIRED_COLUMNS = {
        "Quantity",
        "Language", 
        "Condition",
        "Foil",
        "Scryfall ID",
    }

    def __init__(self) -> None:
        self.scryfall_client = ScryfallClient()

    def import_file(self, csv_path: Path) -> CSVImportResult:
        """
        Import cards from CSV file.
        
        Args:
            csv_path: Path to the CSV file to import
            
        Returns:
            CSVImportResult with statistics about the import operation
            
        Raises:
            ValueError: If CSV is missing required columns
        """
        df = pd.read_csv(csv_path)
        missing = self.REQUIRED_COLUMNS - set(df.columns)
        if missing:
            raise ValueError(f"CSV file missing required columns: {', '.join(sorted(missing))}")

        total_rows = len(df)
        created = updated = errors = 0

        for _, row in df.iterrows():
            try:
                success = self._upsert_card(row)
                if success == "created":
                    created += 1
                elif success == "updated":
                    updated += 1
            except Exception:
                logging.exception("Failed to process row: %s", row.to_dict())
                errors += 1
                db.session.rollback()

        db.session.commit()
        return CSVImportResult(total_rows=total_rows, created=created, updated=updated, errors=errors)

    def _upsert_card(self, row: pd.Series) -> str | None:
        """
        Create or update a card from CSV row data.
        
        Args:
            row: Pandas Series containing card data from CSV
            
        Returns:
            "created" if new card was added
            "updated" if existing card was modified
            None if no changes were made
            
        Raises:
            ValueError: If Scryfall ID is missing or invalid
        """
        scryfall_id = self._get_string_value(row, "Scryfall ID")
        if not scryfall_id:
            raise ValueError("Row missing Scryfall ID")

        # Extract and validate CSV data
        quantity = self._get_int_value(row, "Quantity", 0)
        language = self._get_string_value(row, "Language") or current_app.config.get("DEFAULT_LANGUAGE", "en")
        condition = self._get_string_value(row, "Condition", "NM").upper()
        foil_value = self._get_string_value(row, "Foil", "").lower()
        is_foil = foil_value in {"si", "yes", "true", "foil", "1"}

        # Fetch card data from Scryfall API
        card_data = self.scryfall_client.get_card_by_id(scryfall_id)
        if not card_data:
            raise ValueError(f"Scryfall ID {scryfall_id} not found or invalid")

        name = card_data.name
        set_code = card_data.set_code
        collector_number = card_data.collector_number

        # Use no_autoflush to prevent UNIQUE constraint violations during upsert
        with db.session.no_autoflush:
            card = Card.query.filter_by(
                name=name,
                set_code=set_code,
                collector_number=collector_number,
                language=language,
                is_foil=is_foil,
            ).one_or_none()

        if card is None:
            # Create new card
            card = Card(
                name=name,
                set_code=set_code,
                collector_number=collector_number,
                language=language,
                is_foil=is_foil,
            )
            db.session.add(card)
            state = "created"
        else:
            # Update existing card
            state = "updated"

        # Update card properties
        card.quantity = quantity
        card.last_updated = datetime.now(timezone.utc)
        card.notes = row.get("Notes") if isinstance(row.get("Notes"), str) else card.notes

        # Apply pricing data from Scryfall
        if card_data:
            self._apply_pricing(card, card_data)

        return state

    def _apply_pricing(self, card: Card, card_data: ScryfallCardData) -> None:
        """
        Apply pricing data from Scryfall to card and create price history if changed.
        
        Args:
            card: Card model instance to update
            card_data: Scryfall card data with pricing information
        """
        old_price = card.last_price

        # Update card with Scryfall data
        card.scryfall_id = card_data.scryfall_id
        card.image_small = card_data.image_small or card.image_small
        card.image_large = card_data.image_large or card.image_large
        card.price_eur = card_data.price_eur
        card.price_usd = card_data.price_usd
        card.price_mkm = card_data.price_mkm

        # Determine best price to use (MKM > EUR > USD priority)
        new_price = card.price_mkm or card.price_eur or card.price_usd
        if new_price is not None:
            card.last_price = new_price

        # Create price history entry if price changed significantly
        if old_price is not None and new_price is not None and old_price != new_price:
            threshold = current_app.config.get("PRICE_HISTORY_THRESHOLD", 0)
            if threshold <= 0 or abs(new_price - old_price) >= threshold:
                history = PriceHistory(
                    card=card,
                    old_price=old_price,
                    new_price=new_price,
                    quantity=card.quantity,
                )
                db.session.add(history)

    @staticmethod
    def _get_string_value(row: pd.Series, key: str, default: str = "") -> str:
        """
        Safely extract string value from pandas Series, handling NaN values.
        
        Args:
            row: Pandas Series containing CSV row data
            key: Column name to extract
            default: Default value if column is missing or NaN
            
        Returns:
            Cleaned string value or default
        """
        value = row.get(key, default)
        if pd.isna(value):
            return default
        return str(value).strip()

    @staticmethod
    def _get_int_value(row: pd.Series, key: str, default: int = 0) -> int:
        """
        Safely extract integer value from pandas Series, handling NaN and conversion errors.
        
        Args:
            row: Pandas Series containing CSV row data
            key: Column name to extract
            default: Default value if column is missing or invalid
            
        Returns:
            Integer value or default
        """
        value = row.get(key, default)
        if pd.isna(value):
            return default
        try:
            return int(value)
        except (ValueError, TypeError):
            return default
