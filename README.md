# Edson Portões: Sistema de Gestão

[![Testes](https://github.com/Edy-py/Gerenciamento_edsonPortoes/actions/workflows/testes.yml/badge.svg)](https://github.com/Edy-py/Gerenciamento_edsonPortoes/actions/workflows/testes.yml)

Sistema web de estoque e vendas usado no dia a dia da **Edson Portões**, uma oficina familiar de fabricação, instalação e manutenção de portões. Ele substituiu o controle manual: a venda baixa o estoque, calcula o lucro e fica registrada no histórico em uma única operação.

![Painel com indicadores e níveis de estoque](midia/capturas/visualizacao.png)

<details>
<summary><b>Ver as telas de estoque e vendas</b></summary>

![Tela de estoque](midia/capturas/estoque.png)
![Tela de vendas](midia/capturas/vendas.png)

</details>

*As capturas usam dados fictícios.*

## Funcionalidades

| Módulo | O que faz |
|---|---|
| **Visualização** | Total de vendas, lucro acumulado, produto mais vendido (geral e do mês), lista de reposição e gráfico de níveis de estoque |
| **Estoque** | Cadastro e edição de produtos, busca, total investido e exportação em CSV |
| **Vendas** | Carrinho com vários itens, preço ajustável, histórico com filtro por período, estorno e exportação em CSV |
| **Acesso** | Login com dois perfis: administrador e visitante (somente leitura, sem vendas, custos ou lucro) |

## Tecnologias

- **Python** e **Streamlit** na interface
- **PostgreSQL (Supabase)** em produção e **SQLite** em desenvolvimento
- **SQLAlchemy** com **psycopg 3** no acesso a dados
- **Pandas** e **Plotly** na análise e nos gráficos
- **bcrypt** nas senhas
- **pytest** e **GitHub Actions** nos testes

## Rodar no seu computador

Requer Python 3.11 ou mais recente. Não precisa de conta no Supabase.

```bash
git clone https://github.com/Edy-py/Gerenciamento_edsonPortoes.git
cd Gerenciamento_edsonPortoes
python -m venv venv
venv\Scripts\activate          # Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
python scripts/dev.py
```

O comando cria um banco local com dados fictícios. Entre com `admin` / `admin` ou `visitante` / `visitante`. Essas contas só existem no modo de desenvolvimento.

> **Atenção:** `streamlit run main.py` usa o banco configurado em `.streamlit/secrets.toml`, que pode ser o de produção. Para testar, use sempre `python scripts/dev.py`.

### Testes

```bash
pip install -r requirements-dev.txt
pytest
```

Os testes cobrem as regras de venda e estorno, a autenticação, a separação entre ambientes e o uso do app do login à venda. Eles rodam somente em SQLite.

## Arquitetura

```mermaid
flowchart LR
    main[main.py] --> auth[auth.py]
    main --> telas[visualizacao.py<br/>estoque.py<br/>vendas.py]
    telas --> servicos[servicos.py<br/>regras de negócio]
    telas --> database[database.py]
    servicos --> modelos[modelos.py]
    database --> modelos
    database -->|produção| pg[(PostgreSQL<br/>Supabase)]
    database -->|APP_ENV=dev| lite[(SQLite)]
```

```text
main.py            Entrada do app, identidade visual e navegação
auth.py            Login e perfis de acesso
config.py          Ambiente, leitura dos Secrets e fuso horário da loja
database.py        Conexão com o banco
modelos.py         Tabelas
servicos.py        Regras de estoque, venda e estorno
estoque.py, vendas.py, visualizacao.py   Telas
utils.py           Moeda, texto e avisos
alterar_senhas.ps1 Troca de senhas no Windows
scripts/           Ambiente de desenvolvimento e geração de usuários
tests/             Testes automatizados
```

## Decisões técnicas

- **Venda atômica:** itens da venda e baixa no estoque são gravados na mesma transação. Se algo falha, nada é salvo.
- **Sem venda acima do estoque:** a quantidade é conferida ao montar o carrinho e de novo ao finalizar, já com o estoque travado.
- **Vendas simultâneas:** as linhas do estoque são travadas com `SELECT ... FOR UPDATE`, para que duas vendas ao mesmo tempo não percam uma baixa.
- **Pooler do Supabase:** no modo transação (porta 6543), a conexão real muda entre transações. Por isso os prepared statements automáticos do psycopg 3 ficam desativados.
- **Desenvolvimento isolado:** com `APP_ENV=dev`, o app ignora os Secrets e recusa qualquer banco que não seja SQLite.
- **Fuso horário:** o servidor usa UTC. As datas são calculadas no horário de Brasília, para que vendas feitas à noite não caiam no dia seguinte.

## Publicação

1. Defina as senhas. Somente os hashes são salvos, em arquivos ignorados pelo Git:
   - **Windows:** `powershell -ExecutionPolicy Bypass -File .\alterar_senhas.ps1`
   - **Linux/macOS:** `python scripts/gerar_usuarios.py`
2. No Streamlit Cloud, abra **Settings > Secrets**, preencha o `[database]` conforme [`.streamlit/secrets.toml.example`](.streamlit/secrets.toml.example) e cole abaixo o conteúdo de `segredos/secrets_streamlit.txt`.
3. Publique o app apontando para `main.py`.

Sem usuários ou banco configurados, o app bloqueia o acesso em vez de usar valores padrão.

## Autor

**Edílson Alves da Silva (Edy)**, estudante de Ciência da Computação na Universidade Federal de Catalão (UFCAT)

[LinkedIn](https://www.linkedin.com/in/edy-py) · [Instagram](https://www.instagram.com/edy_python/) · [App em produção](https://gerenciamentoedsonportoes.streamlit.app/) (acesso restrito)
