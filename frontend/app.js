// Gerenciador do Dashboard SaaS - Ofertas Inteligentes
const API_BASE = "/api/v1";
const currency = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });

let offers = [];
let activeFilter = "TODAS";
let searchQuery = "";
let searchDebounce = null;

// Helper: Toast de Notificação
function showToast(message, type = "success") {
  const toast = document.getElementById("toast");
  toast.textContent = message;
  toast.className = `toast show ${type}`;
  setTimeout(() => {
    toast.className = "toast";
  }, 3500);
}

// Helper: Sanitização HTML básica
function escapeHtml(value) {
  if (value === null || value === undefined) return "";
  return String(value).replace(/[&<>"']/g, (char) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#039;",
  }[char]));
}

// Helper: Fetch autenticado com Bearer Token
async function authFetch(endpoint, options = {}) {
  const token = localStorage.getItem("auth_token");
  if (!token) {
    window.location.href = "/login.html";
    return null;
  }

  const headers = {
    "Content-Type": "application/json",
    Authorization: `Bearer ${token}`,
    ...(options.headers || {}),
  };

  const response = await fetch(`${API_BASE}${endpoint}`, { ...options, headers });

  if (response.status === 401) {
    localStorage.removeItem("auth_token");
    localStorage.removeItem("auth_user");
    window.location.href = "/login.html";
    return null;
  }

  return response;
}

// Retorna classe CSS para o status
function statusClass(status) {
  if (status === "PUBLICAR") return "publicar";
  if (status === "ANALISAR") return "analisar";
  return "nao-publicar";
}

// Renderiza cartões de métricas
async function loadMetrics() {
  try {
    const response = await authFetch("/ofertas/metricas");
    if (!response || !response.ok) return;
    const m = await response.json();
    document.getElementById("total-offers").textContent = m.total_ofertas;
    document.getElementById("publish-offers").textContent = m.prontas_publicar;
    document.getElementById("review-offers").textContent = m.em_analise;
    document.getElementById("best-discount").textContent = `${m.melhor_desconto.toFixed(0)}%`;
  } catch (err) {
    console.error("Erro ao carregar métricas:", err);
  }
}

// Renderiza tabela de ofertas
function renderTable() {
  const table = document.getElementById("offers-table");
  if (!offers.length) {
    table.innerHTML = '<tr><td colspan="8" class="loading">Nenhuma oferta encontrada. Cadastre uma nova oferta manual ou importe links do Mercado Livre!</td></tr>';
    return;
  }

  table.innerHTML = offers
    .map((item) => {
      const linkIcon = item.url_afiliado
        ? `<a href="${escapeHtml(item.url_afiliado)}" target="_blank" rel="noopener noreferrer" title="Abrir link do produto" style="color: var(--primary); text-decoration: none; margin-left: 6px;">↗</a>`
        : "";

      return `
      <tr>
        <td>
          <div class="product-cell">
            <span class="product-title">${escapeHtml(item.produto)}${linkIcon}</span>
            <span class="product-meta">${escapeHtml(item.fonte || "Manual")} ${item.item_id ? `· ID ${escapeHtml(item.item_id)}` : ""}</span>
          </div>
        </td>
        <td>
          <div class="price-box">
            <span class="price-current">${currency.format(item.preco_atual)}</span>
            ${item.preco_anterior > item.preco_atual ? `<span class="price-old">${currency.format(item.preco_anterior)}</span>` : ""}
          </div>
        </td>
        <td><span class="discount-badge">${item.desconto.toFixed(0)}% OFF</span></td>
        <td>★ ${item.avaliacao.toFixed(1)} <span style="color: var(--muted);">(${item.quantidade_avaliacoes})</span></td>
        <td>${item.comissao.toFixed(0)}%</td>
        <td><span class="points-badge">${item.pontos}</span></td>
        <td><span class="status ${statusClass(item.classificacao)}">${escapeHtml(item.classificacao)}</span></td>
        <td style="text-align: right;">
          <div class="table-actions" style="justify-content: flex-end;">
            <button class="btn-icon" onclick="openEditModal(${item.id})" title="Editar Oferta">✎</button>
            <button class="btn-icon delete" onclick="deleteOffer(${item.id})" title="Excluir Oferta">🗑</button>
          </div>
        </td>
      </tr>
    `;
    })
    .join("");
}

