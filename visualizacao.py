# -*- coding: utf-8 -*-
import streamlit as st
import pandas as pd
import plotly.express as px
from config import hoje_na_loja
from database import get_session, Estoque, Vendas
from utils import format_currency

def render_alerta_reposicao(estoque):
    """Resumo em uma linha; a lista completa só aparece ao abrir."""
    criticos = sorted((i for i in estoque if i.quantidade <= 1),
                      key=lambda i: (i.quantidade, i.nome_produto))
    if not criticos:
        return

    zerados = sum(i.quantidade <= 0 for i in criticos)
    titulo = (f"⚠️ REPOR ESTOQUE: {len(criticos)} produto(s) | "
              f"{zerados} sem estoque | {len(criticos) - zerados} com 1 unidade")
    with st.expander(titulo, expanded=False):
        df = pd.DataFrame([(i.nome_produto, i.quantidade,
                            "🔴 Sem estoque" if i.quantidade <= 0 else "🟠 Última unidade")
                           for i in criticos], columns=['PRODUTO', 'QTD', 'SITUAÇÃO'])
        st.dataframe(df, width="stretch", hide_index=True)

def render_grafico_estoque(estoque):
    st.subheader("Níveis de Estoque")
    if not estoque:
        st.info("Nenhum produto cadastrado no estoque para exibir o gráfico.")
        return

    # Zerados não formam barra: ficam na lista de reposição, no topo da tela
    disponiveis = [i for i in estoque if i.quantidade > 0]
    if len(disponiveis) < len(estoque):
        st.caption(f"{len(estoque) - len(disponiveis)} produto(s) sem estoque aparecem em REPOR ESTOQUE, no topo.")
    if not disponiveis:
        return

    df = pd.DataFrame([(i.nome_produto, i.quantidade) for i in disponiveis], columns=['Produto', 'Qtd'])
    df = df.sort_values(['Qtd', 'Produto'], ascending=[False, True])
    df['Status'] = df['Qtd'].apply(lambda q: 'Baixo (até 5)' if q <= 5 else 'Ok')

    fig = px.bar(df, x='Qtd', y='Produto', color='Status', orientation='h', text='Qtd',
                 color_discrete_map={'Ok': '#0CA30C', 'Baixo (até 5)': '#FAB219'},
                 category_orders={'Produto': df['Produto'].tolist()})
    fig.update_traces(textposition='outside', cliponaxis=False, textfont_color='#000000',
                      hovertemplate='%{y}: %{x} un.<extra></extra>')
    # O número ao lado da barra substitui o eixo; sem zoom para não travar a rolagem
    fig.update_xaxes(visible=False, fixedrange=True)
    fig.update_yaxes(title=None, fixedrange=True, automargin=True, tickfont_color='#000000')
    altura = 28 * len(df) + 60
    fig.update_layout(height=altura, bargap=0.35, dragmode=False,
                      margin=dict(l=0, r=40, t=40, b=10),
                      legend=dict(title=None, orientation='h', x=0, xref='container', y=1, yref='container', yanchor='top'))
    with st.container(height=520 if altura > 520 else "content", border=False):
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

def render_dashboard(readonly=False):
    session = get_session()
    
    # Alertas de Reposição
    estoque = session.query(Estoque).all()
    render_alerta_reposicao(estoque)

    col1, col2, col3, col4 = st.columns(4)
    
    vendas = session.query(Vendas).all()

    if vendas:
        df_v = pd.DataFrame([(v.nome_prod, v.qtd_vendida, v.lucro, v.data) for v in vendas], 
                             columns=['Produto', 'Qtd', 'Lucro', 'Data'])
        
        df_v['Data'] = pd.to_datetime(df_v['Data'], format='%d/%m/%Y', errors='coerce')
        
        (col1 if readonly else col2).metric("Produto Mais Vendido", df_v.groupby('Produto')['Qtd'].sum().idxmax(), border=True, height="stretch")

        if not readonly:
            col1.metric("Total de Vendas (Qtd)", len(vendas), border=True, height="stretch")
            col3.metric("Lucro Acumulado", format_currency(df_v['Lucro'].sum()), border=True, height="stretch")
        
        # produto mais vendido do mes
        hoje = hoje_na_loja()
        mes_atual = hoje.month
        ano_atual = hoje.year
        
        df_mes = df_v[(df_v['Data'].dt.month == mes_atual) & (df_v['Data'].dt.year == ano_atual)]
        if not df_mes.empty:
            mais_vendido_mes = df_mes.groupby('Produto')['Qtd'].sum().idxmax()
        else:
            mais_vendido_mes = "Sem vendas"

        if not readonly:
            msg = f"Mais vendido do mês {mes_atual}"
            col4.metric(msg, mais_vendido_mes, border=True, height="stretch")

    else:
        col1.metric("Total de Vendas", 0, border=True, height="stretch")
        col2.metric("Produto Mais Vendido", "-", border=True, height="stretch")
        col3.metric("Lucro Acumulado", "R$ 0,00", border=True, height="stretch")

    render_grafico_estoque(estoque)

    session.close()
