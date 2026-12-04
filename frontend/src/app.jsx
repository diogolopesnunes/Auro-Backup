import {Balcao} from "./Balcao";
import {Caixa} from "./Caixa";
import React, {useState} from "react";
import { createRoot } from "react-dom/client";
import Cliente from "./Cliente";
import { Pessoas, Ganhos } from "./Gestao";
import { Login, Comandas, Detalhe, Produtos, Acesso } from "./Equipe";
import { estado, Form } from "./ui";
const paginas = {
  administradores: Pessoas, ganhos: Ganhos,
  balcao: Balcao, caixa: Caixa, cliente: Cliente,
  login: Login,
  comandas: Comandas,
  detalhe: Detalhe,
  produtos: Produtos,
  acesso: Acesso,
  erro: ({ mensagem }) => <p role="alert">{mensagem}</p>,
};
const Pagina = paginas[estado.pagina];
const equipe = [
  "comandas",
  "detalhe",
  "produtos",
  "acesso",
  "administradores", "ganhos", "caixa", "balcao",
].includes(estado.pagina);
const atendimento = [
  ["comandas", "Comandas", "/equipe"],
  ["balcao", "Venda rápida", "/equipe/balcao"],
  ["caixa", "Caixa", "/equipe/caixa"],
];
const consultas = [
  ["historico", "Histórico", "/equipe?historico=1"],
  ["produtos", "Produtos", "/equipe/produtos"],
];
const gestao = [
  ["ganhos", "Ganhos", "/equipe/ganhos"],
  ["administradores", "Equipe", "/equipe/pessoas"],
];

function secaoAtual() {
  if (estado.pagina === "comandas" && estado.dados.historico) return "historico";
  if (estado.pagina === "detalhe") return estado.dados.c.situacao === "Aberta" ? "comandas" : "historico";
  if (estado.pagina === "acesso") return "comandas";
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
      {estado.administrador && <><strong className="grupo-menu">Administração</strong>{links(gestao)}</>}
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
