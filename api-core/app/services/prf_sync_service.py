import io
import logging
import re
import threading
import zipfile
from datetime import datetime, timedelta
from urllib.parse import urljoin

import pandas as pd
import requests
from bs4 import BeautifulSoup
from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert

from app.core.database import SessionLocal
from app.models.models import PrfAccidentStat

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)

PRF_URL = urljoin("https://www.gov.br", "/prf/pt-br/acesso-a-informacao/dados-abertos/dados-abertos-da-prf")
DRIVE_DOWNLOAD_URL = "https://" + "drive.usercontent." + "google.com" + "/download"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}

MESES_PT = {
    1: "Janeiro", 2: "Fevereiro", 3: "Março", 4: "Abril",
    5: "Maio", 6: "Junho", 7: "Julho", 8: "Agosto",
    9: "Setembro", 10: "Outubro", 11: "Novembro", 12: "Dezembro"
}

DIAS_SEMANA_PT = {
    0: "Segunda-feira", 1: "Terça-feira", 2: "Quarta-feira",
    3: "Quinta-feira", 4: "Sexta-feira", 5: "Sábado", 6: "Domingo"
}

ULTIMA_SINCRONIZACAO: datetime | None = None
EM_EXECUCAO: bool = False
_sync_lock = threading.Lock()


def extrair_id_google_drive(url: str) -> str | None:
    padroes = [
        r"/file/d/([a-zA-Z0-9_-]+)",
        r"[?&]id=([a-zA-Z0-9_-]+)",
    ]
    for padrao in padroes:
        match = re.search(padrao, url)
        if match:
            return match.group(1)
    return None


def buscar_links_csv_prf(anos_alvo: list[str] | None = None) -> list[tuple[str, str]]:
    logger.info(f"Consultando página da PRF: {PRF_URL}")
    resp = requests.get(PRF_URL, headers=HEADERS, timeout=30)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")
    links_encontrados = []

    for a in soup.find_all("a", href=True):
        container = a.find_parent("tr") or a.find_parent("p") or a
        contexto = container.get_text(" ", strip=True).lower()
        href = urljoin(PRF_URL, a["href"])

        eh_ocorrencia = (
            ("agrupados por ocorrência" in contexto or "agrupados por ocorrencia" in contexto or "datatran" in href.lower())
            and "pessoa" not in contexto
            and "todas as causas" not in contexto
            and ("drive.google" in href.lower() or "usercontent.google" in href.lower() or ".csv" in href.lower() or ".zip" in href.lower())
        )

        if not eh_ocorrencia:
            continue

        if anos_alvo and not any(str(ano) in contexto or str(ano) in href for ano in anos_alvo):
            continue

        links_encontrados.append((contexto[:60], href))

    vistos = set()
    unicos = []
    for titulo, href in links_encontrados:
        if href not in vistos:
            vistos.add(href)
            unicos.append((titulo, href))

    logger.info(f"Encontrados {len(unicos)} arquivos de ocorrência.")
    return unicos


def baixar_dataframe(url: str) -> pd.DataFrame:
    logger.info(f"Baixando: {url}")
    session = requests.Session()
    session.headers.update(HEADERS)

    file_id = extrair_id_google_drive(url)
    if file_id:
        resp = session.get(
            DRIVE_DOWNLOAD_URL,
            params={"id": file_id, "export": "download", "confirm": "t"},
            timeout=120
        )
    else:
        resp = session.get(url, timeout=120)

    resp.raise_for_status()
    conteudo = resp.content

    if zipfile.is_zipfile(io.BytesIO(conteudo)):
        with zipfile.ZipFile(io.BytesIO(conteudo)) as zf:
            csv_names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
            if not csv_names:
                raise ValueError("Nenhum CSV encontrado dentro do ZIP.")
            with zf.open(csv_names[0]) as f:
                return pd.read_csv(f, sep=";", encoding="latin1", low_memory=False)

    return pd.read_csv(io.BytesIO(conteudo), sep=";", encoding="latin1", low_memory=False)


