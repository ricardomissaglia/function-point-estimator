from io import BytesIO
import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment

def gerar_excel_contagem_bytes(meta: dict, resultado: dict) -> bytes:
    output = BytesIO()

    # Aba 1: Resumo Executivo
    resumo_rows = [
        {"Indicador": "Cliente", "Valor": meta["cliente"]},
        {"Indicador": "Projeto", "Valor": meta["projeto"]},
        {"Indicador": "Aplicação", "Valor": meta["aplicacao"]},
        {"Indicador": "Responsável / Revisor", "Valor": f"{meta['responsavel']} / {meta['revisor']}"},
        {"Indicador": "Tipo de Contagem", "Valor": meta["tipo_contagem"]},
        {"Indicador": "Método Aplicado", "Valor": meta["metodo"]},
        {"Indicador": "Total PF Não Ajustado (Bruto)", "Valor": resultado["total_pf_bruto"]},
        {"Indicador": "Total PF Local (com Deflatores)", "Valor": resultado["total_pf_local"]},
        {"Indicador": "Fator de Ajuste (VAF)", "Valor": resultado["vaf_depois"]},
        {"Indicador": "Total PF Ajustado Final", "Valor": resultado["pf_ajustado"]},
        {"Indicador": "Esforço Estimado (Horas)", "Valor": resultado["horas_totais"]},
        {"Indicador": "Prazo Estimado (Dias Úteis)", "Valor": resultado["dias_uteis"]},
        {"Indicador": "Valor Unitário (R$/PF)", "Valor": meta["valor_pf"]},
        {"Indicador": "Investimento Total Estimado (R$)", "Valor": resultado["custo_total"]},
    ]
    df_resumo = pd.DataFrame(resumo_rows)

    # Aba 2: Itens Detalhados
    df_itens = pd.DataFrame(resultado["itens"])

    # Aba 3: Sumário por Tipo de Função e Operação
    tipos_rows = []
    for tipo, dados in resultado["resumo_tipos"].items():
        tipos_rows.append({
            "Tipo": tipo,
            "Qtd Funções": dados["Qtd"],
            "Baixa": dados["Baixa"],
            "Média": dados["Média"],
            "Alta": dados["Alta"],
            "PF Bruto": dados["PF_Bruto"],
            "PF Local": dados["PF_Local"],
        })
    df_tipos = pd.DataFrame(tipos_rows)

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df_resumo.to_excel(writer, sheet_name="Sumario_Executivo", index=False)
        df_itens.to_excel(writer, sheet_name="Contagem_Detalhada", index=False)
        df_tipos.to_excel(writer, sheet_name="Matriz_Tipos", index=False)

        # Estilização cabeçalhos
        header_fill = PatternFill(start_color="0077E6", end_color="0077E6", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True)

        for sheet_name in writer.sheets:
            ws = writer.sheets[sheet_name]
            for cell in ws[1]:
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center")
            for col in ws.columns:
                max_len = max(len(str(c.value or "")) for c in col) + 4
                ws.column_dimensions[col[0].column_letter].width = min(max_len, 45)

    return output.getvalue()
