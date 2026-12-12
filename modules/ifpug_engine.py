from dataclasses import dataclass

# Pesos oficiais IFPUG por Tipo de Função e Complexidade
PESOS_IFPUG = {
    "ALI": {"Baixa": 7, "Média": 10, "Alta": 15},
    "AIE": {"Baixa": 5, "Média": 7, "Alta": 10},
    "EE": {"Baixa": 3, "Média": 4, "Alta": 6},
    "SE": {"Baixa": 4, "Média": 5, "Alta": 7},
    "CE": {"Baixa": 3, "Média": 4, "Alta": 6},
}

# Complexidade padrão para Contagem Estimativa (NESMA)
COMPLEXIDADE_ESTIMATIVA_NESMA = {
    "ALI": "Baixa",
    "AIE": "Baixa",
    "EE": "Média",
    "SE": "Média",
    "CE": "Média",
}

# Pesos fixos para Contagem Indicativa (NESMA)
PESOS_INDICATIVA_NESMA = {
    "ALI": 35,
    "AIE": 15,
    "EE": 0,
    "SE": 0,
    "CE": 0,
}

# Cores semânticas da nova identidade visual
CORES_FUNCAO = {
    "ALI": "#0077E6",  # Azul Trust
    "AIE": "#A855F7",  # Roxo Creative
    "EE": "#F37021",   # Laranja Friendly
    "SE": "#7AC143",   # Verde Growth
    "CE": "#FBB03B",   # Amarelo Optimism
}

CORES_OPERACAO = {
    "ADD": "#7AC143",  # Verde (Inclusão)
    "CHG": "#F37021",  # Laranja (Alteração)
    "DEL": "#E6194B",  # Vermelho (Exclusão)
    "TST": "#FBB03B",  # Amarelo (Teste)
}

CARACTERISTICAS_GSC = [
    "01. Comunicação de Dados",
    "02. Processamento Distribuído",
    "03. Performance / Tempo de Resposta",
    "04. Configuração Altamente Utilizada",
    "05. Volume de Transações",
    "06. Entrada de Dados On-line",
    "07. Eficiência do Usuário Final",
    "08. Atualização On-Line",
    "09. Processamento Complexo",
    "10. Reusabilidade",
    "11. Facilidade de Instalação",
    "12. Facilidade de Operação",
    "13. Múltiplos Locais",
    "14. Modificação Facilitada",
]

def determinar_complexidade_ifpug(tipo: str, td: int, ar_tr: int, metodo: str = "Detalhada") -> str:
    """Determina Baixa, Média ou Alta seguindo a matriz IFPUG ou NESMA."""
    tipo = tipo.upper().strip()
    if metodo == "Estimativa":
        return COMPLEXIDADE_ESTIMATIVA_NESMA.get(tipo, "Média")
    if metodo == "Indicativa":
        return "Indicativa"

    # Matriz Detalhada IFPUG
    if tipo in ("ALI", "AIE"):
        # ar_tr = Tipos de Registro (RET) | td = Tipos de Dados (DET)
        if ar_tr <= 1:
            if td <= 19:
                return "Baixa"
            elif td <= 50:
                return "Baixa"
            else:
                return "Média"
        elif ar_tr <= 5:
            if td <= 19:
                return "Baixa"
            elif td <= 50:
                return "Média"
            else:
                return "Alta"
        else:
            if td <= 19:
                return "Média"
            else:
                return "Alta"

    elif tipo == "EE":
        # ar_tr = Arquivos Referenciados (FTR) | td = Tipos de Dados (DET)
        if ar_tr <= 1:
            return "Baixa" if td <= 15 else "Média"
        elif ar_tr == 2:
            if td <= 4:
                return "Baixa"
            elif td <= 15:
                return "Média"
            else:
                return "Alta"
        else:
            return "Média" if td <= 4 else "Alta"

    elif tipo in ("SE", "CE"):
        # ar_tr = Arquivos Referenciados (FTR) | td = Tipos de Dados (DET)
        if ar_tr <= 1:
            return "Baixa" if td <= 19 else "Média"
        elif ar_tr <= 3:
            if td <= 5:
                return "Baixa"
            elif td <= 19:
                return "Média"
            else:
                return "Alta"
        else:
            return "Média" if td <= 5 else "Alta"

    return "Média"

