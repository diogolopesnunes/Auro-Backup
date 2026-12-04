const form = document.querySelector("#consulta");
const campo = form.elements.codigo;
const resultado = document.querySelector("#resultado");
const aviso = document.querySelector("#aviso");
let codigo = "";
let timer;
let requisicao;

async function atualizar() {
  clearTimeout(timer);
  requisicao?.abort();
  const atual = new AbortController();
  requisicao = atual;
  if (!codigo || document.hidden) return;
  try {
    const resposta = await fetch(form.action, {
      method: "POST", headers: {"X-Consulta": "parcial"}, body: new URLSearchParams({codigo}), signal: atual.signal
    });
    const conteudo = await resposta.text();
    if (atual.signal.aborted) return;
    if (!resposta.ok) {
      if (resposta.status >= 500) throw new Error();
      resultado.replaceChildren();
      aviso.textContent = conteudo;
      codigo = "";
      return;
    }
    resultado.innerHTML = conteudo;
    aviso.textContent = "Atualizado às " + new Date().toLocaleTimeString("pt-BR");
    if (resultado.querySelector('[data-situacao="Aberta"]')) {
      timer = setTimeout(atualizar, 5000);
    } else {
      codigo = "";
    }
  } catch (erro) {
    if (atual.signal.aborted) return;
    aviso.textContent = "Sem atualização. Tentando reconectar…";
    timer = setTimeout(atualizar, 5000);
  }
}
form.addEventListener("submit", evento => {
  evento.preventDefault();
  resultado.replaceChildren();
  codigo = campo.value.trim();
  atualizar();
});
document.addEventListener("visibilitychange", atualizar);
if (location.hash.length > 1) {
  codigo = location.hash.slice(1);
  campo.value = codigo;
  history.replaceState(null, "", location.pathname);
  atualizar();
}
