const currency = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
let offers = [];
let activeFilter = "TODAS";

function escapeHtml(value) { return String(value).replace(/[&<>"']/g, (char) => ({ "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#039;" })[char]); }

function statusClass(status) {
  return status === "PUBLICAR" ? "publicar" : status === "ANALISAR" ? "analisar" : "nao-publicar";
}

function renderMetrics() {
  document.querySelector("#total-offers").textContent = offers.length;
  document.querySelector("#publish-offers").textContent = offers.filter((item) => item.classificacao === "PUBLICAR").length;
  document.querySelector("#review-offers").textContent = offers.filter((item) => item.classificacao === "ANALISAR").length;
  const bestDiscount = offers.length ? Math.max(...offers.map((item) => item.desconto)) : 0;
  document.querySelector("#best-discount").textContent = `${bestDiscount.toFixed(0)}%`;
}

function renderTable() {
  const table = document.querySelector("#offers-table");
  const filtered = activeFilter === "TODAS" ? offers : offers.filter((item) => item.classificacao === activeFilter);
  if (!filtered.length) { table.innerHTML = '<tr><td colspan="7" class="loading">Nenhuma oferta neste filtro.</td></tr>'; return; }
  table.innerHTML = filtered.map((item) => `
    <tr><td class="product">${escapeHtml(item.produto)}</td><td class="price">${currency.format(item.preco_atual)}</td>
    <td>${item.desconto.toFixed(0)}%</td><td>★ ${item.avaliacao.toFixed(1)} <span style="color:#8995a8">(${item.quantidade_avaliacoes})</span></td>
    <td>${item.comissao.toFixed(0)}%</td><td class="points">${item.pontos}</td>
    <td><span class="status ${statusClass(item.classificacao)}">${item.classificacao}</span></td></tr>`).join("");
}

async function loadOffers() {
  const button = document.querySelector("#refresh-button");
  button.disabled = true; button.textContent = "Atualizando…";
  try { const response = await fetch("/api/ofertas"); if (!response.ok) throw new Error("Falha ao carregar"); offers = await response.json(); renderMetrics(); renderTable(); }
  catch { document.querySelector("#offers-table").innerHTML = '<tr><td colspan="7" class="loading">Não foi possível carregar os dados. Confirme que executou <code>python dashboard.py</code>.</td></tr>'; }
  finally { button.disabled = false; button.textContent = "↻ Atualizar dados"; }
}

document.querySelectorAll(".filter").forEach((button) => button.addEventListener("click", () => { activeFilter = button.dataset.filter; document.querySelectorAll(".filter").forEach((item) => item.classList.toggle("active", item === button)); renderTable(); }));
document.querySelector("#refresh-button").addEventListener("click", loadOffers);

document.querySelector("#import-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const links = document.querySelector("#links-input").value.split(/\n/).map((link) => link.trim()).filter(Boolean);
  const result = document.querySelector("#import-result");
  if (!links.length) { result.innerHTML = '<p class="loading">Cole pelo menos um link.</p>'; return; }
  const button = event.currentTarget.querySelector("button"); button.disabled = true; button.textContent = "Consultando…";
  result.innerHTML = '<p class="loading">Consultando dados públicos permitidos…</p>';
  try {
    const response = await fetch("/api/importar-links", { method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({links}) });
    const imports = await response.json(); const imported = imports.filter((item) => item.ok).map((item) => item.produto);
    let successIndex = 0;
    result.innerHTML = imports.map((item) => {
      if (!item.ok) return `<article class="import-card error"><div><h3>Link não importado</h3><p>${escapeHtml(item.erro)}</p></div></article>`;
      const index = successIndex++;
      return `<article class="import-card" data-index="${index}"><div><h3>${escapeHtml(item.produto.produto)}</h3><p>${currency.format(item.produto.preco_atual)} · ${item.produto.avaliacao.toFixed(1)} estrelas · ID ${item.produto.item_id}</p></div><label class="commission">Comissão <input type="number" min="0" max="100" step="0.1" value="0" data-commission="${index}" /> %</label></article>`;
    }).join("");
    if (imported.length) { const save = document.createElement("button"); save.className = "primary-button save-imports"; save.textContent = `Adicionar ${imported.length} ao ranking`; save.addEventListener("click", () => saveImports(imported)); result.append(save); }
  } catch { result.innerHTML = '<p class="loading">Não foi possível consultar os produtos. Verifique sua conexão e tente novamente.</p>'; }
  finally { button.disabled = false; button.textContent = "Importar produtos"; }
});

async function saveImports(products) {
  document.querySelectorAll("[data-commission]").forEach((input) => { products[Number(input.dataset.commission)].comissao = Number(input.value) || 0; });
  const button = document.querySelector(".save-imports"); button.disabled = true; button.textContent = "Salvando…";
  const response = await fetch("/api/adicionar-ofertas", { method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({produtos:products}) });
  const result = document.querySelector("#import-result");
  if (response.ok) { result.innerHTML = '<p class="loading">Ofertas adicionadas. O ranking foi atualizado.</p>'; document.querySelector("#links-input").value = ""; loadOffers(); }
  else { button.disabled = false; button.textContent = "Tentar salvar novamente"; }
}
loadOffers();
