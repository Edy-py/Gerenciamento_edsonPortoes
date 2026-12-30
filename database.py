# -*- coding: utf-8 -*-
import logging
import os

import streamlit as st
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from config import em_desenvolvimento, ler_segredo
from modelos import Base, Estoque, Vendas  # noqa: F401 (reexportados para as telas)

logger = logging.getLogger(__name__)

URL_DEV_PADRAO = "sqlite:///dev_edson.db"


def url_desenvolvimento():
    """URL do banco de testes. Recusa qualquer coisa que não seja SQLite."""
    url = os.getenv("DEV_DATABASE_URL", URL_DEV_PADRAO)
    if not url.startswith("sqlite"):
        raise RuntimeError("Em desenvolvimento só é permitido usar SQLite.")
    return url


def normalizar_url(url):
    """Usa explicitamente o driver psycopg 3, seja qual for o prefixo informado."""
    # make_url não aceita "postgres://" como dialeto na hora de conectar
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)
    url = make_url(url)
    if url.drivername == "postgresql":
        url = url.set(drivername="postgresql+psycopg")
    return url


def criar_engine_producao(db_url):
    url = normalizar_url(db_url)
    # O pooler do Supabase (porta 6543, modo transação) troca a conexão real entre
    # transações, então prepared statements automáticos do psycopg 3 podem falhar.
    connect_args = {"prepare_threshold": None} if url.drivername == "postgresql+psycopg" else {}
    return create_engine(
        url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
        pool_recycle=1800,
        connect_args=connect_args,
    )


@st.cache_resource
def get_engine():
    if em_desenvolvimento():
        eng = create_engine(url_desenvolvimento())
        Base.metadata.create_all(eng)
        return eng

    segredo = ler_segredo("database")
    if not segredo or "url" not in segredo:
        st.error("❌ Banco de dados não configurado. Defina [database] url nos Secrets.")
        st.stop()

    try:
        eng = criar_engine_producao(segredo["url"])
        Base.metadata.create_all(eng)
        return eng
    except Exception:
        # O detalhe vai só para o log: a mensagem do driver expõe host e usuário.
        logger.exception("Falha ao conectar ao banco de dados")
        st.error("❌ Não foi possível conectar ao banco de dados. Tente novamente em instantes.")
        st.stop()


def get_session():
    return sessionmaker(bind=get_engine())()
