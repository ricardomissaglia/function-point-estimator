import re
from datetime import datetime
from pathlib import Path
from fpdf import FPDF

ROOT_DIR = Path(__file__).resolve().parent.parent
BANNER_IMG = ROOT_DIR / "apf_banner.png"

def _limpar(texto: str) -> str:
    texto = re.sub(r"\*\*(.*?)\*\*", r"\1", str(texto))
    texto = re.sub(r"###+\s*", "", texto)
    texto = texto.replace("`", "")
    return texto.encode("latin-1", "ignore").decode("latin-1").strip()

class ApfPropostaPDF(FPDF):
    def header(self):
        if self.page_no() == 1:
            return
        self.set_fill_color(0, 119, 230)
        self.rect(0, 0, 210, 22, "F")
        self.set_fill_color(168, 85, 247)
        self.rect(0, 22, 210, 1.2, "F")

        self.set_xy(10, 5)
        self.set_font("Helvetica", "B", 12.5)
        self.set_text_color(255, 255, 255)
        self.cell(140, 6, "FUNCTION POINT & SOFTWARE SIZING ESTIMATOR", ln=True)

        self.set_x(10)
        self.set_font("Helvetica", "", 8.5)
        self.set_text_color(230, 242, 255)
        self.cell(140, 5, "Relatorio Executivo de Metricas IFPUG / NESMA & Engenharia de Software", ln=True)

        self.set_xy(150, 8)
        self.set_font("Helvetica", "B", 10)
        self.set_text_color(255, 255, 255)
        self.cell(50, 6, "Missaglia's \xae", align="R")
        self.set_xy(10, 28)

    def footer(self):
        if self.page_no() == 1:
            return
        self.set_y(-14)
        self.set_draw_color(226, 232, 240)
        self.line(10, self.get_y(), 200, self.get_y())
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(100, 116, 139)
        dt = datetime.now().strftime("%d/%m/%Y %H:%M")
        self.cell(145, 9, f"Emitido em {dt}  |  Ricardo Missaglia - Governanca & Metricas de Software", align="L")
        self.set_font("Helvetica", "B", 8)
        self.set_text_color(0, 119, 230)
        self.cell(45, 9, f"Pagina {self.page_no()} de {{nb}}", align="R")
def _campo_box(pdf: FPDF, x: float, y: float, w: float, rotulo: str, valor: str):
    pdf.set_xy(x, y)
    pdf.set_font("Helvetica", "B", 7.2)
    pdf.set_text_color(100, 116, 139)
    pdf.cell(w, 3.8, rotulo.upper(), ln=True)
    pdf.set_x(x)
    pdf.set_font("Helvetica", "B", 9.2)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(w, 4.8, valor, ln=True)

