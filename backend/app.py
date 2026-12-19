"""Stockroom API - tier 2 of the three-tier demo (Flask + PostgreSQL)."""
import os
import time
from datetime import datetime, timezone

from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from prometheus_flask_exporter import PrometheusMetrics
from sqlalchemy import func, text
from sqlalchemy.exc import IntegrityError

db = SQLAlchemy()
LOW_STOCK_LIMIT = 5


class Item(db.Model):
    __tablename__ = "items"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    sku = db.Column(db.String(40), nullable=False, unique=True)
    quantity = db.Column(db.Integer, nullable=False, default=0)
    price = db.Column(db.Float, nullable=False, default=0.0)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {"id": self.id, "name": self.name, "sku": self.sku, "quantity": self.quantity,
                "price": self.price, "low_stock": self.quantity < LOW_STOCK_LIMIT}


def validate(data, partial=False):
    """Return (clean_dict, error_message)."""
    if not isinstance(data, dict):
        return None, "JSON body required"
    clean = {}
    if "name" in data or not partial:
        name = str(data.get("name", "")).strip()
        if not name or len(name) > 80:
            return None, "name is required (max 80 characters)"
        clean["name"] = name
    if "sku" in data or not partial:
        sku = str(data.get("sku", "")).strip().upper()
        if not sku or len(sku) > 40:
            return None, "sku is required (max 40 characters)"
        clean["sku"] = sku
    if "quantity" in data or not partial:
        q = data.get("quantity", 0)
        if isinstance(q, bool) or not isinstance(q, int) or q < 0:
            return None, "quantity must be a whole number, 0 or more"
        clean["quantity"] = q
    if "price" in data or not partial:
        p = data.get("price", 0)
        if isinstance(p, bool) or not isinstance(p, (int, float)) or p < 0:
            return None, "price must be a number, 0 or more"
        clean["price"] = float(p)
    return clean, None


def create_app(database_url=None):
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = database_url or os.environ.get("DATABASE_URL", "sqlite:///stockroom.db")
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    db.init_app(app)

    metrics = PrometheusMetrics(app, path="/metrics")
    metrics.info("stockroom_app_info", "Stockroom API", version=os.environ.get("APP_VERSION", "dev"))

    # The database container may still be starting: retry for about a minute.
    with app.app_context():
        for attempt in range(30):
            try:
                db.create_all()
                break
            except Exception as exc:          # several replicas can race to create the table; just retry
                app.logger.warning("database not ready (%s), retry %s", exc.__class__.__name__, attempt + 1)
                db.session.rollback()
                time.sleep(2)

    @app.get("/healthz")
    def healthz():
        try:
            db.session.execute(text("SELECT 1"))
            return jsonify(status="ok"), 200
        except Exception:
            return jsonify(status="database unavailable"), 503

    @app.get("/api/items")
    def list_items():
        return jsonify([i.to_dict() for i in Item.query.order_by(Item.id).all()])

    @app.post("/api/items")
    def create_item():
        clean, err = validate(request.get_json(silent=True))
        if err:
            return jsonify(error=err), 400
        item = Item(**clean)
        db.session.add(item)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return jsonify(error="that SKU already exists"), 409
        return jsonify(item.to_dict()), 201

    @app.get("/api/items/<int:item_id>")
    def get_item(item_id):
        return jsonify(db.get_or_404(Item, item_id).to_dict())

    @app.put("/api/items/<int:item_id>")
    def update_item(item_id):
        item = db.get_or_404(Item, item_id)
        clean, err = validate(request.get_json(silent=True), partial=True)
        if err:
            return jsonify(error=err), 400
        for k, v in clean.items():
            setattr(item, k, v)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return jsonify(error="that SKU already exists"), 409
        return jsonify(item.to_dict())

    @app.delete("/api/items/<int:item_id>")
    def delete_item(item_id):
        item = db.get_or_404(Item, item_id)
        db.session.delete(item)
        db.session.commit()
        return "", 204

    @app.get("/api/stats")
    def stats():
        count, units, value = db.session.query(
            func.count(Item.id), func.coalesce(func.sum(Item.quantity), 0),
            func.coalesce(func.sum(Item.quantity * Item.price), 0)).one()
        low = Item.query.filter(Item.quantity < LOW_STOCK_LIMIT).count()
        return jsonify(items=count, units=int(units), value=round(float(value), 2), low_stock=low)

    @app.errorhandler(404)
    def not_found(_e):
        return jsonify(error="not found"), 404

    return app


app = create_app() if os.environ.get("DATABASE_URL") else None   # gunicorn: `app:app`
