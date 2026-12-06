import {Estoque,Compras,Financeiro,Estatisticas} from "./Varejo";
import {Balcao} from "./Balcao";
import {Caixa} from "./Caixa";
import React, {useState} from "react";
import { createRoot } from "react-dom/client";
import { Pessoas, Ganhos } from "./Gestao";
import { Login, Comandas, Detalhe, Produtos } from "./Equipe";
import { estado, Form } from "./ui";
const paginas = {
  estoque: Estoque, compras: Compras, financeiro: Financeiro, estatisticas: Estatisticas,
  administradores: Pessoas, ganhos: Ganhos,
  balcao: Balcao, caixa: Caixa,
  login: Login,
  comandas: Comandas,
  detalhe: Detalhe,
  produtos: Produtos,
  erro: ({ mensagem }) => <p role="alert">{mensagem}</p>,
};
if (estado.pagina === "detalhe") {
  const confirmada=estado.pdv_confirmado;
  const chave="erisia-pdv-"+estado.operador;
  if(confirmada && JSON.parse(localStorage.getItem(chave)||"null")?.id===confirmada) localStorage.removeItem(chave);
}
const Pagina = paginas[estado.pagina];
const equipe = [
  "comandas",
  "detalhe",
  "produtos",
  "estoque","compras","financeiro","estatisticas","administradores", "ganhos", "caixa", "balcao",
].includes(estado.pagina);
const atendimento = [
  ["comandas", "Comandas", "/equipe"],
  ["balcao", "Vender", "/equipe/balcao"],
  ["caixa", "Caixa", "/equipe/caixa"],
];
const consultas = [
  ["historico", "Histórico", "/equipe?historico=1"],
  ["estoque", "Produtos e estoque", "/equipe/estoque"], ["compras","Compras","/equipe/compras"],
];
const gestao = [
  ["financeiro","Financeiro","/equipe/financeiro"], ["estatisticas","Estatísticas","/equipe/estatisticas"], ["ganhos", "Resumo diário", "/equipe/ganhos"],
  ["administradores", "Equipe", "/equipe/pessoas"],
];

function secaoAtual() {
  if (estado.pagina === "comandas" && estado.dados.historico) return "historico";
  if (estado.pagina === "detalhe") return estado.dados.c.situacao === "Aberta" ? "comandas" : "historico";
  return estado.pagina;
}

function Navegacao() {
  const [aberto, alternar] = useState(false);
  const atual = secaoAtual();
  function links(grupo) {
    return grupo.map(([id, nome, href]) => <a key={id} href={href}
      aria-current={id === atual ? "location" : undefined}>{nome}</a>);
  }
  return <nav className="menu-loja" aria-label="Menu da equipe">
    <div className="atalhos"><strong className="grupo-menu">Atendimento</strong>{links(atendimento)}
      <button className="mais-menu" aria-expanded={aberto} aria-controls="outras-areas"
        onClick={() => alternar(!aberto)}>Mais <span aria-hidden="true">{aberto ? "−" : "+"}</span></button>
    </div>
    <div id="outras-areas" className={aberto ? "outras aberto" : "outras"}>
      <strong className="grupo-menu">Consultas</strong>{links(consultas)}
      <strong className="grupo-menu">Gestão</strong>{links(gestao)}
      <Form action="/equipe/sair"><button className="texto">Sair da conta</button></Form>
    </div>
  </nav>;
}

function App() {
  return (
    <div className={equipe ? "estrutura-equipe" : "estrutura-publica"}>
      <a className="pular-conteudo" href="#conteudo">Ir para o conteúdo</a>
      <header className="topo-loja"><div className="marca">
        <img src={estado.loja.logo} alt="" /><span>{estado.loja.nome}</span>
      </div></header>
      {equipe && <Navegacao/>}
      <main id="conteudo" tabIndex="-1">
        {estado.mensagens.map((m, n) => (
          <p key={n} className="aviso" role="alert">
            {m}
          </p>
        ))}
        <Pagina {...estado.dados} />
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")).render(<App />);
