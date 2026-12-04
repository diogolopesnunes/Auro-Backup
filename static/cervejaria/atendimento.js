const consumo = document.querySelector("#consumo");
let enviando = false;

function filtrar(campo) {
  const area = campo.closest("dialog") || document;
  const texto = campo.value.trim().toLocaleLowerCase("pt-BR");
  const linhas = [...area.querySelectorAll("[data-filtro]")];
  for (const linha of linhas) linha.hidden = !linha.dataset.filtro.toLocaleLowerCase("pt-BR").includes(texto);
  area.querySelector("[data-vazio]").hidden = !texto || linhas.some(linha => !linha.hidden);
}
document.addEventListener("input", evento => {
  if (evento.target.matches("[data-busca]")) filtrar(evento.target);
});
document.addEventListener("click", evento => {
  if (evento.target.closest("[data-catalogo]")) document.querySelector("#catalogo").showModal();
  if (evento.target.closest("[data-concluir]")) document.querySelector("#catalogo").close();
});

consumo?.addEventListener("submit", async evento => {
  const form = evento.target;
  if (!form.matches("[data-ajuste]")) return;
  evento.preventDefault();
  if (enviando) return;
  const botao = evento.submitter;
  const dados = new FormData(form);
  dados.set("acao", botao.value);
  if (form.dataset.confirmar && !confirm(form.dataset.confirmar)) return;
  if (botao.value === "remover") {
    const nome = form.closest(".item").querySelector("strong").textContent;
    const motivo = prompt("Motivo para remover " + nome + ":");
    if (!motivo?.trim()) return;
    dados.set("motivo", motivo.trim());
  }
  enviando = true;
  botao.disabled = true;
  try {
    const resposta = await fetch(location.pathname, {
      method: "POST", body: dados, headers: {"X-Consumo": "parcial"}
    });
    if (resposta.redirected) { location.assign(resposta.url); return; }
    const html = await resposta.text();
    if (!resposta.ok) {
      const erro = new DOMParser().parseFromString(html,"text/html").querySelector("[role=alert]");
      throw new Error(erro?.textContent || "Falha ao atualizar a comanda.");
    }
    const dialog = document.querySelector("#catalogo");
    const aberto = dialog?.open;
    const busca = dialog?.querySelector("input[type=search]").value;
    const topo = dialog?.scrollTop;
    const posicao = window.scrollY;
    consumo.innerHTML = html;
    if (aberto) {
      const novo = document.querySelector("#catalogo");
      novo.showModal();
      const campo = novo.querySelector("input[type=search]");
      campo.value = busca;
      filtrar(campo);
      novo.scrollTop = topo;
    }
    window.scrollTo(0,posicao);
  } catch (erro) {
    let aviso = form.querySelector("[role=alert]");
    if (!aviso) {
      aviso = document.createElement("small");
      aviso.setAttribute("role","alert");
      form.append(aviso);
    }
    aviso.textContent = erro.message + " ";
    const tentar = document.createElement("button");
    tentar.type = "button";
    tentar.textContent = "Tentar novamente";
    tentar.onclick = () => form.requestSubmit(botao);
    aviso.append(tentar);
    const atualizar = document.createElement("a");
    atualizar.href = location.pathname;
    atualizar.textContent = "Atualizar comanda";
    aviso.append(" ", atualizar);
  } finally {
    enviando = false;
    botao.disabled = false;
  }
});
