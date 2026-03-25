from __future__ import annotations

from typing import Any

from flask import Blueprint, jsonify

from ..models import PriceHistory

prices_bp = Blueprint("prices_api", __name__)


def _serialize_history(entry: PriceHistory) -> dict[str, Any]:
    return {
        "id": entry.id,
        "card_id": entry.card_id,
        "old_price": entry.old_price,
        "new_price": entry.new_price,
        "quantity": entry.quantity,
        "changed_at": entry.changed_at.isoformat(),
    }


@prices_bp.get("/")
def list_price_changes():
    history = PriceHistory.query.order_by(PriceHistory.changed_at.desc()).all()
    return jsonify([_serialize_history(entry) for entry in history])


@prices_bp.get("/<int:entry_id>")
def get_price_entry(entry_id: int):
    entry = PriceHistory.query.get_or_404(entry_id)
    return jsonify(_serialize_history(entry))
