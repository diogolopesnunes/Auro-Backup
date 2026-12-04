"""Identidade pública desta instalação. Credenciais ficam fora da configuração visual."""
import os
import re
from urllib.parse import urlsplit


def cor(chave, padrao):
    valor = os.getenv(chave, "").strip()
    return valor if re.fullmatch(r"#[0-9a-fA-F]{6}", valor) else padrao


def imagem(chave, padrao):
    valor = os.getenv(chave, "").strip()
    try:
        url = urlsplit(valor)
        if url.scheme == "https" and url.hostname and not url.username and not url.password:
            return valor
    except ValueError:
        pass
    return padrao


def identidade():
    nome = os.getenv("LOJA_NOME", "").strip() or "Cervejaria Auro"
    logo = imagem("LOJA_LOGO_URL", "/marca/logo_escura.png")
    return dict(nome=nome, logo=logo, icone=imagem("LOJA_ICONE_URL", logo if logo.startswith("https:") else "/marca/logo_favicon.png"),
                primaria=cor("LOJA_COR_PRIMARIA", "#146e37"), texto=cor("LOJA_COR_TEXTO", "#173b26"),
                fundo=cor("LOJA_COR_FUNDO", "#f5f7f2"))