// Carrega as ofertas da API
async function loadOffers() {
  const refreshBtn = document.getElementById("refresh-button");
  if (refreshBtn) {
    refreshBtn.disabled = true;
    refreshBtn.textContent = "Atualizando…";
  }

  try {
    let url = "/ofertas/?";
    if (activeFilter !== "TODAS") {
      url += `status=${encodeURIComponent(activeFilter)}&`;
    }
    if (searchQuery.trim()) {
      url += `busca=${encodeURIComponent(searchQuery.trim())}&`;
    }

    const response = await authFetch(url);
    if (!response) return;
    if (!response.ok) throw new Error("Erro ao carregar ofertas");

    offers = await response.json();
    renderTable();
    loadMetrics();
  } catch (err) {
    document.getElementById("offers-table").innerHTML =
      '<tr><td colspan="8" class="loading">Não foi possível carregar as ofertas. Verifique sua conexão e tente novamente.</td></tr>';
  } finally {
    if (refreshBtn) {
      refreshBtn.disabled = false;
      refreshBtn.textContent = "↻ Atualizar";
    }
  }
}

// Modal: Cadastrar Oferta
const modalCreate = document.getElementById("modal-create");
const formCreate = document.getElementById("form-create-offer");
const btnOpenCreate = document.getElementById("btn-open-create-modal");
const btnCloseCreate = document.getElementById("btn-close-create-modal");
const btnCancelCreate = document.getElementById("btn-cancel-create");

function openCreateModal() {
  formCreate.reset();
  modalCreate.classList.add("active");
  modalCreate.setAttribute("aria-hidden", "false");
}
function closeCreateModal() {
  modalCreate.classList.remove("active");
  modalCreate.setAttribute("aria-hidden", "true");
}

btnOpenCreate?.addEventListener("click", openCreateModal);
btnCloseCreate?.addEventListener("click", closeCreateModal);
btnCancelCreate?.addEventListener("click", closeCreateModal);

formCreate?.addEventListener("submit", async (e) => {
  e.preventDefault();
  const submitBtn = formCreate.querySelector("button[type=submit]");
  submitBtn.disabled = true;

  const payload = {
    produto: document.getElementById("create-produto").value.trim(),
    preco_atual: parseFloat(document.getElementById("create-preco-atual").value),
    preco_anterior: parseFloat(document.getElementById("create-preco-anterior").value),
    avaliacao: parseFloat(document.getElementById("create-avaliacao").value || 0),
    quantidade_avaliacoes: parseInt(document.getElementById("create-avaliacoes-qtd").value || 0, 10),
    comissao: parseFloat(document.getElementById("create-comissao").value || 0),
    fonte: document.getElementById("create-fonte").value.trim() || "Manual",
    url_afiliado: document.getElementById("create-link").value.trim() || null,
  };

  try {
    const response = await authFetch("/ofertas/", {
      method: "POST",
      body: JSON.stringify(payload),
    });

    if (!response.ok) {
      const errData = await response.json();
      throw new Error(errData.detail || "Erro ao salvar a oferta.");
    }

    closeCreateModal();
    showToast("Oferta cadastrada e analisada com sucesso!");
    loadOffers();
  } catch (err) {
    alert(err.message);
  } finally {
    submitBtn.disabled = false;
  }
});

// Modal: Editar Oferta
const modalEdit = document.getElementById("modal-edit");
const formEdit = document.getElementById("form-edit-offer");
const btnCloseEdit = document.getElementById("btn-close-edit-modal");
const btnCancelEdit = document.getElementById("btn-cancel-edit");

function closeEditModal() {
  modalEdit.classList.remove("active");
  modalEdit.setAttribute("aria-hidden", "true");
}

btnCloseEdit?.addEventListener("click", closeEditModal);
btnCancelEdit?.addEventListener("click", closeEditModal);

