import sqlite3
from datetime import datetime
import streamlit as st
import pandas as pd
import plotly.express as px
from modules.ifpug_engine import (
    CARACTERISTICAS_GSC,
    CORES_FUNCAO,
    CORES_OPERACAO,
    consolidar_contagem,
    calcular_cronograma_fases,
)
from modules.ai_auditor import gerar_auditoria_apf_ia, extrair_funcoes_de_requisitos_ia
from modules.excel_exporter import gerar_excel_contagem_bytes
from modules.pdf_generator import gerar_pdf_apf_bytes

st.set_page_config(
    page_title="Function Point & Software Sizing Estimator",
    page_icon="🧩",
    layout="wide",
)

DB_TELEMETRIA = "database/telemetria_uso.db"


def init_telemetria_db():
    with sqlite3.connect(DB_TELEMETRIA) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS uso_anonimo (
                sessao_id TEXT PRIMARY KEY,
                data_hora TEXT,
                usou_ia_extracao INTEGER DEFAULT 0,
                calculou_ponta_a_ponta INTEGER DEFAULT 0,
                usou_ia_auditoria INTEGER DEFAULT 0,
                gerou_pdf_final INTEGER DEFAULT 0
            )
            """
        )


def registrar_evento_uso(campo: str):
    if "sessao_anonima_id" not in st.session_state:
        st.session_state["sessao_anonima_id"] = datetime.now().strftime("%Y%m%d%H%M%S%f")

    sid = st.session_state["sessao_anonima_id"]
    agora = datetime.now().strftime("%d/%m/%Y %H:%M")

    try:
        init_telemetria_db()
        with sqlite3.connect(DB_TELEMETRIA) as conn:
            conn.execute(
                "INSERT OR IGNORE INTO uso_anonimo (sessao_id, data_hora) VALUES (?, ?)",
                (sid, agora),
            )
            conn.execute(
                f"UPDATE uso_anonimo SET {campo} = 1, data_hora = ? WHERE sessao_id = ?",
                (agora, sid),
            )
    except Exception:
        pass


def obter_resumo_telemetria(limite: int = 15) -> pd.DataFrame:
    try:
        init_telemetria_db()
        with sqlite3.connect(DB_TELEMETRIA) as conn:
            df = pd.read_sql_query(
                f"""
                SELECT 
                    data_hora AS "Data/Hora",
                    CASE WHEN usou_ia_extracao = 1 THEN '✅' ELSE '➖' END AS "IA Escopo",
                    CASE WHEN calculou_ponta_a_ponta = 1 THEN '✅' ELSE '➖' END AS "Cálculo",
                    CASE WHEN usou_ia_auditoria = 1 THEN '✅' ELSE '➖' END AS "IA Audit",
                    CASE WHEN gerou_pdf_final = 1 THEN '✅' ELSE '➖' END AS "PDF"
                FROM uso_anonimo
                ORDER BY rowid DESC
                LIMIT {limite}
                """,
                conn,
            )
        return df
    except Exception:
        return pd.DataFrame()

st.markdown(
    """
    <style>
        .block-container { padding-top: 2.2rem; padding-bottom: 2rem; }
        .apf-rainbow {
            height: 6px;
            border-radius: 6px;
            background: linear-gradient(90deg, #0077E6 0%, #A855F7 20%, #7AC143 40%, #F37021 60%, #FBB03B 80%, #E6194B 100%);
            margin-bottom: 14px;
        }
        .apf-header {
            background: linear-gradient(135deg, #0077E6 0%, #6D28D9 100%);
            border-radius: 18px;
            padding: 20px 26px;
            margin-bottom: 18px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 14px;
            box-shadow: 0 10px 25px rgba(0, 119, 230, 0.22);
        }
        .apf-title { font-size: 24px; font-weight: 800; color: #FFFFFF; letter-spacing: 0.3px; }
        .apf-sub { font-size: 13px; color: #E0E7FF; font-weight: 600; margin-top: 4px; }
        .apf-brand { font-size: 14px; font-weight: 700; color: #0F172A; background: #FFFFFF; padding: 7px 16px; border-radius: 20px; }
        .kpi-box {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 14px;
            padding: 16px 18px;
            box-shadow: 0 4px 12px rgba(15, 23, 42, 0.05);
        }
        .kpi-lbl { font-size: 12px; font-weight: 700; color: #64748B; text-transform: uppercase; }
        .kpi-val { font-size: 26px; font-weight: 800; color: #0F172A; margin-top: 4px; }
        .kpi-sub { font-size: 12.5px; color: #475569; margin-top: 4px; }
    </style>
    <div class="apf-rainbow"></div>
    <div class="apf-header">
        <div>
            <div class="apf-title">🧩 FUNCTION POINT &amp; SOFTWARE SIZING ESTIMATOR</div>
            <div class="apf-sub">✨ Métricas IFPUG / NESMA • Engenharia de Software • Auditoria IA &amp; FinOps</div>
        </div>
        <div class="apf-brand">Missaglia's ®</div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.sidebar.markdown("## ⚙️ Parâmetros de Métricas")
valor_pf = st.sidebar.number_input(
    "💰 Valor Unitário (R$ / PF)",
    min_value=1.0,
    value=650.0,
    step=10.0,
    format="%.2f",
    help="Preço comercial cobrado por cada Ponto de Função Ajustado entregue.",
)
produtividade = st.sidebar.number_input(
    "⏱️ Produtividade (Horas / PF)",
    min_value=1.0,
    value=10.0,
    step=0.5,
    format="%.1f",
    help="Taxa de esforço da equipe por PF conforme linguagem e arquitetura.",
)
equipe = st.sidebar.number_input(
    "👥 Tamanho da Equipe (Profissionais)",
    min_value=1,
    value=4,
    step=1,
    help="Quantidade média de profissionais alocados simultaneamente.",
)

st.sidebar.divider()
st.sidebar.markdown("### 🎚️ Deflatores por Operação")
def_add = st.sidebar.slider("🟢 Inclusão (ADD)", 0.1, 1.5, 1.00, 0.05)
def_chg = st.sidebar.slider("🟠 Alteração (CHG)", 0.1, 1.5, 0.75, 0.05)
def_del = st.sidebar.slider("🔴 Exclusão (DEL)", 0.1, 1.5, 0.40, 0.05)
def_tst = st.sidebar.slider("🟡 Teste / Conversão (TST)", 0.0, 1.5, 0.50, 0.05)

deflatores = {"ADD": def_add, "CHG": def_chg, "DEL": def_del, "TST": def_tst}

with st.sidebar.expander("📅 Distribuição por Fases (%)", expanded=False):
    pct_analise = st.slider("🔵 Análise & Arquitetura (%)", 5, 50, 20, 5)
    pct_dev = st.slider("🟢 Desenvolvimento (%)", 10, 70, 45, 5)
    pct_qa = st.slider("🟠 Testes & QA (%)", 5, 50, 20, 5)
    pct_deploy = st.slider("🟣 Homologação & Deploy (%)", 5, 40, 15, 5)
    soma_pct = pct_analise + pct_dev + pct_qa + pct_deploy
    if soma_pct != 100:
        st.warning(f"⚠️ Soma atual: {soma_pct}% (ajuste para fechar 100%).")

distribuicao_fases = {
    "01. Análise & Arquitetura": pct_analise,
    "02. Desenvolvimento & Codificação": pct_dev,
    "03. Testes & Qualidade (QA)": pct_qa,
    "04. Homologação, Deploy & Gestão": pct_deploy,
}

st.sidebar.divider()
with st.sidebar.expander("📊 Telemetria de Uso (100% Anônima)", expanded=False):
    st.caption("Nenhum dado do usuário ou projeto é armazenado. Apenas indicadores de fluxo concluído:")
    df_tel = obter_resumo_telemetria(10)
    if not df_tel.empty:
        st.dataframe(df_tel, use_container_width=True, hide_index=True)
    else:
        st.caption("Nenhum uso registrado ainda.")

aba_contagem, aba_resultados, aba_help = st.tabs([
    "📝 1. Contagem & Escopo",
    "📊 2. Resultados, IA & Exportação",
    "📘 3. Guia Prático & Metodologia (Help)",
])


with aba_contagem:
    st.markdown("### 🏢 Identificação & Metodologia")
    c1, c2, c3 = st.columns(3)
    with c1:
        cliente = st.text_input("🏛️ Cliente / Organização *", placeholder="Ex: Seguradora Alfa")
        projeto = st.text_input("📁 Projeto / Demanda *", placeholder="Ex: Portal do Segurado v2")
    with c2:
        aplicacao = st.text_input("💻 Aplicação / Sistema *", placeholder="Ex: Core Apólices")
        tipo_contagem = st.selectbox(
            "📐 Tipo de Contagem",
            ["Projeto de Desenvolvimento", "Projeto de Melhoria", "Aplicação (Baseline)"],
            help="Desenvolvimento: sistema novo | Melhoria: evolução | Baseline: inventário atual.",
        )
    with c3:
        metodo = st.selectbox(
            "🎯 Método IFPUG / NESMA",
            ["Detalhada", "Estimativa", "Indicativa"],
            help="Detalhada: matriz TD x AR/TR | Estimativa: complexidade padrão | Indicativa: apenas ALI/AIE.",
        )
        c_resp, c_rev = st.columns(2)
        responsavel = c_resp.text_input("👤 Responsável", value="Ricardo Missaglia")
        revisor = c_rev.text_input("🔍 Revisor", value="Qualidade / Métricas")

    st.divider()
    st.markdown("### 📋 Planilha Interativa de Contagem")

    if "df_funcoes_apf" not in st.session_state:
        st.session_state["df_funcoes_apf"] = pd.DataFrame([
            {"Processo": "Cadastro de Clientes", "Tipo": "ALI", "Operacao": "ADD", "TD": 18, "AR_TR": 2, "Observacoes": "Tabela principal"},
            {"Processo": "Consulta Base Receita (API)", "Tipo": "AIE", "Operacao": "ADD", "TD": 12, "AR_TR": 1, "Observacoes": "Integração externa"},
            {"Processo": "Incluir / Alterar Pedido", "Tipo": "EE", "Operacao": "ADD", "TD": 14, "AR_TR": 2, "Observacoes": "Validação de regras"},
            {"Processo": "Relatório Consolidado FinOps", "Tipo": "SE", "Operacao": "CHG", "TD": 22, "AR_TR": 3, "Observacoes": "Cálculo de totalizadores"},
            {"Processo": "Pesquisar Histórico Cliente", "Tipo": "CE", "Operacao": "ADD", "TD": 10, "AR_TR": 2, "Observacoes": "Filtro simples sem cálculo"},
        ])

    with st.expander("✨ Assistente IA 1: Extrair Funções de Requisitos (Texto Livre)", expanded=False):
        st.caption("Cole a descrição funcional ou história de usuário e a IA identificará os ALIs, AIEs, EEs, SEs e CEs.")
        texto_req = st.text_area(
            "Descrição dos Requisitos / Escopo",
            placeholder="Ex: O sistema deve manter um cadastro de Fornecedores com 20 campos em 2 tabelas...",
            height=100,
        )
        col_ia1, col_ia2 = st.columns(2)
        modo_insercao = col_ia1.radio(
            "Ao extrair as funções:",
            ["Adicionar às funções atuais", "Substituir toda a planilha"],
            horizontal=True,
        )
        if col_ia2.button("🪄 Identificar & Preencher Planilha com IA", use_container_width=True):
            if not texto_req.strip():
                st.warning("⚠️ Cole ou digite a descrição dos requisitos antes de clicar.")
            else:
                with st.spinner("Analisando requisitos com Especialista IFPUG IA..."):
                    ok_ext, novos_itens = extrair_funcoes_de_requisitos_ia(texto_req)
                    if ok_ext:
                        registrar_evento_uso("usou_ia_extracao")
                        df_novos = pd.DataFrame(novos_itens)
                        if modo_insercao == "Substituir toda a planilha":
                            st.session_state["df_funcoes_apf"] = df_novos
                        else:
                            st.session_state["df_funcoes_apf"] = pd.concat(
                                [st.session_state["df_funcoes_apf"], df_novos], ignore_index=True
                            )
                        st.success(f"✅ {len(df_novos)} funções identificadas! Veja na tabela abaixo.")
                        st.rerun()
                    else:
                        st.error(novos_itens)

    st.caption("🔵 **ALI** (Arq. Lógico Interno) | 🟣 **AIE** (Arq. Interface Externa) | 🟠 **EE** (Entrada Externa) | 🟢 **SE** (Saída Externa) | 🟡 **CE** (Consulta Externa)")

    df_editado = st.data_editor(
        st.session_state["df_funcoes_apf"],
        num_rows="dynamic",
        use_container_width=True,
        column_config={
            "Processo": st.column_config.TextColumn("Processo Elementar / Grupo de Dados", width="large", required=True),
            "Tipo": st.column_config.SelectboxColumn("Tipo", options=["ALI", "AIE", "EE", "SE", "CE"], required=True),
            "Operacao": st.column_config.SelectboxColumn("Operação", options=["ADD", "CHG", "DEL", "TST"], required=True),
            "TD": st.column_config.NumberColumn("TD (Tipos Dados)", min_value=1, max_value=500, step=1, default=10),
            "AR_TR": st.column_config.NumberColumn("AR / TR", min_value=1, max_value=100, step=1, default=1),
            "Observacoes": st.column_config.TextColumn("Observações", width="medium"),
        },
        key="editor_funcoes_apf",
    )

    with st.expander("🎚️ Fator de Ajuste (14 Características Gerais de Sistema — VAF)", expanded=False):
        st.caption("Notas de **0 (Sem influência)** a **5 (Forte influência)**. Fórmula: `VAF = 0.65 + (0.01 × TDI)`.")
        col_vaf1, col_vaf2 = st.columns(2)
        notas_depois = []
        for i, caract in enumerate(CARACTERISTICAS_GSC):
            target_col = col_vaf1 if i < 7 else col_vaf2
            nota = target_col.slider(caract, min_value=0, max_value=5, value=2, key=f"gsc_depois_{i}")
            notas_depois.append(nota)

        notas_antes = list(notas_depois)
        ufpb = 0.0
        if tipo_contagem == "Projeto de Melhoria":
            ufpb = st.number_input(
                "📦 UFPB (PF Não Ajustados da Aplicação Antes da Melhoria)",
                min_value=0.0,
                value=0.0,
                step=5.0,
            )

    st.write("")
    calcular_apf = st.button("🚀 Calcular Pontos de Função & Gerar Análise Executiva", type="primary", use_container_width=True)

    if calcular_apf:
        itens_validos = df_editado.dropna(subset=["Processo", "Tipo"]).to_dict(orient="records")
        if not cliente.strip() or not projeto.strip() or not aplicacao.strip():
            st.error("⚠️ Preencha os campos obrigatórios (**Cliente**, **Projeto** e **Aplicação**) no topo desta aba.")
        elif not itens_validos:
            st.warning("⚠️ Adicione pelo menos uma função válida na planilha.")
        else:
            meta = {
                "cliente": cliente.strip(),
                "projeto": projeto.strip(),
                "aplicacao": aplicacao.strip(),
                "responsavel": responsavel.strip(),
                "revisor": revisor.strip(),
                "tipo_contagem": tipo_contagem,
                "metodo": metodo,
                "valor_pf": valor_pf,
                "produtividade": produtividade,
                "equipe": equipe,
            }

            res = consolidar_contagem(
                itens=itens_validos,
                metodo=metodo,
                tipo_contagem=tipo_contagem,
                deflatores=deflatores,
                notas_depois=notas_depois,
                notas_antes=notas_antes,
                ufpb=ufpb,
                valor_pf=valor_pf,
                produtividade_horas=produtividade,
                tamanho_equipe=equipe,
            )

            st.session_state["ultimo_resultado_apf"] = (meta, res)
            st.session_state["ultima_auditoria_ia"] = ""
            registrar_evento_uso("calculou_ponta_a_ponta")
            st.success("✅ Cálculo concluído! Clique na aba **📊 2. Resultados, IA & Exportação** acima para visualizar.")


with aba_resultados:
    if "ultimo_resultado_apf" not in st.session_state:
        st.info("👈 Preencha os dados na aba **📝 1. Contagem & Escopo** e clique em **Calcular Pontos de Função** para liberar os painéis executivos.")
    else:
        meta, res = st.session_state["ultimo_resultado_apf"]
        fases_projeto = calcular_cronograma_fases(
            res["horas_totais"], res["dias_uteis"], res["custo_total"], distribuicao_fases
        )

        st.markdown(f"### 🎯 Painel Executivo — {meta['projeto']} ({meta['cliente']})")

        k1, k2, k3, k4 = st.columns(4)
        cards = [
            (k1, "PF Ajustado Final", f"{res['pf_ajustado']} PF", f"Bruto: {res['total_pf_bruto']} PF • VAF: {res['vaf_depois']}", "#0077E6"),
            (k2, "Esforço Estimado", f"{res['horas_totais']} h", f"Produtividade: {meta['produtividade']} h/PF", "#7AC143"),
            (k3, "Prazo Estimado", f"{res['dias_uteis']} dias", f"Equipe: {meta['equipe']} profissionais", "#F37021"),
            (k4, "Investimento Total", f"R$ {res['custo_total']:,.2f}", f"Tarifa: R$ {meta['valor_pf']:,.2f} / PF", "#A855F7"),
        ]
        for col_k, tit_k, val_k, sub_k, cor_k in cards:
            with col_k:
                st.markdown(
                    f"""
                    <div class="kpi-box" style="border-top: 5px solid {cor_k};">
                        <div class="kpi-lbl">{tit_k}</div>
                        <div class="kpi-val">{val_k}</div>
                        <div class="kpi-sub">{sub_k}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        st.write("")
        tab_det, tab_fases, tab_graf, tab_ia, tab_exp = st.tabs([
            "📊 Matriz & Detalhamento",
            "📅 Cronograma por Fases",
            "🌈 Gráficos Visuais",
            "🤖 Auditoria de Métricas (IA 2)",
            "📥 Exportar Excel & PDF",
        ])

        with tab_det:
            st.dataframe(pd.DataFrame(res["itens"]), use_container_width=True, hide_index=True)

        with tab_fases:
            cols_f = st.columns(4)
            for col_f, item_f in zip(cols_f, fases_projeto):
                with col_f:
                    st.markdown(
                        f"""
                        <div class="kpi-box" style="border-left: 5px solid {item_f['Cor']};">
                            <div class="kpi-lbl">{item_f['Fase']} ({item_f['Percentual']}%)</div>
                            <div class="kpi-val">{item_f['Horas']} h</div>
                            <div class="kpi-sub">⏱️ {item_f['Dias_Uteis']} dias úteis • 💰 R$ {item_f['Investimento_BRL']:,.2f}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

            st.write("")
            df_fases = pd.DataFrame(fases_projeto).drop(columns=["Cor"])
            fig_fases = px.bar(
                df_fases,
                x="Horas",
                y="Fase",
                orientation="h",
                text="Horas",
                title="Esforço por Fase do Ciclo de Vida (Horas)",
                color="Fase",
                color_discrete_sequence=["#0077E6", "#7AC143", "#F37021", "#A855F7"],
            )
            fig_fases.update_layout(yaxis={"categoryorder": "total ascending"}, showlegend=False)
            st.plotly_chart(fig_fases, use_container_width=True)

        with tab_graf:
            g1, g2 = st.columns(2)
            df_tipos_g = pd.DataFrame([
                {"Tipo": k, "PF Local": v["PF_Local"]}
                for k, v in res["resumo_tipos"].items()
                if v["PF_Local"] > 0
            ])
            if not df_tipos_g.empty:
                fig_tipo = px.pie(
                    df_tipos_g,
                    names="Tipo",
                    values="PF Local",
                    hole=0.48,
                    title="Distribuição de PF por Tipo de Função",
                    color="Tipo",
                    color_discrete_map=CORES_FUNCAO,
                )
                g1.plotly_chart(fig_tipo, use_container_width=True)

            df_ops_g = pd.DataFrame([
                {"Operação": k, "PF Local": v["PF_Local"]}
                for k, v in res["resumo_ops"].items()
                if v["PF_Local"] > 0
            ])
            if not df_ops_g.empty:
                fig_op = px.bar(
                    df_ops_g,
                    x="Operação",
                    y="PF Local",
                    title="Pontos de Função por Operação (ADD / CHG / DEL / TST)",
                    color="Operação",
                    color_discrete_map=CORES_OPERACAO,
                    text_auto=True,
                )
                g2.plotly_chart(fig_op, use_container_width=True)

        with tab_ia:
            st.info("💡 A Auditoria IA revisa a coerência técnica entre TDs, AR/TR, tipos de função e parâmetros financeiros.")
            if not st.session_state.get("ultima_auditoria_ia"):
                if st.button("🤖 Executar Parecer Técnico com Auditor IA", type="primary"):
                    with st.spinner("Auditando contagem com Especialista IA..."):
                        ok_ia, texto_ia = gerar_auditoria_apf_ia(meta, res)
                        if ok_ia:
                            st.session_state["ultima_auditoria_ia"] = texto_ia
                            registrar_evento_uso("usou_ia_auditoria")
                            st.rerun()
                        else:
                            st.warning(texto_ia)

            if st.session_state.get("ultima_auditoria_ia"):
                st.markdown(st.session_state["ultima_auditoria_ia"])

        with tab_exp:
            st.caption("🔒 Privacidade garantida: seus arquivos são gerados em memória nesta sessão e não ficam salvos no servidor.")
            col_x, col_p = st.columns(2)

            excel_bytes = gerar_excel_contagem_bytes(meta, res)

            pdf_bytes = gerar_pdf_apf_bytes(
                meta, res, parecer_ia=st.session_state.get("ultima_auditoria_ia", "").replace("*", ""), fases=fases_projeto
            )


            slug = meta["projeto"].lower().replace(" ", "_")

            with col_x:
                st.download_button(
                    "📗 Baixar Planilha Excel (.xlsx)",
                    data=excel_bytes,
                    file_name=f"contagem_apf_{slug}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True,
                )
            with col_p:
                st.download_button(
                    "📕 Baixar Proposta Executiva (.pdf)",
                    data=pdf_bytes,
                    file_name=f"proposta_apf_{slug}.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                    on_click=registrar_evento_uso,
                    args=("gerou_pdf_final",),
                )

with aba_help:
    st.markdown("## 📘 Guia Prático: Como Usar o Sistema & Entender a APF")
    st.write("Este guia explica o passo a passo operacional da ferramenta e os fundamentos da Análise de Pontos de Função (IFPUG / NESMA).")

    with st.expander("🚀 1. Passo a Passo: Como fazer sua estimativa na prática", expanded=True):
        st.markdown(
            """
            1. **Ajuste os Parâmetros na Barra Lateral (Esquerda):**
               * Defina o **Valor Unitário (R$/PF)**, a **Produtividade (Horas/PF)** da sua equipe e o **Tamanho da Equipe**.
               * Se for um projeto de manutenção, revise os **Deflatores** (`ADD`, `CHG`, `DEL`, `TST`).
            2. **Preencha a Identificação (Aba 1):**
               * Informe *Cliente*, *Projeto*, *Aplicação* e escolha entre contagem **Detalhada** (IFPUG completo), **Estimativa** ou **Indicativa** (NESMA).
            3. **Mapeie as Funções (Manualmente ou via IA):**
               * Use o **Assistente IA 1** para colar textos de requisitos e gerar linhas automaticamente, ou edite diretamente na planilha interativa.
            4. **Calibre o Fator de Ajuste (VAF - Opcional):**
               * Abra a seção das **14 Características Gerais (GSC)** caso queira aplicar o fator de ajuste técnico (`0.65` a `1.35`).
            5. **Calcule, Audite e Exporte (Aba 2):**
               * Clique em **Calcular Pontos de Função**, navegue para a **Aba 2**, rode o **Auditor IA 2** para validar riscos e baixe a **Proposta em PDF** ou **Excel**.
            """
        )

    with st.expander("🧠 2. Arquitetura e Linguagem entram na contagem de Pontos de Função?", expanded=True):
        st.info("**Resposta curta: Não.** A Análise de Pontos de Função mede exclusivamente o **tamanho funcional** do software sob a ótica do usuário (*o que* o sistema faz), e não *como* ele é construído tecnicamente.")
        st.markdown(
            """
            * **Independência Tecnológica:** Um cadastro de clientes terá exatamente a mesma quantidade de Pontos de Função se for desenvolvido em Python, Java com microsserviços ou COBOL.
            * **Onde entra a sua Stack Tecnológica?** A linguagem e a arquitetura entram na barra lateral, no campo **Produtividade (Horas / PF)**. Construir 1 PF em uma stack moderna/produtiva exige menos horas do que em sistemas legados complexos.
            * **Requisitos Não Funcionais:** Questões extremas de performance, segurança avançada ou arquitetura distribuída são tratadas via **Produtividade**, **Fator de Ajuste (VAF)** ou métricas complementares (como o método **SNAP** do IFPUG).
            """
        )

    with st.expander("⏱️ 3. Como converter Pontos de Função em Prazo e Custo?", expanded=False):
        st.markdown(
            """
            O motor de cálculo deste sistema aplica quatro etapas padrão de mercado:

            1. **Índice de Produtividade (Horas por PF):**
               * *Low-code / No-code:* ~4 a 6 horas/PF
               * *Stacks modernas (Python, Node.js, C#, Java moderno):* ~8 a 14 horas/PF
               * *Sistemas legados ou alta criticidade (COBOL, C++):* ~16 a 25+ horas/PF
            2. **Esforço Total (Horas):**
               `Esforço (h) = PF Ajustado × Produtividade (h/PF)`
            3. **Prazo Estimado (Dias Úteis):**
               `Dias Úteis = Esforço Total ÷ (Tamanho da Equipe × Horas Úteis/Dia)`
               *(Atenção à Lei de Brooks: adicionar muitas pessoas em paralelo não reduz o prazo na mesma proporção devido ao custo de comunicação).*
            4. **Investimento Total (Custo):**
               `Custo Total = PF Ajustado × Valor Unitário (R$/PF)`
            """
        )

    with st.expander("🧩 4. Dicionário Rápido: Tipos de Função (ALI, AIE, EE, SE, CE)", expanded=False):
        df_dic = pd.DataFrame([
            {"Sigla": "ALI", "Nome": "Arquivo Lógico Interno", "O que é na prática": "Tabela ou grupo de dados mantido (gravado/alterado) pelo próprio sistema. Ex: Cadastro de Clientes."},
            {"Sigla": "AIE", "Nome": "Arquivo de Interface Externa", "O que é na prática": "Tabela ou API externa apenas lida pelo sistema para consulta/validação. Ex: Consulta CEP/Receita."},
            {"Sigla": "EE", "Nome": "Entrada Externa", "O que é na prática": "Tela, formulário ou endpoint que recebe dados de fora e grava/altera um ALI. Ex: Salvar Pedido."},
            {"Sigla": "SE", "Nome": "Saída Externa", "O que é na prática": "Relatório, tela ou arquivo que exibe dados com cálculos matemáticos, totalizações ou derivação de dados."},
            {"Sigla": "CE", "Nome": "Consulta Externa", "O que é na prática": "Pesquisa ou listagem simples que apenas recupera e exibe dados sem cálculos ou atualização de banco."},
        ])
        st.table(df_dic)
