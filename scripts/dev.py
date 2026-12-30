# -*- coding: utf-8 -*-
"""Abre o app em desenvolvimento: SQLite local com dados fictícios, sem tocar na loja.

Uso: python scripts/dev.py
"""
import datetime
import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
os.chdir(RAIZ)
os.environ["APP_ENV"] = "dev"

from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from config import hoje_na_loja  # noqa: E402
from database import url_desenvolvimento  # noqa: E402
from modelos import Base, Estoque, Vendas  # noqa: E402
from utils import format_currency  # noqa: E402

# nome, quantidade, custo, venda
PRODUTOS = [
    ("MOTOR DESLIZANTE", 8, 380.0, 620.0),
    ("MOTOR BASCULANTE", 4, 420.0, 690.0),
    ("CONTROLE REMOTO", 25, 18.0, 45.0),
    ("PLACA CENTRAL", 6, 75.0, 140.0),
    ("CREMALHEIRA 1M", 14, 12.0, 28.0),
    ("ROLDANA", 1, 22.0, 48.0),
    ("FOTOCELULA", 0, 35.0, 79.0),
]
# índice do produto, quantidade, dias atrás
VENDAS = [(0, 1, 65), (2, 3, 48), (4, 6, 40), (1, 1, 31), (2, 4, 20), (3, 1, 9), (5, 2, 3), (2, 2, 0)]


def semear(session):
    """Preenche o banco só se ele estiver vazio."""
    if session.query(Estoque).first() or session.query(Vendas).first():
        return
    for nome, qtd, custo, venda in PRODUTOS:
        session.add(Estoque(nome_produto=nome, quantidade=qtd,
                            preco_custo=format_currency(custo),
                            preco_venda_un=format_currency(venda)))
    for indice, qtd, dias in VENDAS:
        nome, _, custo, venda = PRODUTOS[indice]
        data = hoje_na_loja() - datetime.timedelta(days=dias)
        session.add(Vendas(nome_prod=nome, qtd_vendida=qtd,
                           preco_venda_total=format_currency(venda * qtd),
                           data=data.strftime("%d/%m/%Y"), lucro=(venda - custo) * qtd))
    session.commit()


if __name__ == "__main__":
    engine = create_engine(url_desenvolvimento())
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        semear(session)
    engine.dispose()
    print("Modo desenvolvimento | admin / admin | visitante / visitante")
    try:
        sys.exit(subprocess.call([sys.executable, "-m", "streamlit", "run", "main.py", *sys.argv[1:]]))
    except KeyboardInterrupt:
        pass