window.openEditModal = async function (id) {
  try {
    const response = await authFetch(`/ofertas/${id}`);
    if (!response.ok) throw new Error("Não foi possível carregar a oferta.");
    const oferta = await response.json();

    document.getElementById("edit-id").value = oferta.id;
    document.getElementById("edit-produto").value = oferta.produto;
    document.getElementById("edit-preco-atual").value = oferta.preco_atual;
    document.getElementById("edit-preco-anterior").value = oferta.preco_anterior;
    document.getElementById("edit-avaliacao").value = oferta.avaliacao;
    document.getElementById("edit-avaliacoes-qtd").value = oferta.quantidade_avaliacoes;
    document.getElementById("edit-comissao").value = oferta.comissao;
    document.getElementById("edit-fonte").value = oferta.fonte || "Manual";
    document.getElementById("edit-link").value = oferta.url_afiliado || "";

    modalEdit.classList.add("active");
    modalEdit.setAttribute("aria-hidden", "false");
  } catch (err) {
    showToast(err.message, "error");
  }
};

formEdit?.addEventListener("submit", async (e) => {
  e.preventDefault();
  const id = document.getElementById("edit-id").value;
  const submitBtn = formEdit.querySelector("button[type=submit]");
  submitBtn.disabled = true;

  const payload = {
    produto: document.getElementById("edit-produto").value.trim(),
    preco_atual: parseFloat(document.getElementById("edit-preco-atual").value),
    preco_anterior: parseFloat(document.getElementById("edit-preco-anterior").value),
    avaliacao: parseFloat(document.getElementById("edit-avaliacao").value || 0),
    quantidade_avaliacoes: parseInt(document.getElementById("edit-avaliacoes-qtd").value || 0, 10),
    comissao: parseFloat(document.getElementById("edit-comissao").value || 0),
    fonte: document.getElementById("edit-fonte").value.trim() || "Manual",
    url_afiliado: document.getElementById("edit-link").value.trim() || null,
  };

  try {
    const response = await authFetch(`/ofertas/${id}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    });

    if (!response.ok) {
      const errData = await response.json();
      throw new Error(errData.detail || "Erro ao atualizar a oferta.");
    }

    closeEditModal();
    showToast("Oferta atualizada com sucesso!");
    loadOffers();
  } catch (err) {
    alert(err.message);
  } finally {
    submitBtn.disabled = false;
  }
});

// Excluir Oferta
window.deleteOffer = async function (id) {
  if (!confirm("Tem certeza que deseja remover esta oferta do ranking?")) return;

  try {
    const response = await authFetch(`/ofertas/${id}`, { method: "DELETE" });
    if (!response.ok) throw new Error("Erro ao excluir oferta.");
    showToast("Oferta removida com sucesso!");
    loadOffers();
  } catch (err) {
    showToast(err.message, "error");
  }
};

// Importação do Mercado Livre
document.getElementById("import-form")?.addEventListener("submit", async (e) => {
  e.preventDefault();
  const links = document
    .getElementById("links-input")
    .value.split(/\n/)
    .map((l) => l.trim())
    .filter(Boolean);

  const result = document.getElementById("import-result");
  if (!links.length) {
    result.innerHTML = '<p class="loading">Cole pelo menos um link direto do Mercado Livre.</p>';
    return;
  }

  const btn = e.currentTarget.querySelector("button");
  btn.disabled = true;
  btn.textContent = "Consultando API…";
  result.innerHTML = '<p class="loading">Buscando dados públicos dos anúncios…</p>';

  try {
    const response = await authFetch("/ofertas/importar-links", {
      method: "POST",
      body: JSON.stringify({ links }),
    });

    if (!response.ok) throw new Error("Erro ao importar links.");
    const imports = await response.json();
    const validProducts = imports.filter((i) => i.ok).map((i) => i.produto);

    let successIndex = 0;
    result.innerHTML = imports
      .map((item) => {
        if (!item.ok) {
          return `
            <article class="import-card error">
              <div>
                <h3>Link não importado</h3>
                <p>${escapeHtml(item.erro || item.link)}</p>
              </div>
            </article>`;
        }
        const index = successIndex++;
        return `
          <article class="import-card" data-index="${index}">
            <div>
              <h3>${escapeHtml(item.produto.produto)}</h3>
              <p>${currency.format(item.produto.preco_atual)} · ★ ${item.produto.avaliacao.toFixed(1)} (${item.produto.quantidade_avaliacoes}) · ID ${escapeHtml(item.produto.item_id)}</p>
            </div>
            <label class="commission">
              Comissão 
              <input type="number" min="0" max="100" step="0.1" value="5" data-commission="${index}" /> %
            </label>
          </article>`;
      })
      .join("");

    if (validProducts.length) {
      const saveBtn = document.createElement("button");
      saveBtn.className = "primary-button save-imports";
      saveBtn.textContent = `Salvar ${validProducts.length} no meu ranking`;
      saveBtn.addEventListener("click", () => saveImportedProducts(validProducts));
      result.append(saveBtn);
    }
  } catch (err) {
    result.innerHTML = `<p class="loading" style="color: var(--red);">Falha ao consultar produtos: ${escapeHtml(err.message)}</p>`;
  } finally {
    btn.disabled = false;
    btn.textContent = "Consultar links";
  }
});

async function saveImportedProducts(products) {
  document.querySelectorAll("[data-commission]").forEach((input) => {
    const idx = Number(input.dataset.commission);
    if (products[idx]) {
      products[idx].comissao = Number(input.value) || 0;
    }
  });

  const btn = document.querySelector(".save-imports");
  if (btn) {
    btn.disabled = true;
    btn.textContent = "Salvando no ranking…";
  }

  try {
    const response = await authFetch("/ofertas/salvar-importacoes", {
      method: "POST",
      body: JSON.stringify({ produtos: products }),
    });

    if (!response.ok) throw new Error("Erro ao salvar ofertas importadas.");
    document.getElementById("import-result").innerHTML = '<p class="loading" style="color: var(--green); font-weight: 700;">✓ Ofertas adicionadas com sucesso ao seu ranking!</p>';
    document.getElementById("links-input").value = "";
    showToast("Ofertas importadas salvas!");
    loadOffers();
  } catch (err) {
    alert(err.message);
    if (btn) {
      btn.disabled = false;
      btn.textContent = "Tentar salvar novamente";
    }
  }
}

// Filtros por Status
document.querySelectorAll(".filter").forEach((btn) => {
  btn.addEventListener("click", () => {
    activeFilter = btn.dataset.filter;
    document.querySelectorAll(".filter").forEach((b) => b.classList.toggle("active", b === btn));
    loadOffers();
  });
});

// Pesquisa com debounce
document.getElementById("search-input")?.addEventListener("input", (e) => {
  clearTimeout(searchDebounce);
  searchQuery = e.target.value;
  searchDebounce = setTimeout(() => {
    loadOffers();
  }, 300);
});

// Botão de Atualizar dados
document.getElementById("refresh-button")?.addEventListener("click", loadOffers);

// Logout
document.getElementById("logout-button")?.addEventListener("click", () => {
  localStorage.removeItem("auth_token");
  localStorage.removeItem("auth_user");
  window.location.href = "/login.html";
});

// Inicialização da tela
document.addEventListener("DOMContentLoaded", async () => {
  const token = localStorage.getItem("auth_token");
  if (!token) {
    window.location.href = "/login.html";
    return;
  }

  // Preenche dados do usuário
  try {
    const userRes = await authFetch("/auth/me");
    if (userRes && userRes.ok) {
      const user = await userRes.json();
      document.getElementById("user-name").textContent = user.nome;
      document.getElementById("user-email").textContent = user.email;
      document.getElementById("greeting-title").textContent = `Olá, ${user.nome.split(" ")[0]}.`;
      document.getElementById("user-avatar").textContent = (user.nome[0] || "U").toUpperCase();
    }
  } catch (err) {
    console.warn("Erro ao obter dados do usuário:", err);
  }

  loadOffers();
});
