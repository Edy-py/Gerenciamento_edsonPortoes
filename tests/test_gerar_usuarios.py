import tomllib

import pytest

from auth import autenticar
from scripts import gerar_usuarios as g

SECRETS = '# loja\n[database]\nurl = "postgresql://u:p%40[x]@h:6543/db"\n'


@pytest.fixture
def raiz(tmp_path):
    (tmp_path / ".streamlit").mkdir()
    (tmp_path / "segredos").mkdir()
    (tmp_path / ".streamlit/secrets.toml").write_text(SECRETS, encoding="utf-8")
    (tmp_path / "segredos/usuarios.csv").write_text("ana,admin\nleo,viewer\n", encoding="utf-8")
    return tmp_path


def executar(raiz, monkeypatch, *respostas):
    fila = iter(respostas)
    monkeypatch.setattr(g.getpass, "getpass", lambda _: next(fila))
    g.main(raiz)
    texto = (raiz / ".streamlit/secrets.toml").read_text(encoding="utf-8")
    return texto, tomllib.loads(texto)


def test_salva_hashes_e_preserva_banco(raiz, monkeypatch, capsys):
    texto, dados = executar(raiz, monkeypatch, "curta", "senha-ana", "outra", "senha-ana",
                            "senha-ana", "senha-leo", "senha-leo")
    assert texto.startswith(SECRETS)
    assert autenticar("ana", "senha-ana", dados["usuarios"]) == "admin"
    assert autenticar("leo", "senha-leo", dados["usuarios"]) == "viewer"
    colar = (raiz / "segredos/secrets_streamlit.txt").read_text(encoding="utf-8")
    assert tomllib.loads(colar) == {"usuarios": dados["usuarios"]}
    assert "senha-ana" not in texto + colar + capsys.readouterr().out


def test_enter_mantem_senha_atual(raiz, monkeypatch):
    _, antes = executar(raiz, monkeypatch, *["senha-ana"] * 2, *["senha-leo"] * 2)
    texto, depois = executar(raiz, monkeypatch, "", "nova-leo1", "nova-leo1")
    assert depois["usuarios"]["ana"] == antes["usuarios"]["ana"]
    assert autenticar("leo", "nova-leo1", depois["usuarios"]) == "viewer"
    assert texto.count("[usuarios.") == 2 and depois["database"] == antes["database"]


def test_cancelar_no_meio_nao_altera_nada(raiz, monkeypatch):
    def cancelar(_):
        raise KeyboardInterrupt

    monkeypatch.setattr(g.getpass, "getpass", cancelar)
    with pytest.raises(KeyboardInterrupt):
        g.main(raiz)
    assert (raiz / ".streamlit/secrets.toml").read_text(encoding="utf-8") == SECRETS