def gerar_pdf_apf_bytes(meta: dict, resultado: dict, parecer_ia: str = "", fases: list | None = None) -> bytes:
    pdf = ApfPropostaPDF()
    pdf.alias_nb_pages()

    # =========================================================================
    # PÁGINA 1: CAPA CLARA E VIBRANTE COM APF_BANNER.PNG
    # =========================================================================
    pdf.add_page()
    pdf.set_auto_page_break(auto=False)

    pdf.set_fill_color(248, 250, 252)
    pdf.rect(0, 0, 210, 297, "F")

    cores_topo = [
        (0, 119, 230),    # Azul Trust
        (168, 85, 247),   # Roxo Creative
        (122, 193, 67),   # Verde Growth
        (243, 112, 33),   # Laranja Friendly
        (251, 176, 59),   # Amarelo Optimism
        (230, 25, 75),    # Vermelho Bold
    ]
    for i, cor in enumerate(cores_topo):
        pdf.set_fill_color(*cor)
        pdf.rect(i * 35, 0, 35, 4, "F")

    pdf.set_xy(15, 16)
    pdf.set_font("Helvetica", "B", 9.5)
    pdf.set_text_color(0, 119, 230)
    pdf.cell(125, 6, "ENGENHARIA DE SOFTWARE  |  METRICAS IFPUG & NESMA", ln=False)

    pdf.set_xy(145, 15.5)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(50, 7, "Missaglia's \xae", align="R")

    pdf.set_xy(15, 26)
    pdf.set_font("Helvetica", "B", 24)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(180, 11, "Proposta Executiva de", ln=True)
    pdf.set_x(15)
    pdf.set_text_color(0, 119, 230)
    pdf.cell(180, 11, "Analise de Pontos de Funcao", ln=True)

    pdf.set_xy(15, 51)
    pdf.set_font("Helvetica", "", 10.5)
    pdf.set_text_color(71, 85, 105)
    pdf.cell(180, 6, "Dimensionamento Funcional, Estimativa de Esforco (Horas/Prazo) e Auditoria IA", ln=True)

    if BANNER_IMG.exists():
        pdf.set_draw_color(203, 213, 225)
        pdf.set_line_width(0.4)
        pdf.rect(14.5, 64.5, 181, 103, "D")
        pdf.image(str(BANNER_IMG), x=15, y=65, w=180, h=102)
        pdf.set_line_width(0.2)

    y_box = 180
    pdf.set_fill_color(255, 255, 255)
    pdf.set_draw_color(203, 213, 225)
    pdf.rect(15, y_box, 180, 62, "FD")
    pdf.set_fill_color(0, 119, 230)
    pdf.rect(15, y_box, 3.5, 31, "F")
    pdf.set_fill_color(168, 85, 247)
    pdf.rect(15, y_box + 31, 3.5, 31, "F")

    pdf.set_xy(24, y_box + 7)
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_text_color(0, 119, 230)
    pdf.cell(85, 5, "CLIENTE / ORGANIZACAO:", ln=False)
    pdf.set_xy(115, y_box + 7)
    pdf.set_text_color(168, 85, 247)
    pdf.cell(75, 5, "TIPO & METODO DE CONTAGEM:", ln=True)

    pdf.set_xy(24, y_box + 13)
    pdf.set_font("Helvetica", "B", 14)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(85, 8, _limpar(meta["cliente"]), ln=False)

    pdf.set_xy(115, y_box + 13)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(75, 8, f"{_limpar(meta['tipo_contagem'])} ({_limpar(meta['metodo'])})", ln=True)

    pdf.set_draw_color(226, 232, 240)
    pdf.line(24, y_box + 28, 188, y_box + 28)

    pdf.set_xy(24, y_box + 33)
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_text_color(100, 116, 139)
    pdf.cell(85, 5, "PROJETO & APLICACAO:", ln=False)
    pdf.set_xy(115, y_box + 33)
    pdf.cell(75, 5, "TAMANHO FUNCIONAL & INVESTIMENTO:", ln=True)

    pdf.set_xy(24, y_box + 39)
    pdf.set_font("Helvetica", "B", 11.5)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(85, 7, f"{_limpar(meta['projeto'])} | {_limpar(meta['aplicacao'])}", ln=False)

    pdf.set_xy(115, y_box + 39)
    pdf.set_font("Helvetica", "B", 11.5)
    pdf.set_text_color(0, 119, 230)
    pdf.cell(75, 7, f"{resultado['pf_ajustado']} PF  |  R$ {resultado['custo_total']:,.2f}", ln=True)

    pdf.set_xy(15, 274)
    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_text_color(100, 116, 139)
    pdf.cell(180, 6, "Ricardo Missaglia  |  Engenharia de Software, Metricas & Governanca de TI", align="C")

    # =========================================================================
    # PÁGINA 2: SUMÁRIO EXECUTIVO & KPIS COLORIDOS
    # =========================================================================
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_page()

    y_idx = pdf.get_y()
    pdf.set_fill_color(241, 245, 249)
    pdf.set_draw_color(203, 213, 225)
    pdf.rect(10, y_idx, 190, 28, "FD")
    pdf.set_fill_color(0, 119, 230)
    pdf.rect(10, y_idx, 3, 28, "F")

    pdf.set_xy(16, y_idx + 2)
    pdf.set_font("Helvetica", "B", 8.5)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(180, 4.5, "SUMARIO EXECUTIVO DA PROPOSTA", ln=True)

    pdf.set_font("Helvetica", "", 8.2)
    pdf.set_text_color(51, 65, 85)
    pdf.set_x(16)
    pdf.cell(92, 4.3, "01. Resumo Executivo & KPIs de Esforco ............. Pag. 2", ln=False)
    pdf.cell(92, 4.3, "04. Cronograma & Investimento por Fase ............ Pag. 2", ln=True)
    pdf.set_x(16)
    pdf.cell(92, 4.3, "02. Consolidado por Tipo & Operacao ................ Pag. 2", ln=False)
    pdf.cell(92, 4.3, "05. Auditoria Tecnica de Metricas (IA) ............. Pag. 3", ln=True)
    pdf.set_x(16)
    pdf.cell(92, 4.3, "03. Relacao de Funcoes Contadas ................... Pag. 2", ln=True)

    pdf.set_y(y_idx + 33)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 6.5, "01. INDICADORES CONSOLIDADOS DA CONTAGEM", ln=True)
    pdf.set_draw_color(0, 119, 230)
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(3)

    kpis = [
        ("PF AJUSTADO FINAL", f"{resultado['pf_ajustado']} PF", f"Bruto: {resultado['total_pf_bruto']} PF | VAF: {resultado['vaf_depois']}", (0, 119, 230)),
        ("ESFORCO ESTIMADO", f"{resultado['horas_totais']} h", f"Produtividade: {meta['produtividade']} h/PF", (122, 193, 67)),
        ("PRAZO ESTIMADO", f"{resultado['dias_uteis']} dias", f"Equipe: {meta['equipe']} profissionais", (243, 112, 33)),
        ("INVESTIMENTO TOTAL", f"R$ {resultado['custo_total']:,.2f}", f"Tarifa: R$ {meta['valor_pf']:,.2f} / PF", (168, 85, 247)),
    ]

    y_k = pdf.get_y()
    for i, (titulo_k, val_k, sub_k, cor_k) in enumerate(kpis):
        xk = 10 + (i * 48)
        pdf.set_fill_color(255, 255, 255)
        pdf.set_draw_color(203, 213, 225)
        pdf.rect(xk, y_k, 46, 22, "FD")
        pdf.set_fill_color(*cor_k)
        pdf.rect(xk, y_k, 46, 2.5, "F")

        pdf.set_xy(xk + 2.5, y_k + 4)
        pdf.set_font("Helvetica", "B", 6.8)
        pdf.set_text_color(100, 116, 139)
        pdf.cell(41, 3.5, titulo_k, ln=True)

        pdf.set_xy(xk + 2.5, y_k + 8.5)
        pdf.set_font("Helvetica", "B", 10.5)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(41, 5.5, val_k, ln=True)

        pdf.set_xy(xk + 2.5, y_k + 15.5)
        pdf.set_font("Helvetica", "", 6.8)
        pdf.set_text_color(71, 85, 105)
        pdf.cell(41, 3.5, sub_k, ln=True)

    pdf.set_y(y_k + 27)

    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 6.5, "02. CONSOLIDADO POR TIPO DE FUNCAO (IFPUG / NESMA)", ln=True)
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(3)

    w_cols = [38, 22, 24, 24, 24, 28, 30]
    h_cols = ["Tipo Funcao", "Qtd", "Baixa", "Media", "Alta", "PF Bruto", "PF Local"]
    pdf.set_font("Helvetica", "B", 8.5)
    pdf.set_fill_color(0, 119, 230)
    pdf.set_text_color(255, 255, 255)
    for w, h in zip(w_cols, h_cols):
        pdf.cell(w, 7, h, border=1, align="C", fill=True)
    pdf.ln()

    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_text_color(15, 23, 42)
    nomes_tipos = {
        "ALI": "ALI (Arq. Logico Int.)",
        "AIE": "AIE (Arq. Interface Ext.)",
        "EE": "EE (Entrada Externa)",
        "SE": "SE (Saida Externa)",
        "CE": "CE (Consulta Externa)",
    }
    for idx, (t_cod, d_t) in enumerate(resultado["resumo_tipos"].items()):
        pdf.set_fill_color(248, 250, 252) if idx % 2 == 1 else pdf.set_fill_color(255, 255, 255)
        vals = [
            nomes_tipos.get(t_cod, t_cod),
            str(d_t["Qtd"]),
            str(d_t["Baixa"]),
            str(d_t["Média"]),
            str(d_t["Alta"]),
            f"{d_t['PF_Bruto']:.1f}",
            f"{d_t['PF_Local']:.1f}",
        ]
        for i, (w, v) in enumerate(zip(w_cols, vals)):
            pdf.cell(w, 6.5, v, border=1, align="L" if i == 0 else "C", fill=True)
        pdf.ln()

    pdf.ln(5)

    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 6.5, "03. RELACAO DE FUNCOES & PROCESSOS ELEMENTARES", ln=True)
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(3)

    wi = [10, 82, 16, 16, 14, 14, 20, 18]
    hi = ["#", "Processo Elementar / Grupo", "Tipo", "Op.", "TD", "AR/TR", "Complex.", "PF Loc."]
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_fill_color(15, 23, 42)
    pdf.set_text_color(255, 255, 255)
    for w, h in zip(wi, hi):
        pdf.cell(w, 6.5, h, border=1, align="C", fill=True)
    pdf.ln()

    pdf.set_font("Helvetica", "", 8)
    pdf.set_text_color(30, 41, 59)
    for idx, it in enumerate(resultado["itens"]):
        pdf.set_fill_color(248, 250, 252) if idx % 2 == 1 else pdf.set_fill_color(255, 255, 255)
        proc_txt = _limpar(it["Processo"])[:44]
        vals = [
            str(it["ID"]),
            proc_txt,
            it["Tipo"],
            it["Operacao"],
            str(it["TD"]),
            str(it["AR_TR"]),
            _limpar(it["Complexidade"]),
            f"{it['PF_Local']:.1f}",
        ]
        for i, (w, v) in enumerate(zip(wi, vals)):
            pdf.cell(w, 6, v, border=1, align="L" if i == 1 else "C", fill=True)
        pdf.ln()

    if fases:
        pdf.ln(5)
        if pdf.get_y() > 230:
            pdf.add_page()
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(0, 6.5, "04. CRONOGRAMA & INVESTIMENTO POR FASE (RUP / AGIL)", ln=True)
        pdf.set_draw_color(122, 193, 67)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(3)

        wf = [82, 24, 28, 26, 30]
        hf = ["Fase do Ciclo de Vida", "Peso (%)", "Esforco (h)", "Prazo (Dias)", "Investimento"]
        pdf.set_font("Helvetica", "B", 8.2)
        pdf.set_fill_color(15, 23, 42)
        pdf.set_text_color(255, 255, 255)
        for w, h in zip(wf, hf):
            pdf.cell(w, 6.5, h, border=1, align="C", fill=True)
        pdf.ln()

        pdf.set_font("Helvetica", "", 8.2)
        pdf.set_text_color(30, 41, 59)
        for idx, f_item in enumerate(fases):
            pdf.set_fill_color(248, 250, 252) if idx % 2 == 1 else pdf.set_fill_color(255, 255, 255)
            vals_f = [
                _limpar(f_item["Fase"]),
                f"{f_item['Percentual']}%",
                f"{f_item['Horas']:.1f} h",
                f"{f_item['Dias_Uteis']:.1f} dias",
                f"R$ {f_item['Investimento_BRL']:,.2f}",
            ]
            for i, (w, v) in enumerate(zip(wf, vals_f)):
                pdf.cell(w, 6.2, v, border=1, align="L" if i == 0 else "R" if i == 4 else "C", fill=True)
            pdf.ln()

    if parecer_ia:
        pdf.ln(5)
        if pdf.get_y() > 235:
            pdf.add_page()
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(0, 6.5, "05. AUDITORIA TECNICA DE METRICAS & RISCOS (IA)", ln=True)
        pdf.set_draw_color(168, 85, 247)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(3)

        alertas = ("risco", "critico", "inviavel", "excesso", "compressao", "erro", "atipica", "alerta")
        for linha in _limpar(parecer_ia).split("\n"):
            ls = linha.strip()
            if not ls:
                continue
            if pdf.get_y() > 268:
                pdf.add_page()

            if re.match(r"^\d+\.\s+", ls):
                pdf.ln(1.5)
                ys = pdf.get_y()
                pdf.set_fill_color(243, 232, 255)
                pdf.rect(10, ys, 190, 6, "F")
                pdf.set_fill_color(168, 85, 247)
                pdf.rect(10, ys, 2.5, 6, "F")
                pdf.set_xy(15, ys + 0.6)
                pdf.set_font("Helvetica", "B", 9)
                pdf.set_text_color(88, 28, 135)
                pdf.cell(182, 4.8, ls, ln=True)
                pdf.ln(1)
            elif ls.startswith(("*", "-")):
                cont = ls.lstrip("*- ").strip()
                eh_alerta = any(p in cont.lower() for p in alertas)
                yi = pdf.get_y()
                pdf.set_fill_color(230, 25, 75) if eh_alerta else pdf.set_fill_color(122, 193, 67)
                pdf.rect(13, yi + 1.3, 2.2, 2.2, "F")
                pdf.set_x(18)
                if ":" in cont and len(cont.split(":", 1)[0]) <= 55:
                    tit, resto = cont.split(":", 1)
                    pdf.set_font("Helvetica", "B", 8.5)
                    pdf.set_text_color(190, 18, 60) if eh_alerta else pdf.set_text_color(15, 23, 42)
                    pdf.write(4.6, tit + ":")
                    pdf.set_font("Helvetica", "", 8.5)
                    pdf.set_text_color(51, 65, 85)
                    pdf.multi_cell(0, 4.6, resto)
                else:
                    pdf.set_font("Helvetica", "", 8.5)
                    pdf.set_text_color(51, 65, 85)
                    pdf.multi_cell(0, 4.6, cont)
                pdf.ln(1)

    return bytes(pdf.output())
