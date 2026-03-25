from __future__ import annotations

from datetime import datetime

from flask_sqlalchemy import SQLAlchemy


db = SQLAlchemy()


class Card(db.Model):
    """
    Model representing a Magic: The Gathering card in the collection.
    
    Each card is uniquely identified by name, set_code, collector_number,
    language, and foil status combination.
    """
    __tablename__ = "cards"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    set_code = db.Column(db.String(50), nullable=False)
    collector_number = db.Column(db.String(50), nullable=False)
    language = db.Column(db.String(50), nullable=False, default="en")
    quantity = db.Column(db.Integer, nullable=False, default=1)
    is_foil = db.Column(db.Boolean, nullable=False, default=False)
    scryfall_id = db.Column(db.String(100), nullable=True)
    image_small = db.Column(db.String(500))
    image_large = db.Column(db.String(500))
    price_eur = db.Column(db.Float)
    price_usd = db.Column(db.Float)
    price_mkm = db.Column(db.Float)
    last_price = db.Column(db.Float)
    last_updated = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    notes = db.Column(db.Text)

    # Unique constraint to prevent duplicate cards
    __table_args__ = (
        db.UniqueConstraint("name", "set_code", "collector_number", "language", "is_foil", name="uix_card_identity"),
    )

    # Relationship to price history
    price_history = db.relationship("PriceHistory", back_populates="card", cascade="all, delete-orphan")


class PriceHistory(db.Model):
    """
    Model tracking price changes for cards over time.
    
    Each entry represents a price change event for a specific card
    at a specific point in time.
    """
    __tablename__ = "price_history"

    id = db.Column(db.Integer, primary_key=True)
    card_id = db.Column(db.Integer, db.ForeignKey("cards.id"), nullable=False)
    old_price = db.Column(db.Float)
    new_price = db.Column(db.Float)
    changed_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    quantity = db.Column(db.Integer, nullable=False, default=1)

    # Relationship back to the card
    card = db.relationship("Card", back_populates="price_history")