def calcular_pf_item(tipo: str, operacao: str, td: int, ar_tr: int, metodo: str, deflatores: dict) -> dict:
    """Calcula a complexidade, PF Não Ajustado e PF Local (com deflator) de uma função."""
    tipo = tipo.upper().strip()
    operacao = operacao.upper().strip()

    if metodo == "Indicativa":
        complexidade = "Indicativa"
        pf_bruto = float(PESOS_INDICATIVA_NESMA.get(tipo, 0))
    else:
        complexidade = determinar_complexidade_ifpug(tipo, int(td), int(ar_tr), metodo)
        pf_bruto = float(PESOS_IFPUG.get(tipo, {}).get(complexidade, 0))

    fator = float(deflatores.get(operacao, 1.0))
    pf_local = round(pf_bruto * fator, 2)

    return {
        "Complexidade": complexidade,
        "PF_Bruto": pf_bruto,
        "Deflator": fator,
        "PF_Local": pf_local,
    }

def calcular_vaf(notas_gsc: list[int]) -> tuple[int, float]:
    """Calcula o TDI (0 a 70) e o VAF (0.65 a 1.35) a partir das 14 características."""
    tdi = sum(int(n) for n in notas_gsc)
    vaf = round(0.65 + (0.01 * tdi), 2)
    return tdi, vaf

