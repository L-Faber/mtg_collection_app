from __future__ import annotations

from typing import Any

from flask import Blueprint, jsonify, request

from ..models import Card

cards_bp = Blueprint("cards_api", __name__)


def _serialize_card(card: Card) -> dict[str, Any]:
    return {
        "id": card.id,
        "name": card.name,
        "set_code": card.set_code,
        "collector_number": card.collector_number,
        "language": card.language,
        "quantity": card.quantity,
        "is_foil": card.is_foil,
        "image_small": card.image_small,
        "image_large": card.image_large,
        "price_eur": card.price_eur,
        "price_usd": card.price_usd,
        "price_mkm": card.price_mkm,
        "last_price": card.last_price,
        "last_updated": card.last_updated.isoformat() if card.last_updated else None,
        "notes": card.notes,
    }


@cards_bp.get("/")
def list_cards():
    query = Card.query

    name = request.args.get("name")
    if name:
        query = query.filter(Card.name.ilike(f"%{name}%"))

    set_code = request.args.get("set")
    if set_code:
        query = query.filter(Card.set_code == set_code.lower())

    language = request.args.get("language")
    if language:
        query = query.filter(Card.language == language)

    foil = request.args.get("foil")
    if foil in {"true", "false"}:
        query = query.filter(Card.is_foil == (foil == "true"))

    sort = request.args.get("sort", "name")
    direction = request.args.get("direction", "asc")

    sort_field = {
        "name": Card.name,
        "set": Card.set_code,
        "price": Card.last_price,
        "updated": Card.last_updated,
        "quantity": Card.quantity,
    }.get(sort, Card.name)

    if direction == "desc":
        sort_field = sort_field.desc()

    cards = query.order_by(sort_field).all()
    return jsonify([_serialize_card(card) for card in cards])


@cards_bp.get("/<int:card_id>")
def get_card(card_id: int):
    card = Card.query.get_or_404(card_id)
    return jsonify(_serialize_card(card))
