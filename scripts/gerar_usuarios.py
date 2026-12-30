# -*- coding: utf-8 -*-
"""Define as senhas do sistema e salva somente os hashes, em arquivos fora do Git.

Uso no Windows: .\\alterar_senhas.ps1
Outros sistemas: python scripts/gerar_usuarios.py
"""
import getpass
import os
import re
import tomllib
from pathlib import Path

import bcrypt

RAIZ = Path(__file__).resolve().parent.parent
CARGOS = ("admin", "viewer")


def bloco(usuario, role, senha_hash):
    return f'[usuarios.{usuario}]\nrole = "{role}"\nsenha_hash = "{senha_hash}"\n'


def gerar_hash(senha):
    return bcrypt.hashpw(senha.encode("utf-8"), bcrypt.gensalt()).decode()


def usuario_valido(usuario):
    return re.fullmatch(r"[a-z0-9_-]+", usuario) is not None


def ler_lista(caminho):
    """Lê linhas 'usuario,cargo'. Devolve {} se o arquivo não existir."""
    if not caminho.exists():
        return {}
    lista = {}
    for linha in caminho.read_text(encoding="utf-8-sig").splitlines():
        if not linha.strip() or linha.startswith("#"):
            continue
        usuario, _, role = (parte.strip().lower() for parte in linha.partition(","))
        if not usuario_valido(usuario) or role not in CARGOS:
            raise SystemExit(f"Linha inválida em {caminho.name}: {linha}")
        lista[usuario] = role
    return lista


def perguntar_lista():
    lista = {}
    print("Informe os usuários. Deixe em branco para terminar.\n")
    while usuario := input("Usuário: ").strip().lower():
        if not usuario_valido(usuario):
            print("Use apenas letras sem acento, números, _ ou -.\n")
            continue
        admin = input("É administrador? (s/N): ").strip().lower() == "s"
        lista[usuario] = "admin" if admin else "viewer"
    return lista


def pedir_senha(usuario, role, hash_atual):
    """Devolve o hash da nova senha, ou o atual se o usuário só apertar Enter."""
    dica = " (Enter mantém a atual)" if hash_atual else ""
    while True:
        senha = getpass.getpass(f"Nova senha de {usuario} [{role}]{dica}: ")
        if not senha and hash_atual:
            return hash_atual
        if not 8 <= len(senha.encode("utf-8")) <= 72:
            print("  A senha precisa ter de 8 a 72 caracteres.")
        elif senha != getpass.getpass("  Repita a senha: "):
            print("  As senhas não conferem. Tente de novo.")
        else:
            return gerar_hash(senha)


def trocar_usuarios(texto, blocos):
    """Substitui só as seções [usuarios...] e preserva o restante do arquivo."""
    mantidas, em_usuarios = [], False
    for linha in texto.splitlines():
        if linha.lstrip().startswith("["):
            em_usuarios = re.match(r"\s*\[\s*usuarios\s*[.\]]", linha) is not None
        if not em_usuarios:
            mantidas.append(linha)
    novo = "\n".join(mantidas).rstrip() + "\n\n" + blocos

    antes, depois = tomllib.loads(texto), tomllib.loads(novo)
    antes.pop("usuarios", None)
    depois.pop("usuarios", None)
    if antes != depois:
        raise SystemExit("Não consegui preservar o secrets.toml. Nada foi alterado.")
    return novo.lstrip()


def salvar(caminho, texto):
    """Grava em arquivo temporário e troca, para nunca deixar o original pela metade."""
    caminho.parent.mkdir(exist_ok=True)
    temporario = caminho.with_name(caminho.name + ".tmp")
    temporario.write_text(texto, encoding="utf-8")
    os.replace(temporario, caminho)


def main(raiz=RAIZ):
    secrets = raiz / ".streamlit" / "secrets.toml"
    saida = raiz / "segredos" / "secrets_streamlit.txt"
    texto = secrets.read_text(encoding="utf-8-sig") if secrets.exists() else ""
    atuais = tomllib.loads(texto).get("usuarios", {})

    lista = ler_lista(raiz / "segredos" / "usuarios.csv") or perguntar_lista()
    if not lista:
        raise SystemExit("Nenhum usuário informado. Nada foi alterado.")

    print("\nA senha não aparece enquanto você digita.\n")
    blocos = "\n".join(
        bloco(usuario, role, pedir_senha(usuario, role, atuais.get(usuario, {}).get("senha_hash")))
        for usuario, role in lista.items()
    )

    novo = trocar_usuarios(texto, blocos)
    salvar(secrets, novo)
    salvar(saida, blocos)

    print("\nPronto! Foram salvos somente os hashes, em arquivos que não vão para o GitHub:")
    print(f"  {secrets}\n  {saida}")
    print("\nFalta só o Streamlit Cloud (Settings > Secrets):")
    print("  1. Mantenha o [database] que já está lá.")
    print("  2. Abaixo dele, cole o conteúdo de segredos/secrets_streamlit.txt,")
    print("     no lugar dos blocos [usuarios...] antigos, se houver.")
    print("  3. Salve e só depois faça o push.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        raise SystemExit("\nCancelado. Nada foi alterado.")
