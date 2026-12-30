import pytest

import servicos
from modelos import Estoque, Vendas
from servicos import (ErroNegocio, atualizar_produto, cadastrar_produto,
                      estornar_venda, registrar_venda)


def item(qtd=2, produto="MOTOR"):
    return {"produto": produto, "qtd": qtd, "preco": 150.0, "subtotal": 150.0 * qtd, "custo_un": 100.0}


def estoque(session, nome="MOTOR"):
    return session.query(Estoque).filter_by(nome_produto=nome).one().quantidade


def test_venda_baixa_estoque_e_calcula_lucro(session):
    registrar_venda(session, [item(2), item(1)])
    vendas = session.query(Vendas).order_by(Vendas.id).all()
    assert estoque(session) == 2
    assert [v.lucro for v in vendas] == [100.0, 50.0]
    assert vendas[0].preco_venda_total == "R$ 300,00"


def test_venda_soma_linhas_repetidas_ao_verificar_estoque(session, monkeypatch):
    chamadas = []
    monkeypatch.setattr(servicos, "verificar_estoque", lambda *a: chamadas.append(a))
    registrar_venda(session, [item(2), item(1)])
    assert chamadas == [("MOTOR", 5, 3)]


def test_venda_recusada_nao_grava_nada(session, monkeypatch):
    cadastrar_produto(session, "Controle", 5, 10, 20)

    def recusar_motor(nome, *_):
        if nome == "MOTOR":
            raise ErroNegocio("sem estoque")

    monkeypatch.setattr(servicos, "verificar_estoque", recusar_motor)
    with pytest.raises(ErroNegocio):
        registrar_venda(session, [item(1, "CONTROLE"), item(1)])
    assert session.query(Vendas).count() == 0
    assert estoque(session) == estoque(session, "CONTROLE") == 5


def test_venda_acima_do_estoque_e_recusada(session):
    with pytest.raises(ErroNegocio, match="disponível 5, solicitado 6"):
        registrar_venda(session, [item(3), item(3)])
    assert (session.query(Vendas).count(), estoque(session)) == (0, 5)
    registrar_venda(session, [item(5)])
    assert estoque(session) == 0


def test_carrinho_vazio(session):
    with pytest.raises(ErroNegocio):
        registrar_venda(session, [])


def test_estorno_devolve_ao_estoque_uma_unica_vez(session):
    registrar_venda(session, [item(2)])
    id_venda = session.query(Vendas).one().id
    assert estornar_venda(session, id_venda) is True
    assert estoque(session) == 5
    with pytest.raises(ErroNegocio):
        estornar_venda(session, id_venda)
    assert estoque(session) == 5


def test_estorno_avisa_quando_produto_foi_renomeado(session):
    registrar_venda(session, [item(2)])
    produto = session.query(Estoque).one()
    atualizar_produto(session, produto, "Motor novo", 3, 100, 150)
    assert estornar_venda(session, session.query(Vendas).one().id) is False


def test_cadastro_padroniza_nome_e_recusa_duplicado_ou_vazio(session):
    assert cadastrar_produto(session, " fotocélula ", 1, 10, 20) == "FOTOCELULA"
    for nome in ("Fotocelula", "  "):
        with pytest.raises(ErroNegocio):
            cadastrar_produto(session, nome, 1, 10, 20)


def test_edicao_recusa_nome_de_outro_produto(session):
    cadastrar_produto(session, "Controle", 1, 10, 20)
    motor = session.query(Estoque).filter_by(nome_produto="MOTOR").one()
    with pytest.raises(ErroNegocio):
        atualizar_produto(session, motor, "controle", 5, 100, 150)
    atualizar_produto(session, motor, "motor", 9, 100, 150)
    assert estoque(session) == 9
