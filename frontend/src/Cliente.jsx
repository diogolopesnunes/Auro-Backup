import React, { useEffect, useState } from "react";
import { Campo, Resumo } from "./ui";
const memoria = "auro.consulta";
function inicial() {
  if (location.hash.length > 1) return { codigo: location.hash.slice(1) };
  try {
    return JSON.parse(sessionStorage.getItem(memoria));
  } catch {
    return null;
  }
}
function guardar(consulta) {
  try {
    if (consulta) sessionStorage.setItem(memoria, JSON.stringify(consulta));
    else sessionStorage.removeItem(memoria);
  } catch {}
}
export default function Cliente() {
  const [consulta, setConsulta] = useState(inicial),
    [recibo, setRecibo] = useState(null),
    [aviso, setAviso] = useState(""),
    [porCodigo, setPorCodigo] = useState(false);
  useEffect(() => {
    if (location.hash) history.replaceState(null, "", location.pathname);
    if (!consulta) return;
    let timer,
      finalizada = false,
      controlador;
    async function atualizar() {
      clearTimeout(timer);
      controlador?.abort();
      if (document.hidden || finalizada) return;
      const atual = new AbortController();
      controlador = atual;
      try {
        const r = await fetch("/consulta", {
          method: "POST",
          headers: { Accept: "application/json" },
          body: new URLSearchParams(consulta),
          signal: atual.signal,
        });
        if (!r.ok) {
          if (r.status >= 500) throw Error();
          const msg = await r.text();
          if (atual.signal.aborted) return;
          setAviso(
            r.status === 429
              ? "Aguarde um minuto para consultar."
              : r.status === 404
                ? msg
                : "Confira o nome ou código informado.",
          );
          setRecibo(null);
          guardar(null);
          setConsulta(null);
          return;
        }
        const dados = await r.json();
        if (atual.signal.aborted) return;
        setRecibo(dados);
        setAviso("Atualizado às " + new Date().toLocaleTimeString("pt-BR"));
        finalizada = dados.c.situacao !== "Aberta";
        if (finalizada) guardar(null);
        else if (consulta.nome && !consulta.numero) {
          const vinculada = { ...consulta, numero: String(dados.c.id_comanda) };
          guardar(vinculada);
          setConsulta(vinculada);
          return;
        } else guardar(consulta);
      } catch {
        if (atual.signal.aborted) return;
        setAviso("Sem conexão. Tentando novamente…");
      }
      if (!finalizada) timer = setTimeout(atualizar, 5000);
    }
    atualizar();
    document.addEventListener("visibilitychange", atualizar);
    return () => {
      clearTimeout(timer);
      controlador?.abort();
      document.removeEventListener("visibilitychange", atualizar);
    };
  }, [consulta]);
  function consultar(e) {
    e.preventDefault();
    setRecibo(null);
    setAviso("Consultando…");
    setConsulta(Object.fromEntries(new FormData(e.currentTarget)));
  }
  function trocar() {
    guardar(null);
    setConsulta(null);
    setRecibo(null);
    setAviso("");
  }
  return (
    <div className="consulta">
      <div className="capa">
        <h1>Minha comanda</h1>
        <p>Consulte os itens, o valor pago e o saldo da sua comanda.</p>
      </div>
      {!recibo && (
        <form className="painel campos" onSubmit={consultar}>
          <Campo
            key={porCodigo}
            label={porCodigo ? "Código da comanda" : "Nome da comanda"}
            name={porCodigo ? "codigo" : "nome"}
            required
            maxLength={porCodigo ? 32 : 100}
            placeholder={
              porCodigo
                ? "Código entregue pela equipe"
                : "Nome combinado com a equipe"
            }
          />
          <button>Ver minha comanda</button>
          <button
            type="button"
            className="texto"
            onClick={() => setPorCodigo(!porCodigo)}
          >
            {porCodigo ? "Consultar pelo nome" : "Tenho um código"}
          </button>
        </form>
      )}
      {recibo && (
        <>
          <Resumo {...recibo} />
          <button className="secundario" onClick={trocar}>
            Consultar outra comanda
          </button>
        </>
      )}
      <p role="status">{aviso}</p>
    </div>
  );
}
