"""Executa o app inteiro (login, abas e venda) sem navegador."""
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from modelos import Estoque, Vendas


@pytest.fixture
def banco(monkeypatch, tmp_path):
    monkeypatch.setenv("DEV_DATABASE_URL", f"sqlite:///{(tmp_path / 'app.db').as_posix()}")
    st.cache_resource.clear()
    import database
    s = database.get_session()
    s.add_all([
        Estoque(nome_produto="MOTOR (1/4)", quantidade=5, preco_custo="R$ 100,00", preco_venda_un="R$ 150,00"),
        Estoque(nome_produto="NEGATIVO", quantidade=-1, preco_custo="R$ 1,00", preco_venda_un="R$ 2,00"),
        # Primeiro dia <= 12 e segundo > 12: quebrava a leitura de datas do painel
        Vendas(nome_prod="MOTOR (1/4)", qtd_vendida=1, preco_venda_total="R$ 150,00", data="05/04/2026", lucro=50.0),
        Vendas(nome_prod="MOTOR (1/4)", qtd_vendida=1, preco_venda_total="R$ 150,00", data="22/04/2026", lucro=50.0),
    ])
    s.commit()
    yield s
    s.close()
    s.get_bind().dispose()
    st.cache_resource.clear()


def campo(lista, rotulo):
    return next(w for w in lista if w.label.startswith(rotulo))


def entrar(usuario, senha):
    at = AppTest.from_file("../main.py", default_timeout=30).run()
    campo(at.text_input, "Usuário").input(usuario)
    campo(at.text_input, "Senha").input(senha)
    campo(at.button, "Entrar").click().run()
    assert not at.exception
    return at


def test_senha_errada_nao_entra(banco):
    at = entrar("admin", "errada")
    assert not at.tabs
    assert at.error[0].value == "Usuário ou senha incorretos."


def test_admin_vende_e_estorna(banco):
    at = entrar("admin", "admin")
    campo(at.button, "➕ Adicionar").click().run()
    campo(at.button, "✅ Finalizar").click().run()
    assert not at.exception
    assert at.session_state.carrinho == []
    banco.expire_all()
    assert banco.query(Vendas).count() == 3
    assert banco.get(Estoque, 1).quantidade == 4

    campo(at.number_input, "Informe o ID").set_value(3)
    campo(at.button, "Confirmar Estorno").click().run()
    assert not at.exception
    banco.expire_all()
    assert banco.query(Vendas).count() == 2
    assert banco.get(Estoque, 1).quantidade == 5


def test_edicao_abre_com_estoque_negativo_e_busca_aceita_simbolos(banco):
    at = entrar("admin", "admin")
    campo(at.text_input, "Buscar").input("motor (").run()
    assert not at.exception
    at.radio[0].set_value("Atualizar por ID").run()
    campo(at.number_input, "Digite o ID").set_value(2).run()
    assert not at.exception
    assert campo(at.number_input, "Nova Qtd").value == -1


def test_visitante_nao_ve_custo_lucro_nem_acoes(banco):
    at = entrar("visitante", "visitante")
    colunas = {c for tabela in at.dataframe for c in tabela.value.columns}
    assert "PRODUTO" in colunas and "Valor Total" in colunas
    assert not colunas & {"CUSTO UN.", "Lucro"}
    assert not any("Investido" in m.label or "Lucro" in m.label for m in at.metric)
    assert [b.label for b in at.button] == ["🚪 Sair"]


def test_producao_sem_usuarios_configurados_bloqueia_acesso(banco, monkeypatch):
    import auth
    monkeypatch.setattr(auth, "em_desenvolvimento", lambda: False)
    monkeypatch.setattr(auth, "ler_segredo", lambda secao: None)
    at = AppTest.from_file("../main.py", default_timeout=30).run()
    assert not at.tabs and not at.button
    assert "Nenhum usuário configurado" in at.error[0].value
