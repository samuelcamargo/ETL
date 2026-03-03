"""
ETL de Usuários com IA (Gemini)
================================
Exemplo de pipeline Extract -> Transform (com Gemini) -> Load.
"""

import os
import re
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

# Carrega variáveis de ambiente (.env)
load_dotenv()

# Configuração do Gemini (só importa e configura se a chave existir)
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
if GOOGLE_API_KEY:
    import google.generativeai as genai
    genai.configure(api_key=GOOGLE_API_KEY)


# --- CONFIGURAÇÕES ---
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
CSV_ORIGEM = DATA_DIR / "usuarios_exemplo.csv"
CSV_DESTINO = DATA_DIR / "usuarios_processados.csv"


def extract(caminho: Path) -> pd.DataFrame:
    """
    EXTRACT: Lê o CSV de origem e retorna um DataFrame.
    """
    print("[EXTRACT] Lendo CSV de origem...")
    df = pd.read_csv(caminho, encoding="utf-8")
    print(f"         Registros extraídos: {len(df)}")
    return df


def transform(df: pd.DataFrame, usar_ia: bool = True) -> pd.DataFrame:
    """
    TRANSFORM: Limpeza, normalização e enriquecimento com IA (Gemini).
    """
    print("[TRANSFORM] Aplicando transformações...")

    # Cópia para não alterar o original
    df = df.copy()

    # --- Limpeza básica ---
    # Valores numéricos
    df["idade"] = pd.to_numeric(df["idade"], errors="coerce").fillna(0).astype(int)
    df["valor_gasto"] = pd.to_numeric(
        df["valor_gasto"].astype(str).str.replace(",", "."), errors="coerce"
    ).fillna(0)

    # Datas
    for col in ["data_cadastro", "ultima_compra"]:
        df[col] = pd.to_datetime(df[col], errors="coerce")

    # Strings: strip e preencher vazios
    for col in ["nome", "email", "cidade", "profissao", "comentario"]:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip().replace("nan", "")

    # --- Enriquecimento com IA (Gemini): sentimento do comentário ---
    df["sentimento_ia"] = ""
    df["segmento_ia"] = ""

    if usar_ia and GOOGLE_API_KEY:
        try:
            # Sentimento a partir do comentário
            comentarios = df["comentario"].fillna("").tolist()
            sentimentos = _classificar_sentimento_gemini(comentarios)
            if sentimentos:
                df["sentimento_ia"] = sentimentos

            # Segmento sugerido pela IA (baseado em valor_gasto + profissão)
            segmentos = _sugerir_segmento_gemini(df)
            if segmentos:
                df["segmento_ia"] = segmentos

            print("         IA (Gemini) aplicada: sentimento e segmento.")
        except Exception as e:
            print(f"         Aviso: IA não disponível ({e}). Usando valores padrão.")
            df["sentimento_ia"] = "neutro"
            df["segmento_ia"] = "regular"
    else:
        # Regras simples sem IA
        df["sentimento_ia"] = df["comentario"].apply(_sentimento_simples)
        df["segmento_ia"] = df.apply(_segmento_simples, axis=1)
        print("         Transformação sem IA (regras locais).")

    # Coluna calculada: dias desde última compra
    df["dias_desde_ultima_compra"] = (pd.Timestamp.now().normalize() - df["ultima_compra"]).dt.days
    df["dias_desde_ultima_compra"] = df["dias_desde_ultima_compra"].fillna(-1).astype(int)

    return df


