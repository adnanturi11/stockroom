const $ = (id) => document.getElementById(id);

async function api(path, options) {
  const res = await fetch(path, { headers: { "Content-Type": "application/json" }, ...options });
  if (res.status === 204) return null;
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(body.error || "Request failed (" + res.status + ")");
  return body;
}

function say(text, bad) {
  const m = $("msg");
  m.textContent = text;
  m.className = bad ? "bad" : "good";
}

function cell(text) {
  const td = document.createElement("td");
  td.textContent = text;
  return td;
}

function button(label, cls, onClick) {
  const b = document.createElement("button");
  b.textContent = label;
  b.className = cls;
  b.addEventListener("click", onClick);
  return b;
}

async function load() {
  const [items, s] = await Promise.all([api("/api/items"), api("/api/stats")]);
  $("st-items").textContent = s.items;
  $("st-units").textContent = s.units;
  $("st-value").textContent = s.value.toLocaleString(undefined, { minimumFractionDigits: 2 });
  $("st-low").textContent = s.low_stock;
  $("empty").hidden = items.length > 0;
  const body = $("rows");
  body.replaceChildren();
  for (const it of items) {
    const tr = document.createElement("tr");
    if (it.low_stock) tr.className = "low";
    tr.append(cell(it.name), cell(it.sku), cell(it.quantity), cell(it.price.toFixed(2)));
    const actions = document.createElement("td");
    actions.append(
      button("+1", "mini", () => change(it.id, it.quantity + 1)),
      button("-1", "mini", () => change(it.id, Math.max(0, it.quantity - 1))),
      button("Delete", "mini danger", () => remove(it.id)),
    );
    tr.append(actions);
    body.append(tr);
  }
}

async function change(id, quantity) {
  try { await api("/api/items/" + id, { method: "PUT", body: JSON.stringify({ quantity }) }); await load(); }
  catch (e) { say(e.message, true); }
}

async function remove(id) {
  try { await api("/api/items/" + id, { method: "DELETE" }); say("Product deleted.", false); await load(); }
  catch (e) { say(e.message, true); }
}

$("add-form").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const payload = {
    name: $("f-name").value, sku: $("f-sku").value,
    quantity: parseInt($("f-qty").value, 10), price: parseFloat($("f-price").value),
  };
  try {
    await api("/api/items", { method: "POST", body: JSON.stringify(payload) });
    ev.target.reset();
    say("Product added.", false);
    await load();
  } catch (e) { say(e.message, true); }
});

load().catch((e) => say(e.message, true));
