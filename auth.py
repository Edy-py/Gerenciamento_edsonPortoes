# -*- coding: utf-8 -*-
import bcrypt
import streamlit as st

from config import em_desenvolvimento, ler_segredo


@st.cache_resource
def _usuarios_dev():
    """Contas de teste. Só existem com APP_ENV=dev, que também força o banco SQLite."""
    def gerar(senha):
        return bcrypt.hashpw(senha.encode('utf-8'), bcrypt.gensalt(4)).decode()

    return {
        "admin": {"role": "admin", "senha_hash": gerar("admin")},
        "visitante": {"role": "viewer", "senha_hash": gerar("visitante")},
    }


def carregar_usuarios():
    """Usuários vêm da seção [usuarios] dos Secrets, nunca do código."""
    if em_desenvolvimento():
        return _usuarios_dev()
    return ler_segredo("usuarios") or {}


def autenticar(usuario, senha, usuarios):
    """Devolve o cargo do usuário, ou None se as credenciais forem inválidas."""
    if usuario not in usuarios:
        return None
    dados = usuarios[usuario]
    try:
        valido = bcrypt.checkpw(senha.encode('utf-8'), dados["senha_hash"].encode('utf-8'))
    except (KeyError, ValueError):  # hash ausente/malformado ou senha acima de 72 bytes
        return None
    if not valido:
        return None
    return "admin" if dados.get("role") == "admin" else "viewer"


def login():
    if "auth" not in st.session_state:
        st.session_state.auth = False
        st.session_state.role = None

    if not st.session_state.auth:
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            st.markdown("### 🔐 Acesso Seguro - Edson Portões")
            usuarios = carregar_usuarios()
            if not usuarios:
                st.error("Nenhum usuário configurado. Defina [usuarios] nos Secrets.")
                return False

            u = st.text_input("Usuário").lower().strip()
            p = st.text_input("Senha", type="password")

            if st.button("Entrar", width="stretch", type="primary"):
                role = autenticar(u, p, usuarios)
                if role:
                    st.session_state.auth = True
                    st.session_state.role = role
                    st.rerun()
                else:
                    st.error("Usuário ou senha incorretos.")
        return False
    return True


def logout():
    st.sidebar.markdown("---")
    st.sidebar.write(f"Sessão: **{st.session_state.role.upper()}**")
    if st.sidebar.button("🚪 Sair", width="stretch"):
        st.session_state.clear()
        st.rerun()
