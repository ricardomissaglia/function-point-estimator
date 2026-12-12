import json
import sqlite3
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_FILE = ROOT / "apf_estimator.db"

def _connect():
    con = sqlite3.connect(DB_FILE)
    con.row_factory = sqlite3.Row
    con.execute("""
        CREATE TABLE IF NOT EXISTS contagens_apf (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cliente TEXT NOT NULL,
            projeto TEXT NOT NULL,
            aplicacao TEXT NOT NULL,
            tipo_contagem TEXT NOT NULL,
            metodo TEXT NOT NULL,
            pf_bruto REAL NOT NULL,
            pf_ajustado REAL NOT NULL,
            horas_totais REAL NOT NULL,
            custo_total REAL NOT NULL,
            payload_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    con.commit()
    return con

def salvar_contagem_db(meta: dict, resultado: dict) -> int:
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    payload = json.dumps({"meta": meta, "resultado": resultado}, ensure_ascii=False)
    with _connect() as con:
        cur = con.execute(
            """
            INSERT INTO contagens_apf (
                cliente, projeto, aplicacao, tipo_contagem, metodo,
                pf_bruto, pf_ajustado, horas_totais, custo_total,
                payload_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                meta["cliente"],
                meta["projeto"],
                meta["aplicacao"],
                meta["tipo_contagem"],
                meta["metodo"],
                resultado["total_pf_bruto"],
                resultado["pf_ajustado"],
                resultado["horas_totais"],
                resultado["custo_total"],
                payload,
                now,
            ),
        )
        return cur.lastrowid

def listar_historico_apf(limit: int = 15) -> list[dict]:
    with _connect() as con:
        rows = con.execute(
            """
            SELECT
                id AS ID,
                cliente AS Cliente,
                projeto AS Projeto,
                tipo_contagem AS Tipo,
                pf_ajustado AS PF_Ajustado,
                horas_totais AS Horas,
                custo_total AS Custo_BRL,
                created_at AS Data_Hora
            FROM contagens_apf
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]