def consolidar_contagem(
    itens: list[dict],
    metodo: str,
    tipo_contagem: str,
    deflatores: dict,
    notas_depois: list[int],
    notas_antes: list[int],
    ufpb: float,
    valor_pf: float,
    produtividade_horas: float,
    tamanho_equipe: int,
) -> dict:
    """Consolida todos os indicadores da contagem APF, esforço e custo."""
    resumo_tipos = {
        t: {"Baixa": 0, "Média": 0, "Alta": 0, "Indicativa": 0, "Qtd": 0, "PF_Bruto": 0.0, "PF_Local": 0.0}
        for t in ["ALI", "AIE", "EE", "SE", "CE"]
    }
    resumo_ops = {
        op: {"Qtd": 0, "PF_Bruto": 0.0, "PF_Local": 0.0}
        for op in ["ADD", "CHG", "DEL", "TST"]
    }

    itens_calculados = []
    for idx, item in enumerate(itens, start=1):
        tipo = str(item.get("Tipo", "ALI")).upper().strip()
        op = str(item.get("Operacao", "ADD")).upper().strip()
        td = int(item.get("TD", 1) or 1)
        ar_tr = int(item.get("AR_TR", 1) or 1)

        calc = calcular_pf_item(tipo, op, td, ar_tr, metodo, deflatores)
        item_full = {
            "ID": idx,
            "Processo": item.get("Processo", f"Função {idx}"),
            "Tipo": tipo,
            "Operacao": op,
            "TD": td,
            "AR_TR": ar_tr,
            "Complexidade": calc["Complexidade"],
            "PF_Bruto": calc["PF_Bruto"],
            "Deflator": calc["Deflator"],
            "PF_Local": calc["PF_Local"],
            "Observacoes": item.get("Observacoes", ""),
        }
        itens_calculados.append(item_full)

        if tipo in resumo_tipos:
            resumo_tipos[tipo]["Qtd"] += 1
            resumo_tipos[tipo][calc["Complexidade"]] += 1
            resumo_tipos[tipo]["PF_Bruto"] += calc["PF_Bruto"]
            resumo_tipos[tipo]["PF_Local"] += calc["PF_Local"]

        if op in resumo_ops:
            resumo_ops[op]["Qtd"] += 1
            resumo_ops[op]["PF_Bruto"] += calc["PF_Bruto"]
            resumo_ops[op]["PF_Local"] += calc["PF_Local"]

    total_pf_bruto = round(sum(x["PF_Bruto"] for x in itens_calculados), 2)
    total_pf_local = round(sum(x["PF_Local"] for x in itens_calculados), 2)

    tdi_depois, vaf_depois = calcular_vaf(notas_depois)
    tdi_antes, vaf_antes = calcular_vaf(notas_antes)

    # Fórmula IFPUG para Projeto de Desenvolvimento vs Melhoria
    pf_add = resumo_ops["ADD"]["PF_Local"]
    pf_chg = resumo_ops["CHG"]["PF_Local"]
    pf_del = resumo_ops["DEL"]["PF_Local"]
    pf_tst = resumo_ops["TST"]["PF_Local"]

    if tipo_contagem == "Projeto de Desenvolvimento":
        pf_ajustado = round((total_pf_local + pf_tst) * vaf_depois, 2)
    elif tipo_contagem == "Projeto de Melhoria":
        pf_ajustado = round(((pf_add + pf_chg + pf_tst) * vaf_depois) + (pf_del * vaf_antes), 2)
    else:  # Aplicação (Baseline)
        pf_ajustado = round(total_pf_bruto * vaf_depois, 2)

    # Esforço, Prazo e Custo
    horas_totais = round(pf_ajustado * produtividade_horas, 1)
    dias_uteis = round(horas_totais / (8.0 * max(1, tamanho_equipe)), 1)
    custo_total = round(pf_ajustado * valor_pf, 2)

    return {
        "itens": itens_calculados,
        "resumo_tipos": resumo_tipos,
        "resumo_ops": resumo_ops,
        "total_pf_bruto": total_pf_bruto,
        "total_pf_local": total_pf_local,
        "tdi_depois": tdi_depois,
        "vaf_depois": vaf_depois,
        "tdi_antes": tdi_antes,
        "vaf_antes": vaf_antes,
        "ufpb": ufpb,
        "pf_ajustado": pf_ajustado,
        "horas_totais": horas_totais,
        "dias_uteis": dias_uteis,
        "custo_total": custo_total,
    }
    # Esforço, Prazo e Custo
    horas_totais = round(pf_ajustado * produtividade_horas, 1)
    dias_uteis = round(horas_totais / (8.0 * max(1, tamanho_equipe)), 1)
    custo_total = round(pf_ajustado * valor_pf, 2)

    return {
        "itens": itens_calculados,
        "resumo_tipos": resumo_tipos,
        "resumo_ops": resumo_ops,
        "total_pf_bruto": total_pf_bruto,
        "total_pf_local": total_pf_local,
        "tdi_depois": tdi_depois,
        "vaf_depois": vaf_depois,
        "tdi_antes": tdi_antes,
        "vaf_antes": vaf_antes,
        "ufpb": ufpb,
        "pf_ajustado": pf_ajustado,
        "horas_totais": horas_totais,
        "dias_uteis": dias_uteis,
        "custo_total": custo_total,
    }

def calcular_cronograma_fases(
    horas_totais: float,
    dias_uteis: float,
    custo_total: float,
    distribuicao_pct: dict,
) -> list[dict]:
    """Divide esforço, prazo e investimento pelas fases do ciclo de vida (RUP / Ágil)."""
    cores_fases = {
        "01. Análise & Arquitetura": "#0077E6",
        "02. Desenvolvimento & Codificação": "#7AC143",
        "03. Testes & Qualidade (QA)": "#F37021",
        "04. Homologação, Deploy & Gestão": "#A855F7",
    }
    fases = []
    for nome_fase, pct in distribuicao_pct.items():
        fator = pct / 100.0
        fases.append({
            "Fase": nome_fase,
            "Percentual": pct,
            "Horas": round(horas_totais * fator, 1),
            "Dias_Uteis": round(dias_uteis * fator, 1),
            "Investimento_BRL": round(custo_total * fator, 2),
            "Cor": cores_fases.get(nome_fase, "#0077E6"),
        })
    return fases