def transformar_dados(df: pd.DataFrame) -> list[dict]:
    df.columns = [c.strip().lower() for c in df.columns]

    colunas_necessarias = {"data_inversa", "uf", "br", "tipo_acidente", "causa_acidente", "mortos", "feridos"}
    if not colunas_necessarias.issubset(set(df.columns)):
        faltando = colunas_necessarias - set(df.columns)
        raise ValueError(f"Colunas ausentes no CSV: {faltando}")

    df["incident_date"] = pd.to_datetime(df["data_inversa"], format="mixed", dayfirst=True, errors="coerce").dt.date
    df = df.dropna(subset=["incident_date"]).copy()

    df["uf"] = df["uf"].fillna("NA").astype(str).str.strip().str.upper().str[:2]
    df["br_clean"] = pd.to_numeric(df["br"], errors="coerce").fillna(0).astype(int).astype(str)
    df["highway"] = ("BR-" + df["br_clean"]).str[:20]

    df["accident_type"] = (
        df["tipo_acidente"]
        .fillna("Não informado")
        .astype(str).str.strip()
        .replace({"": "Não informado", "(null)": "Não informado"})
        .str[:100]
    )
    df["cause"] = (
        df["causa_acidente"]
        .fillna("Não informada")
        .astype(str).str.strip()
        .replace({"": "Não informada", "(null)": "Não informada"})
        .str[:150]
    )

    df["mortos"] = pd.to_numeric(df["mortos"], errors="coerce").fillna(0).astype(int)
    df["feridos"] = pd.to_numeric(df["feridos"], errors="coerce").fillna(0).astype(int)

    agrupado = (
        df.groupby(["incident_date", "uf", "highway", "accident_type", "cause"], as_index=False)
        .agg(
            total_accidents=("incident_date", "count"),
            total_deaths=("mortos", "sum"),
            total_injured=("feridos", "sum"),
        )
    )

    datas_dt = pd.to_datetime(agrupado["incident_date"])
    agrupado["year"] = datas_dt.dt.year
    agrupado["month"] = datas_dt.dt.month
    agrupado["month_name"] = agrupado["month"].map(MESES_PT)
    agrupado["day"] = datas_dt.dt.day
    agrupado["day_of_week"] = datas_dt.dt.dayofweek.map(DIAS_SEMANA_PT)

    return agrupado.to_dict(orient="records")


def salvar_no_postgres(registros: list[dict], batch_size: int = 2000) -> int:
    if not registros:
        return 0

    session = SessionLocal()
    try:
        for i in range(0, len(registros), batch_size):
            lote = registros[i:i + batch_size]
            stmt = insert(PrfAccidentStat).values(lote)

            upsert_stmt = stmt.on_conflict_do_update(
                constraint="uq_prf_stats_daily_slice",
                set_={
                    "total_accidents": stmt.excluded.total_accidents,
                    "total_deaths": stmt.excluded.total_deaths,
                    "total_injured": stmt.excluded.total_injured,
                    "imported_at": func.now(),
                }
            )
            session.execute(upsert_stmt)

        session.commit()
        logger.info(f"{len(registros)} registros sincronizados com sucesso no PostgreSQL.")
        return len(registros)
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def executar_sincronizacao(anos_alvo: list[str] | None = None) -> dict:
    global ULTIMA_SINCRONIZACAO

    links = buscar_links_csv_prf(anos_alvo=anos_alvo)
    total_arquivos = 0
    total_registros = 0

    for titulo, url in links:
        try:
            logger.info(f"Processando: {titulo}")
            df_bruto = baixar_dataframe(url)
            registros = transformar_dados(df_bruto)
            total_registros += salvar_no_postgres(registros)
            total_arquivos += 1
        except Exception as e:
            logger.error(f"Erro ao processar '{titulo}' ({url}): {e}")

    ULTIMA_SINCRONIZACAO = datetime.now()
    return {
        "arquivos_processados": total_arquivos,
        "registros_sincronizados": total_registros,
        "atualizado_em": ULTIMA_SINCRONIZACAO.strftime("%d/%m/%Y %H:%M:%S"),
    }


def sincronizar_com_trava(
    anos_alvo: list[str] | None = None,
    intervalo_horas: int = 12,
    forcar: bool = False
) -> dict:
    global EM_EXECUCAO

    with _sync_lock:
        if EM_EXECUCAO:
            return {
                "status": "em_andamento",
                "mensagem": "Uma sincronização com a PRF já está rodando neste momento."
            }

        if (
            not forcar
            and ULTIMA_SINCRONIZACAO is not None
            and (datetime.now() - ULTIMA_SINCRONIZACAO) < timedelta(hours=intervalo_horas)
        ):
            return {
                "status": "ignorado",
                "mensagem": (
                    f"Base já sincronizada recentemente em "
                    f"{ULTIMA_SINCRONIZACAO.strftime('%d/%m/%Y %H:%M:%S')}."
                )
            }

        EM_EXECUCAO = True

    try:
        resultado = executar_sincronizacao(anos_alvo=anos_alvo)
        return {
            "status": "sucesso",
            "mensagem": (
                f"Sincronização concluída: {resultado['registros_sincronizados']} registros "
                f"atualizados a partir de {resultado['arquivos_processados']} arquivo(s)."
            ),
            **resultado
        }
    except Exception as e:
        logger.error(f"Falha na sincronização com a PRF: {e}")
        return {
            "status": "erro",
            "mensagem": f"Erro ao sincronizar com a PRF: {str(e)}"
        }
    finally:
        EM_EXECUCAO = False


if __name__ == "__main__":
    print(sincronizar_com_trava(anos_alvo=["2026"], forcar=True))
