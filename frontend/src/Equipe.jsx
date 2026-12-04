import {Operacoes} from "./Balcao";
import {Receber} from "./Caixa";
import React, { useEffect, useRef, useState } from "react";
import { Campo, Form, Oculto, dinheiro, estado } from "./ui";
export function Login() {
  return (
    <section className="painel estreito">
      <h1>Acesso da equipe</h1>
      <Form className="campos">
        <Campo
          label="CPF"
          name="cpf"
          inputMode="numeric"
          pattern="[0-9]{11}"
          maxLength="11"
          autoComplete="username"
          required
        />
        <Campo
          label="Senha"
          name="senha"
          type="password"
          autoComplete="current-password"
          required
        />
        <button>Entrar no atendimento</button>
      </Form>
    </section>
  );
}
export function Comandas({ comandas, historico }) {
  const [busca, setBusca] = useState("");
  const lista = comandas.filter((c) =>
    (
      c.cliente +
      " mesa " +
      c.mesa +
      " #" +
      String(c.id_comanda).padStart(4, "0")
    )
      .toLowerCase()
      .includes(busca.toLowerCase().trim()),
  );
  return (
    <>
      <div className="capa">
        <h1>{historico ? "Histórico de comandas" : "Comandas abertas"}</h1>
        <p>
          {comandas.length} {comandas.length === 1 ? "comanda" : "comandas"} ·{" "}
          {dinheiro(comandas.reduce((s, c) => s + Number(c.total), 0))}
        </p>
      </div>
      {!historico && (
        <details className="painel">
          <summary>Abrir nova comanda</summary>
          <Form className="campos">
            <Campo
              label="Nome da comanda"
              name="cliente"
              required
              maxLength="100"
              placeholder="Ex. João da mesa 08"
            />
            <Campo label="Mesa (opcional)" name="mesa" maxLength="30" />
            <button>Abrir comanda</button>
          </Form>
        </details>
      )}
      <Campo
        label="Buscar por mesa, cliente ou número"
        type="search"
        value={busca}
        onChange={(e) => setBusca(e.target.value)}
      />
      <div className="grade">
        {lista.map((c) => (
          <a
            key={c.id_comanda}
            className="painel cartao"
            href={"/equipe/comandas/" + c.id_comanda}
          >
            <h2>
              {c.mesa && "Mesa " + c.mesa + " · "}
              {c.cliente || "Comanda #" + c.id_comanda}
            </h2>
            <p>
              #{c.id_comanda} · {c.situacao}
            </p>
            <small>
              {new Date(c.abertura).toLocaleString("pt-BR")} · {c.responsavel}
            </small>
            <div className="total">
              {c.unidades} un. <strong>{dinheiro(c.total)}</strong>
            </div>
          </a>
        ))}
      </div>
      {!lista.length && <p>Nenhuma comanda encontrada.</p>}
    </>
  );
}
function EditorProduto({ p = {} }) {
  return (
    <Form className="campos" encType="multipart/form-data">
      {p.id_produto && <Oculto nome="produto" valor={p.id_produto} />}
      <Campo
        label="Nome"
        name="nome"
        required
        maxLength="120"
        defaultValue={p.nome}
      />
      <Campo
        label="Preço (R$)"
        name="preco"
        required
        inputMode="decimal"
        defaultValue={p.preco}
      />
      <label>
        Descrição opcional
        <textarea name="descricao" maxLength="500" defaultValue={p.descricao} />
      </label>
      <Campo
        label="Foto opcional"
        name="imagem"
        type="file"
        accept="image/png,image/jpeg,image/webp"
      />
      {p.foto && (
        <Campo
          label="Remover foto atual"
          type="checkbox"
          name="remover_imagem"
        />
      )}
      <button>Salvar produto</button>
    </Form>
  );
}
export function Produtos({ produtos, admin, busca }) {
  return (
    <>
      <h1>Produtos</h1>
      {admin && (
        <details className="painel">
          <summary>Cadastrar produto</summary>
          <EditorProduto />
        </details>
      )}
      <form className="busca">
        <Campo label="Buscar por nome" name="busca" defaultValue={busca} />
        <button>Buscar</button>
      </form>
      <div className="grade produtos-grade">
        {produtos.map((p) => (
          <article className="painel produto-card" key={p.id_produto}>
            <img
                alt=""
                className="foto"
                src={p.foto ? "/equipe/produtos/" + p.id_produto + "/imagem" : "/recursos/produto-placeholder.png"}
              />
            <h2>{p.nome}</h2>
            <b>{dinheiro(p.preco)}</b>
            <p>{p.descricao}</p>
            {admin && (
              <>
                <p>{p.ativo ? "Ativo" : "Inativo"}</p>
                <details>
                  <summary>Editar produto</summary>
                  <EditorProduto p={p} />
                </details>
                <Form>
                  <Oculto nome="produto" valor={p.id_produto} />
                  <Oculto nome="ativo" valor={p.ativo ? "0" : "1"} />
                  <button className="secundario" name="acao" value="situacao">
                    {p.ativo ? "Desativar" : "Ativar"}
                  </button>
                </Form>
              </>
            )}
          </article>
        ))}
      </div>
      {!produtos.length && <p>Nenhum produto encontrado.</p>}
    </>
  );
}
export function Detalhe(inicial) {
  const [dados, setDados] = useState(inicial),
    [erro, setErro] = useState(""),
    [busca, setBusca] = useState(""),
    [ocupado, setOcupado] = useState(false);
  const dialog = useRef(null),
    pendente = useRef(null);
  const { c, itens, total, catalogo, eventos } = dados,
    aberta = c.situacao === "Aberta";
  const [semConexao, setSemConexao] = useState(false);
  const geracao = useRef(0);
  const versao = eventos[0]?.id_evento || 0;
  useEffect(() => {
    const controlador = new AbortController();
    let consultando = false;
    async function sincronizar() {
      if (document.hidden || consultando || ocupado) return;
      consultando = true;
      const inicio = geracao.current;
      try {
        const resposta = await fetch(location.pathname + "?versao=" + versao, {
          headers: {Accept: "application/json"}, signal: controlador.signal, cache: "no-store",
        });
        if (!resposta.ok) throw Error();
        if (resposta.status !== 204) {
          const pagina = await resposta.json();
          if (pagina.pagina === "login") return location.assign("/equipe/login");
          if (pagina.pagina !== "detalhe") throw Error();
          if (!controlador.signal.aborted && inicio === geracao.current) setDados(pagina.dados);
        }
        if (!controlador.signal.aborted) setSemConexao(false);
      } catch {
        if (!controlador.signal.aborted) setSemConexao(true);
      } finally {
        consultando = false;
      }
    }
    const timer = setInterval(sincronizar, 2000);
    document.addEventListener("visibilitychange", sincronizar);
    return () => {
      clearInterval(timer);
      controlador.abort();
      document.removeEventListener("visibilitychange", sincronizar);
    };
  }, [versao, ocupado]);
  async function ajustar(acao, campos) {
    if (ocupado) return;
    const chave = JSON.stringify([acao, campos]);
    if (pendente.current && pendente.current.chave !== chave) {
      setErro("Atualize a comanda para conferir o último lançamento.");
      return;
    }
    const operacao = pendente.current?.operacao || crypto.randomUUID();
    pendente.current = { chave, operacao };
    geracao.current += 1;
    setOcupado(true);
    setErro("");
    try {
      const r = await fetch(location.pathname, {
        method: "POST",
        headers: { Accept: "application/json" },
        body: new URLSearchParams({
          csrf: estado.csrf,
          operacao,
          acao,
          ...campos,
        }),
      });
      const resposta = await r.json();
      if (resposta.pagina === "login") {
        location.assign("/equipe/login");
        return;
      }
      if (!r.ok) {
        pendente.current = null;
        throw Error(resposta.dados?.mensagem || "Confira a comanda.");
      }
      pendente.current = null;
      setDados(resposta.dados);
    } catch (e) {
      setErro(e.message + " Confira ou tente a mesma operação novamente.");
    } finally {
      setOcupado(false);
    }
  }
  function adicionar(p, i) {
    if (
      i &&
      p.preco !== i.unitario &&
      !confirm("Adicionar por " + dinheiro(p.preco) + "?")
    )
      return;
    ajustar("adicionar", { produto: p.id_produto, preco_exibido: p.preco });
  }
  function remover(i) {
    const motivo = prompt("Motivo para remover " + i.nome);
    if (motivo?.trim()) ajustar("remover", { item: i.id_comanda_item, quantidade_exibida: i.quantidade, motivo });
  }
  const aviso = erro && (
    <p role="alert">
      {erro} <a href={location.pathname}>Atualizar comanda</a>
    </p>
  );
  return (
    <div id="consumo">
      <a className="voltar-secao" href={aberta ? "/equipe" : "/equipe?historico=1"}>{aberta ? "← Comandas abertas" : "← Histórico de comandas"}</a>
      <header className="painel cab-comanda">
        <div>
          <small>
            #{c.id_comanda} · {c.situacao}
          </small>
          <h1>{c.cliente || "Comanda avulsa"}</h1>
          {c.mesa && "Mesa " + c.mesa}
        </div>
        <strong>{dinheiro(total)}</strong>
      </header>
      {semConexao && <p role="status">Sincronização interrompida. Tentando reconectar…</p>}
      {aviso}
      <section className="painel itens">
        <h2>Consumo</h2>
        {!itens.length && <p>Adicione o primeiro produto.</p>}
        {itens.map((i) => {
          const p = catalogo.find((p) => p.id_produto === i.id_produto);
          return (
            <article className="item" key={i.id_comanda_item}>
              <div>
                <strong>{i.nome}</strong>
                <small>{dinheiro(i.unitario)} por unidade</small>
              </div>
              <b>{dinheiro(i.subtotal)}</b>
              <div className="controle">
                {aberta && (
                  <button
                    disabled={ocupado}
                    aria-label={"Diminuir " + i.nome}
                    onClick={() =>
                      i.quantidade === 1
                        ? remover(i)
                        : ajustar("reduzir", { item: i.id_comanda_item })
                    }
                  >
                    −
                  </button>
                )}
                {i.quantidade} un.
                {aberta && (
                  <button
                    disabled={!p || ocupado}
                    aria-label={"Adicionar " + i.nome}
                    onClick={() => adicionar(p, i)}
                  >
                    +
                  </button>
                )}
              </div>
              {aberta && i.quantidade > 1 && (
                <button
                  className="texto"
                  disabled={ocupado}
                  onClick={() => remover(i)}
                >
                  Remover item
                </button>
              )}
            </article>
          );
        })}
      </section>
      {aberta && (
        <>
          <dialog ref={dialog}>
            <div className="linha">
              <h2>Adicionar produto</h2>
              <button onClick={() => dialog.current.close()}>Concluir</button>
            </div>
            {aviso}
            <Campo
              label="Buscar produto"
              type="search"
              value={busca}
              onChange={(e) => setBusca(e.target.value)}
            />
            {catalogo
              .filter((p) => p.nome.toLowerCase().includes(busca.toLowerCase()))
              .map((p) => (
                <div className="lancamento" key={p.id_produto}>
                  <img
                      width="44"
                      alt=""
                      src={p.foto ? "/equipe/produtos/" + p.id_produto + "/imagem" : "/recursos/produto-placeholder.png"}
                    />
                  <div>
                    <b>{p.nome}</b>
                    <small>
                      {dinheiro(p.preco)} ·{" "}
                      {itens
                        .filter((i) => i.id_produto === p.id_produto)
                        .reduce((s, i) => s + i.quantidade, 0)}{" "}
                      na comanda
                    </small>
                  </div>
                  <button
                    disabled={ocupado}
                    aria-label={"Adicionar " + p.nome}
                    onClick={() => adicionar(p)}
                  >
                    + 1
                  </button>
                </div>
              ))}
          </dialog>
          <p>Já recebido: {dinheiro(dados.pago)}</p>
          <Receber key={dados.saldo} saldo={dados.saldo} total={total}/>
        </>
      )}
      <Operacoes {...dados}/>
      <details className="painel">
        <summary>Mais opções</summary>
        {aberta && (
          <>
            <details>
              <summary>Alterar nome da comanda</summary>
              <Form>
                <Campo
                  label="Nome da comanda"
                  name="cliente"
                  required
                  defaultValue={c.nome_publico || c.cliente}
                  maxLength="100"
                />
                <button name="acao" value="nome">
                  Salvar nome
                </button>
              </Form>
            </details>
            <details>
              <summary>Cancelar comanda</summary>
              <Form>
                <Campo label="Motivo" name="motivo" required maxLength="200" />
                <button name="acao" value="cancelar">
                  Confirmar cancelamento
                </button>
              </Form>
            </details>
          </>
        )}
        <h2>Histórico</h2>
        {eventos.map((e, n) => (
          <p key={n}>
            {e.descricao}
            <small>
              {e.nome} · {new Date(e.data).toLocaleString("pt-BR")}
            </small>
          </p>
        ))}
      </details>
      {aberta && (
        <div className="rodape-consumo">
          <b>{dinheiro(total)}</b>
          <button onClick={() => dialog.current.showModal()}>
            Adicionar produto
          </button>
        </div>
      )}
    </div>
  );
}
