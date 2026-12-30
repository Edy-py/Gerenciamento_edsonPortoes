# -*- coding: utf-8 -*-
"""Regras de negócio de estoque e vendas, sem dependência da interface."""
from collections import Counter
from contextlib import contextmanager

from config import hoje_na_loja
from modelos import Estoque, Vendas
from utils import clean_text, format_currency


class ErroNegocio(Exception):
    """Operação recusada por uma regra da loja. A mensagem é exibida ao usuário."""


@contextmanager
def transacao(session):
    """Confirma tudo ou desfaz tudo."""
    try:
        yield
        session.commit()
    except Exception:
        session.rollback()
        raise


def _travar_produto(session, nome):
    """Busca o produto com valores atuais e trava a linha até o fim da transação."""
    return (
        session.query(Estoque)
        .filter_by(nome_produto=nome)
        .populate_existing()
        .with_for_update()
        .first()
    )


def _validar_nome(session, nome, ignorar_id=None):
    nome = clean_text(nome)
    if not nome:
        raise ErroNegocio("O nome do produto é obrigatório.")
    existente = session.query(Estoque).filter_by(nome_produto=nome).first()
    if existente and existente.id != ignorar_id:
        raise ErroNegocio("⚠️ Produto já existe no sistema.")
    return nome


def cadastrar_produto(session, nome, quantidade, custo, venda):
    with transacao(session):
        nome = _validar_nome(session, nome)
        session.add(Estoque(
            nome_produto=nome,
            quantidade=quantidade,
            preco_custo=format_currency(custo),
            preco_venda_un=format_currency(venda),
        ))
    return nome


def atualizar_produto(session, produto, nome, quantidade, custo, venda):
    with transacao(session):
        nome = _validar_nome(session, nome, ignorar_id=produto.id)
        produto.nome_produto = nome
        produto.quantidade = quantidade
        produto.preco_custo = format_currency(custo)
        produto.preco_venda_un = format_currency(venda)


def verificar_estoque(produto, disponivel, solicitado):
    """Recusa vendas acima do estoque registrado."""
    if solicitado > disponivel:
        raise ErroNegocio(
            f"⚠️ Estoque insuficiente de {produto}: "
            f"disponível {max(0, disponivel)}, solicitado {solicitado}."
        )


def registrar_venda(session, itens):
    """Grava os itens do carrinho e baixa o estoque em uma única transação."""
    if not itens:
        raise ErroNegocio("O carrinho está vazio.")

    # Soma linhas repetidas do mesmo produto antes de comparar com o estoque
    totais = Counter()
    for item in itens:
        totais[item['produto']] += item['qtd']

    data = hoje_na_loja().strftime("%d/%m/%Y")
    with transacao(session):
        # Ordem fixa evita deadlock entre duas vendas simultâneas
        for nome in sorted(totais):
            produto = _travar_produto(session, nome)
            if produto:
                verificar_estoque(nome, produto.quantidade, totais[nome])
                produto.quantidade -= totais[nome]

        for item in itens:
            session.add(Vendas(
                nome_prod=item['produto'],
                qtd_vendida=item['qtd'],
                preco_venda_total=format_currency(item['subtotal']),
                data=data,
                lucro=item['subtotal'] - item['custo_un'] * item['qtd'],
            ))


def estornar_venda(session, id_venda):
    """Cancela a venda. Devolve True se os itens voltaram ao estoque."""
    with transacao(session):
        venda = session.query(Vendas).filter_by(id=id_venda).with_for_update().first()
        if not venda:
            raise ErroNegocio("ID da venda não encontrado no banco de dados.")
        produto = _travar_produto(session, venda.nome_prod)
        if produto:
            produto.quantidade += venda.qtd_vendida
        session.delete(venda)
    return produto is not None
