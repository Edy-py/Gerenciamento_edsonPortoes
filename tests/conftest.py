import os

# Definido antes de qualquer import do app: garante que os testes nunca leem o Supabase
os.environ["APP_ENV"] = "dev"
os.environ["DEV_DATABASE_URL"] = "sqlite://"

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from modelos import Base, Estoque


@pytest.fixture
def session():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        s.add(Estoque(nome_produto="MOTOR", quantidade=5,
                      preco_custo="R$ 100,00", preco_venda_un="R$ 150,00"))
        s.commit()
        yield s
