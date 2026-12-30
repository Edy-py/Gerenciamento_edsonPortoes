import datetime

import bcrypt
import pytest

import config
import database
from auth import autenticar
from utils import clean_text, format_currency, parse_currency

USUARIOS = {
    "ana": {"role": "admin", "senha_hash": bcrypt.hashpw(b"segredo1", bcrypt.gensalt(4)).decode()},
    "leo": {"senha_hash": bcrypt.hashpw(b"segredo2", bcrypt.gensalt(4)).decode()},
    "quebrado": {"role": "admin", "senha_hash": "nao-e-um-hash"},
}


@pytest.mark.parametrize("usuario,senha,esperado", [
    ("ana", "segredo1", "admin"),
    ("leo", "segredo2", "viewer"),  # sem role: menor privilégio
    ("ana", "errada", None),
    ("ana", "x" * 100, None),
    ("ninguem", "segredo1", None),
    ("quebrado", "qualquer", None),
])
def test_autenticar(usuario, senha, esperado):
    assert autenticar(usuario, senha, USUARIOS) == esperado


def test_desenvolvimento_recusa_banco_que_nao_seja_sqlite(monkeypatch):
    monkeypatch.setenv("DEV_DATABASE_URL", "postgresql://u:p@host/db")
    with pytest.raises(RuntimeError):
        database.url_desenvolvimento()


def test_producao_e_o_padrao(monkeypatch):
    monkeypatch.delenv("APP_ENV")
    assert config.em_desenvolvimento() is False


@pytest.mark.parametrize("prefixo", ["postgres", "postgresql", "postgresql+psycopg"])
def test_url_usa_psycopg3_e_preserva_senha(prefixo):
    url = database.normalizar_url(f"{prefixo}://u:p%40ss@host:6543/db")
    assert url.drivername == "postgresql+psycopg"
    assert (url.password, url.port) == ("p@ss", 6543)
    assert database.criar_engine_producao(f"{prefixo}://u:p@host/db").dialect.driver == "psycopg"


def test_data_usa_fuso_da_loja(monkeypatch):
    class Relogio(datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 5, 1, 1, 0, tzinfo=datetime.timezone.utc).astimezone(tz)

    monkeypatch.setattr(config.datetime, "datetime", Relogio)
    assert config.hoje_na_loja() == datetime.date(2026, 4, 30)


@pytest.mark.parametrize("valor", [0.0, 0.5, 1234.56, 1000000.0])
def test_moeda_ida_e_volta(valor):
    assert parse_currency(format_currency(valor)) == valor


def test_moeda_e_texto():
    assert format_currency(1234.5) == "R$ 1.234,50"
    assert parse_currency("abc") == 0.0
    assert clean_text("  portão ") == "PORTAO"
