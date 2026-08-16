const state = {
  inventory: [],
  lookupResult: null,
};

const statusEl = document.querySelector("#status");
const itemCountEl = document.querySelector("#itemCount");
const rowsEl = document.querySelector("#inventoryRows");
const detailsPanel = document.querySelector("#detailsPanel");
const lookupResultEl = document.querySelector("#lookupResult");
const useLookupResultButton = document.querySelector("#useLookupResult");
const addForm = document.querySelector("#addForm");
const lookupForm = document.querySelector("#lookupForm");

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.error || "Request failed");
  }
  return data;
}

function setStatus(message, isError = false) {
  statusEl.textContent = message;
  statusEl.style.color = isError ? "#b42318" : "#667085";
}

async function loadInventory() {
  try {
    const response = await api("/inventory");
    state.inventory = response.data;
    renderInventory();
    setStatus("Ready");
  } catch (error) {
    setStatus(error.message, true);
  }
}

function renderInventory() {
  itemCountEl.textContent = `${state.inventory.length} item${
    state.inventory.length === 1 ? "" : "s"
  }`;

  rowsEl.innerHTML = state.inventory
    .map(
      (item) => `
        <tr data-id="${item.id}">
          <td>${item.id}</td>
          <td>
            <strong>${escapeHtml(item.product_name)}</strong><br>
            <small>${escapeHtml(item.barcode || "")}</small>
          </td>
          <td>${escapeHtml(item.brands || "")}</td>
          <td>
            <input data-field="price" type="number" min="0" step="0.01" value="${item.price}">
          </td>
          <td>
            <input data-field="stock" class="${item.stock <= 5 ? "low-stock" : ""}" type="number" min="0" step="1" value="${item.stock}">
          </td>
          <td>
            <div class="actions">
              <button class="secondary" data-action="details" type="button">View</button>
              <button class="secondary" data-action="save" type="button">Save</button>
              <button class="danger" data-action="delete" type="button">Delete</button>
            </div>
          </td>
        </tr>
      `
    )
    .join("");
}

function getFormData(form) {
  const formData = new FormData(form);
  const data = {};
  for (const [key, value] of formData.entries()) {
    if (value !== "") {
      data[key] = value;
    }
  }
  if (form.lookup_external) {
    data.lookup_external = form.lookup_external.checked;
  }
  return data;
}

async function handleAdd(event) {
  event.preventDefault();
  const data = getFormData(addForm);
  data.price = Number(data.price);
  data.stock = Number(data.stock);

  try {
    const response = await api("/inventory", {
      method: "POST",
      body: JSON.stringify(data),
    });
    addForm.reset();
    detailsPanel.textContent = JSON.stringify(response.data, null, 2);
    await loadInventory();
    setStatus("Item added");
  } catch (error) {
    setStatus(error.message, true);
  }
}

async function handleLookup(event) {
  event.preventDefault();
  const data = getFormData(lookupForm);
  const params = new URLSearchParams(data);

  try {
    const response = await api(`/openfoodfacts?${params.toString()}`);
    state.lookupResult = response.data;
    lookupResultEl.hidden = false;
    useLookupResultButton.hidden = false;
    lookupResultEl.textContent = JSON.stringify(response.data, null, 2);
    setStatus("Product found");
  } catch (error) {
    state.lookupResult = null;
    lookupResultEl.hidden = true;
    useLookupResultButton.hidden = true;
    setStatus(error.message, true);
  }
}

async function handleTableClick(event) {
  const button = event.target.closest("button");
  if (!button) {
    return;
  }

  const row = button.closest("tr");
  const id = Number(row.dataset.id);
  const action = button.dataset.action;

  try {
    if (action === "details") {
      const response = await api(`/inventory/${id}`);
      detailsPanel.textContent = JSON.stringify(response.data, null, 2);
      setStatus("Item loaded");
    }

    if (action === "save") {
      const price = Number(row.querySelector('[data-field="price"]').value);
      const stock = Number(row.querySelector('[data-field="stock"]').value);
      const response = await api(`/inventory/${id}`, {
        method: "PATCH",
        body: JSON.stringify({ price, stock }),
      });
      detailsPanel.textContent = JSON.stringify(response.data, null, 2);
      await loadInventory();
      setStatus("Item updated");
    }

    if (action === "delete" && window.confirm("Delete this item?")) {
      await api(`/inventory/${id}`, { method: "DELETE" });
      detailsPanel.textContent = "{}";
      await loadInventory();
      setStatus("Item deleted");
    }
  } catch (error) {
    setStatus(error.message, true);
  }
}

function useLookupResult() {
  if (!state.lookupResult) {
    return;
  }

  const product = state.lookupResult;
  addForm.product_name.value = product.product_name || "";
  addForm.brands.value = product.brands || "";
  addForm.barcode.value = product.barcode || "";
  addForm.ingredients_text.value = product.ingredients_text || "";
  addForm.price.focus();
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

document.querySelector("#refreshInventory").addEventListener("click", loadInventory);
addForm.addEventListener("submit", handleAdd);
lookupForm.addEventListener("submit", handleLookup);
rowsEl.addEventListener("click", handleTableClick);
useLookupResultButton.addEventListener("click", useLookupResult);

loadInventory();
