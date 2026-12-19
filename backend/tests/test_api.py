import pytest

GOOD = {"name": "Notebook", "sku": "nb-001", "quantity": 20, "price": 150.5}


def make(client, **over):
    return client.post("/api/items", json={**GOOD, **over})


def test_health_and_metrics(client):
    assert client.get("/healthz").get_json() == {"status": "ok"}
    r = client.get("/metrics")
    assert r.status_code == 200 and b"flask_http_request_total" in r.data


def test_create_and_list(client):
    r = make(client)
    assert r.status_code == 201
    assert r.get_json()["sku"] == "NB-001"            # SKU is upper-cased
    items = client.get("/api/items").get_json()
    assert len(items) == 1 and items[0]["name"] == "Notebook"


@pytest.mark.parametrize("bad", [
    {"name": ""}, {"name": "x" * 81}, {"sku": ""}, {"quantity": -1}, {"quantity": 2.5},
    {"quantity": "ten"}, {"price": -0.01}, {"price": "free"}, {"quantity": True},
])
def test_validation_rejects_bad_input(client, bad):
    r = make(client, **bad)
    assert r.status_code == 400 and "error" in r.get_json()


def test_duplicate_sku_is_conflict(client):
    assert make(client).status_code == 201
    assert make(client, name="Other").status_code == 409


def test_get_update_delete(client):
    item_id = make(client).get_json()["id"]
    assert client.get(f"/api/items/{item_id}").status_code == 200
    r = client.put(f"/api/items/{item_id}", json={"quantity": 3})
    assert r.status_code == 200 and r.get_json()["quantity"] == 3 and r.get_json()["low_stock"] is True
    assert client.delete(f"/api/items/{item_id}").status_code == 204
    assert client.get(f"/api/items/{item_id}").status_code == 404


def test_update_validates_and_404s(client):
    item_id = make(client).get_json()["id"]
    assert client.put(f"/api/items/{item_id}", json={"quantity": -5}).status_code == 400
    assert client.put("/api/items/999", json={"quantity": 1}).status_code == 404


def test_body_must_be_json(client):
    assert client.post("/api/items", data="nope").status_code == 400


def test_stats(client):
    make(client)                                                      # 20 x 150.5 = 3010
    make(client, name="Pen", sku="pn-1", quantity=2, price=10)        # low stock, 20
    s = client.get("/api/stats").get_json()
    assert s == {"items": 2, "units": 22, "value": 3030.0, "low_stock": 1}
