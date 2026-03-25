from __future__ import annotations

import logging
from datetime import datetime, timezone

from flask import current_app

from ..models import Card, PriceHistory, db
from .scryfall_client import ScryfallClient


class PriceUpdater:
    def __init__(self) -> None:
        self.client = ScryfallClient()

    def refresh_all(self) -> int:
        updated = 0
        for card in Card.query.all():
            if not card.scryfall_id:
                logging.debug("Card %s missing Scryfall ID, skipping refresh", card.name)
                continue

            data = self.client.refresh_by_id(card.scryfall_id)
            if not data:
                logging.warning("Scryfall data missing for card %s", card.name)
                continue

            old_price = card.last_price
            card.image_small = data.image_small or card.image_small
            card.image_large = data.image_large or card.image_large
            card.price_eur = data.price_eur
            card.price_usd = data.price_usd
            card.price_mkm = data.price_mkm

            new_price = card.price_mkm or card.price_eur or card.price_usd
            if new_price is not None:
                card.last_price = new_price

            if old_price is not None and new_price is not None and old_price != new_price:
                threshold = current_app.config.get("PRICE_HISTORY_THRESHOLD", 0)
                if threshold <= 0 or abs(new_price - old_price) >= threshold:
                    db.session.add(
                        PriceHistory(
                            card=card,
                            old_price=old_price,
                            new_price=new_price,
                            quantity=card.quantity,
                        )
                    )

            card.last_updated = datetime.now(timezone.utc)
            updated += 1

        db.session.commit()
        return updated
