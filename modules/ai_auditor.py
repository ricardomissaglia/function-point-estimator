import json
import os
import re
import streamlit as st
from google import genai

def _get_gemini_key() -> str | None:
    try:
        if "GEMINI_API_KEY" in st.secrets:
            return st.secrets["GEMINI_API_KEY"]
    except Exception:
        pass
    return os.environ.get("GEMINI_API_KEY")

def extrair_funcoes_de_requisitos_ia(texto_requisitos: str) -> tuple[bool, list[dict] | str]:
    """Lê requisitos em texto livre e retorna uma lista de funções IFPUG estruturadas."""
    api_key = _get_gemini_key()
    if not api_key:
        return False, "Chave GEMINI_API_KEY não configurada no arquivo .streamlit/secrets.toml."

    prompt = f"""
Você é um Especialista Certificado em Análise de Pontos de Função (IFPUG CFPS).
Leia a descrição de requisitos abaixo e identifique TODAS as Funções de Dados (ALI, AIE) e Funções Transacionais (EE, SE, CE).

REGRAS ESTRITAS:
- "Tipo" deve ser EXCLUSIVAMENTE um destes: "ALI", "AIE", "EE", "SE", "CE".
- "Operacao" deve ser EXCLUSIVAMENTE um destes: "ADD" (inclusão/novo), "CHG" (alteração/manutenção), "DEL" (exclusão), "TST" (teste/conversão).
- "TD" (Tipos de Dados / DET) deve ser um número inteiro realista (ex: 5 a 40).
- "AR_TR" (Arquivos Referenciados ou Tipos de Registro) deve ser um número inteiro realista (ex: 1 a 5).
- Retorne APENAS um array JSON válido, sem markdown e sem texto explicativo fora do JSON.

FORMATO DE SAÍDA ESPERADO:
[
  {{
    "Processo": "Nome claro da função",
    "Tipo": "ALI",
    "Operacao": "ADD",
    "TD": 15,
    "AR_TR": 2,
    "Observacoes": "Justificativa técnica resumida"
  }}
]

REQUISITOS DO CLIENTE:
{texto_requisitos}
"""

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
        )
        raw = response.text.strip()
        raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.MULTILINE).strip()
        itens = json.loads(raw)
        if not isinstance(itens, list) or not itens:
            return False, "A IA não identificou funções válidas no texto informado."
        return True, itens
    except Exception as e:
        return False, f"Erro ao extrair funções com IA: {e}"

def gerar_auditoria_apf_ia(meta: dict, resultado: dict) -> tuple[bool, str]:
    api_key = _get_gemini_key()
    if not api_key:
        return False, "Chave GEMINI_API_KEY não configurada no arquivo .streamlit/secrets.toml."

    resumo_funcoes = "\n".join(
        f"- {item['Tipo']} ({item['Operacao']}): {item['Processo']} | TD={item['TD']}, AR/TR={item['AR_TR']} -> {item['Complexidade']} ({item['PF_Local']} PF)"
        for item in resultado["itens"][:35]
    )

    prompt = f"""
Você é um Especialista Sênior em Engenharia de Software, Métricas IFPUG (CFPS) e Governança de Fábrica de Software.
Analise a contagem de Pontos de Função abaixo e emita um Parecer Técnico Executivo objetivo em português:

DADOS DO PROJETO:
- Cliente: {meta['cliente']} | Projeto: {meta['projeto']} | Aplicação: {meta['aplicacao']}
- Tipo de Contagem: {meta['tipo_contagem']} | Método: {meta['metodo']}
- PF Não Ajustado (Bruto): {resultado['total_pf_bruto']} PF
- PF Local (com Deflatores): {resultado['total_pf_local']} PF
- Fator de Ajuste (VAF): {resultado['vaf_depois']} (TDI: {resultado['tdi_depois']})
- PF Ajustado Final: {resultado['pf_ajustado']} PF
- Produtividade Aplicada: {meta['produtividade']} h/PF | Equipe: {meta['equipe']} profissionais
- Esforço Total: {resultado['horas_totais']} horas | Prazo Estimado: {resultado['dias_uteis']} dias úteis
- Investimento Total: R$ {resultado['custo_total']:,.2f} (R$ {meta['valor_pf']:,.2f}/PF)

ITENS CONTADOS:
{resumo_funcoes}

Estruture sua resposta EXATAMENTE nestes 3 tópicos numerados com marcadores (* ):
1. Auditoria Metodológica (IFPUG / NESMA):
* Avalie a coerência entre funções de dados (ALI/AIE) e transações (EE/SE/CE). Alerte se houver excesso de entradas sem arquivos lógicos ou complexidade atípica.
2. Análise de Esforço, Prazo e Riscos de Escopo:
* Avalie se o prazo ({resultado['dias_uteis']} dias úteis para {meta['equipe']} pessoas) e a produtividade ({meta['produtividade']} h/PF) são realistas ou se há risco de compressão de cronograma (Lei de Brooks).
3. Recomendações de Governança & Negociação:
* Sugira boas práticas contratuais (critérios de aceite, gestão de mudanças via CHG/DEL e baseline pós-entrega).
"""

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
        )
        return True, response.text.strip()
    except Exception as e:
        return False, f"Erro ao consultar o Auditor IA (Gemini): {e}"