def _classificar_sentimento_gemini(comentarios: list[str]) -> list[str]:
    """Usa Gemini para classificar sentimento de cada comentário (positivo/neutro/negativo)."""
    if not comentarios:
        return []

    # Agrupa em um único prompt para reduzir chamadas à API
    texto = "\n".join([f"{i+1}. {c or '(vazio)'}" for i, c in enumerate(comentarios)])
    prompt = f"""Classifique o sentimento de cada comentário abaixo como exatamente uma palavra: positivo, neutro ou negativo.
Responda apenas com uma linha por número, na mesma ordem, separada por vírgula. Exemplo: positivo, neutro, negativo

Comentários:
{texto}

Resposta (apenas as palavras separadas por vírgula):"""

    try:
        model = genai.GenerativeModel("gemini-1.5-flash")
        response = model.generate_content(prompt)
        if not response or not response.text:
            return ["neutro"] * len(comentarios)
        linha = response.text.strip().lower()
        # Parse: "positivo, neutro, negativo, ..."
        partes = [p.strip() for p in re.split(r"[,;]", linha)]
        # Garantir que temos um valor por comentário
        resultado = []
        for i in range(len(comentarios)):
            if i < len(partes):
                p = partes[i]
                if "positiv" in p:
                    resultado.append("positivo")
                elif "negativ" in p:
                    resultado.append("negativo")
                else:
                    resultado.append("neutro")
            else:
                resultado.append("neutro")
        return resultado[: len(comentarios)]
    except Exception:
        return ["neutro"] * len(comentarios)


def _sugerir_segmento_gemini(df: pd.DataFrame) -> list[str]:
    """Usa Gemini para sugerir segmento de cliente (ex: premium, regular, novo) por linha."""
    linhas = []
    for _, row in df.iterrows():
        linhas.append(
            f"valor_gasto={row.get('valor_gasto', 0)}, profissao={row.get('profissao', '')}"
        )
    texto = "\n".join([f"{i+1}. {l}" for i, l in enumerate(linhas)])
    prompt = f"""Para cada linha abaixo, sugira o segmento do cliente com UMA palavra: premium, regular ou novo (novo = pouco gasto ou primeiro contato).
Responda apenas uma linha com as palavras na ordem, separadas por vírgula.

Dados:
{texto}

Resposta (apenas as palavras separadas por vírgula):"""

    try:
        model = genai.GenerativeModel("gemini-1.5-flash")
        response = model.generate_content(prompt)
        if not response or not response.text:
            return ["regular"] * len(df)
        linha = response.text.strip().lower()
        partes = [p.strip() for p in re.split(r"[,;]", linha)]
        resultado = []
        for i in range(len(df)):
            if i < len(partes):
                p = partes[i]
                if "premium" in p:
                    resultado.append("premium")
                elif "novo" in p:
                    resultado.append("novo")
                else:
                    resultado.append("regular")
            else:
                resultado.append("regular")
        return resultado[: len(df)]
    except Exception:
        return ["regular"] * len(df)


def _sentimento_simples(comentario: str) -> str:
    """Fallback: regra simples para sentimento sem IA."""
    if not comentario or comentario == "nan":
        return "neutro"
    c = comentario.lower()
    positivos = ["ótimo", "excelente", "recomendo", "bom", "satisfeito", "rápido", "top", "profissional"]
    negativos = ["reclamar", "demorou", "poderia ser melhor"]
    if any(p in c for p in positivos):
        return "positivo"
    if any(n in c for n in negativos):
        return "negativo"
    return "neutro"


def _segmento_simples(row: pd.Series) -> str:
    """Fallback: segmento por valor_gasto sem IA."""
    v = float(row.get("valor_gasto", 0))
    if v >= 1500:
        return "premium"
    if v <= 300:
        return "novo"
    return "regular"


def load(df: pd.DataFrame, caminho: Path) -> None:
    """
    LOAD: Salva o DataFrame processado em CSV.
    """
    print("[LOAD] Salvando resultado...")
    caminho.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(caminho, index=False, encoding="utf-8-sig")
    print(f"         Arquivo salvo: {caminho}")


def run_etl(usar_ia: bool = True) -> pd.DataFrame:
    """
    Executa o pipeline ETL completo.
    """
    print("=" * 50)
    print("  ETL de Usuários com IA (Gemini)")
    print("=" * 50)

    df_extract = extract(CSV_ORIGEM)
    df_transform = transform(df_extract, usar_ia=usar_ia)
    load(df_transform, CSV_DESTINO)

    print("=" * 50)
    print("  ETL concluído com sucesso.")
    print("=" * 50)
    return df_transform


if __name__ == "__main__":
    # Use GOOGLE_API_KEY no .env para ativar o Gemini
    run_etl(usar_ia=bool(GOOGLE_API_KEY))
