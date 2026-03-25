from __future__ import annotations

from collections import OrderedDict
from datetime import datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for, current_app

from ..models import Card, PriceHistory
from ..services.file_watcher import FileWatcher
from ..services.price_updater import PriceUpdater


dashboard_bp = Blueprint("dashboard", __name__)


def _get_filters() -> dict[str, str | None]:
    """Extract and return filter parameters from request query string."""
    return {
        "name": request.args.get("name"),
        "set_code": request.args.get("set"),
        "language": request.args.get("language"),
        "foil": request.args.get("foil"),
        "sort": request.args.get("sort", "name"),
        "direction": request.args.get("direction", "asc"),
    }


def _apply_filters(query, filters: dict[str, str | None]):
    """Apply filters to the card query and return the filtered query."""
    if filters["name"]:
        query = query.filter(Card.name.ilike(f"%{filters['name']}%"))
    if filters["set_code"]:
        query = query.filter(Card.set_code == filters["set_code"].lower())
    if filters["language"]:
        query = query.filter(Card.language == filters["language"])
    if filters["foil"] in {"true", "false"}:
        query = query.filter(Card.is_foil == (filters["foil"] == "true"))

    # Map sort parameter to actual database field
    sort_field = {
        "name": Card.name,
        "set": Card.set_code,
        "price": Card.last_price,
        "value": Card.last_price * Card.quantity,
        "updated": Card.last_updated,
    }.get(filters["sort"], Card.name)

    if filters["direction"] == "desc":
        sort_field = sort_field.desc()

    return query.order_by(sort_field)


@dashboard_bp.route("/")
def index():
    """Main dashboard route - displays card collection with filters and statistics."""
    filters = _get_filters()
    query = _apply_filters(Card.query, filters)
    cards = query.all()

    # Calculate collection statistics
    total_value = sum((card.last_price or 0) * card.quantity for card in cards)
    unique_sets = sorted({card.set_code for card in cards})
    languages = sorted({card.language for card in cards})

    # Get recent price changes for display
    recent_changes = PriceHistory.query.order_by(PriceHistory.changed_at.desc()).limit(10).all()

    # Calculate historical timeline data (currently disabled to prevent infinite expansion)
    history_limit = current_app.config.get("HISTORY_QUERY_LIMIT", 600)
    timeline_limit = current_app.config.get("HISTORY_TIMELINE_LIMIT", 120)

    history_entries = list(
        PriceHistory.query.order_by(PriceHistory.changed_at.desc()).limit(history_limit).all()
    )
    history_entries.reverse()

    # Build daily total values from price history
    price_map: dict[int, float] = {}
    daily_totals: "OrderedDict[str, float]" = OrderedDict()

    for entry in history_entries:
        price_map[entry.card_id] = (entry.new_price or 0) * entry.quantity
        total = round(sum(price_map.values()), 2)
        day_key = entry.changed_at.strftime("%Y-%m-%d")
        daily_totals[day_key] = total

    # Add current snapshot to timeline
    snapshot_total = round(total_value, 2)
    current_day = datetime.utcnow().strftime("%Y-%m-%d")
    if current_day in daily_totals:
        daily_totals.pop(current_day)
    daily_totals[current_day] = snapshot_total

    # Timeline disabled to prevent UI expansion issues
    timeline = []

    return render_template(
        "dashboard.html",
        cards=cards,
        filters=filters,
        total_value=total_value,
        unique_sets=unique_sets,
        languages=languages,
        recent_changes=recent_changes,
        history_timeline=timeline,
    )


@dashboard_bp.route("/refresh-prices", methods=["POST"])
def refresh_prices():
    """Update prices for all cards in the collection."""
    updater = PriceUpdater()
    updated = updater.refresh_all()
    flash(f"Aggiornati i prezzi di {updated} carte", "success")
    return redirect(url_for("dashboard.index"))


@dashboard_bp.route("/import-now", methods=["POST"])
def import_now():
    """Manually trigger CSV import from configured directory."""
    watcher = FileWatcher(
        csv_dir=current_app.config["DELVERLENS_CSV_DIR"],
        imported_subdir=current_app.config["IMPORTED_SUBDIR"],
        interval=current_app.config["FILE_WATCH_INTERVAL"],
    )
    watcher.scan_and_process()
    flash("Importazione completata", "success")
    return redirect(url_for("dashboard.index"))
