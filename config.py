# -*- coding: utf-8 -*-
"""Configuração de ambiente: separa desenvolvimento (SQLite) de produção (Supabase)."""
import datetime
import os
from zoneinfo import ZoneInfo

import streamlit as st

FUSO_LOJA = ZoneInfo("America/Sao_Paulo")


def em_desenvolvimento():
    """True somente quando APP_ENV=dev. Sem a variável, o app assume produção."""
    return os.getenv("APP_ENV", "").strip().lower() == "dev"


def ler_segredo(secao):
    """Lê uma seção do secrets.toml. Devolve None se ela (ou o arquivo) não existir."""
    try:
        return st.secrets[secao]
    except (KeyError, FileNotFoundError):
        return None


def hoje_na_loja():
    """Data atual no fuso da loja (o servidor na nuvem usa UTC)."""
    return datetime.datetime.now(FUSO_LOJA).date()
