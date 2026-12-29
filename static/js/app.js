/* Shared UI helpers for RicambiPro Plus */

function showToast(msg, type = "info") {
  let container = document.getElementById("rp-toast");
  if (!container) {
    container = document.createElement("div");
    container.id = "rp-toast";
    document.body.appendChild(container);
  }
  const el = document.createElement("div");
  el.className = `toast-item ${type}`;
  el.textContent = msg;
  container.appendChild(el);
  setTimeout(() => el.remove(), 3200);
}

async function apiCall(url, method = "GET", body = null) {
  const opts = { method, headers: { "Content-Type": "application/json" } };
  if (body !== null) opts.body = JSON.stringify(body);
  const res = await fetch(url, opts);
  const data = await res.json();
  if (!res.ok || data.ok === false) {
    throw new Error(data.error || `Errore HTTP ${res.status}`);
  }
  return data;
}

function openModal(id) {
  const el = document.getElementById(id);
  if (el) el.classList.add("open");
}

function closeModal(id) {
  const el = document.getElementById(id);
  if (el) el.classList.remove("open");
}

// Navbar dropdown toggle
document.addEventListener("click", (e) => {
  const toggle = e.target.closest(".dropdown-toggle");
  if (toggle) {
    e.preventDefault();
    const parent = toggle.closest(".nav-item");
    const wasOpen = parent.classList.contains("open");
    document.querySelectorAll(".nav-item.open").forEach((n) => n.classList.remove("open"));
    if (!wasOpen) parent.classList.add("open");
    return;
  }
  if (!e.target.closest(".nav-item")) {
    document.querySelectorAll(".nav-item.open").forEach((n) => n.classList.remove("open"));
  }
  if (e.target.classList.contains("modal-backdrop")) {
    e.target.classList.remove("open");
  }
});

// Read image file as base64
function readImageAsBase64(fileInput) {
  return new Promise((resolve) => {
    const file = fileInput && fileInput.files && fileInput.files[0];
    if (!file) return resolve(null);
    const reader = new FileReader();
    reader.onload = () => {
      const ext = (file.name.split(".").pop() || "png").toLowerCase();
      resolve({ base64: reader.result, ext });
    };
    reader.readAsDataURL(file);
  });
}
