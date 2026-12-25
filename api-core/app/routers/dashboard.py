from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request
from fastapi.templating import Jinja2Templates
from sqlalchemy import desc, func
from sqlalchemy.orm import Session

# Ajuste os imports conforme a estrutura do seu projeto
from app.core.database import get_db
from app.models.models import PrfAccidentStat
from app.services.prf_sync_service import sincronizar_com_trava

BASE_DIR = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

router = APIRouter()


ORDEM_DIAS = {
    "Segunda-feira": 1, "Terça-feira": 2, "Quarta-feira": 3,
    "Quinta-feira": 4, "Sexta-feira": 5, "Sábado": 6, "Domingo": 7
}


def calcular_variacao(atual: int, anterior: int) -> float:
    if anterior == 0:
        return 100.0 if atual > 0 else 0.0
    return round(((atual - anterior) / anterior) * 100, 1)


@router.get("/dashboard")
def pagina_dashboard(request: Request, background_tasks: BackgroundTasks):
    agora = datetime.now()
    # Gera automaticamente informações para os últimos 3 anos, incluindo o ano atual
    anos_disponiveis = [agora.year - i for i in range(3)]

    background_tasks.add_task(
        sincronizar_com_trava,
        anos_alvo=[str(ano) for ano in anos_disponiveis],
        intervalo_horas=12
    )
    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "ano_atual": agora.year,
            "mes_atual": agora.month,
            "anos_disponiveis": anos_disponiveis,
        }
    )

@router.get("/api/dashboard/caminhoneiro")
def obter_dados_caminhoneiro(
    ano: int = Query(default_factory=lambda: datetime.now().year),
    mes: Optional[int] = Query(default=None, description="1 a 12; None = ano inteiro"),
    uf: Optional[str] = Query(default=None, description="Sigla do estado, ex: SP"),
    db: Session = Depends(get_db)
):
    filtros = [PrfAccidentStat.year == ano]
    if mes:
        filtros.append(PrfAccidentStat.month == mes)
    if uf:
        filtros.append(PrfAccidentStat.uf == uf.upper())

    # 1. Total de Ocorrências no Período
    total_acidentes = (
        db.query(func.coalesce(func.sum(PrfAccidentStat.total_accidents), 0))
        .filter(*filtros)
        .scalar()
    )

    # 2. Comparação com o Mês Anterior (Alta ou Baixa)
    mes_ref = mes if mes else datetime.now().month
    ano_ant = ano - 1 if mes_ref == 1 else ano
    mes_ant = 12 if mes_ref == 1 else mes_ref - 1

    filtros_atual = [PrfAccidentStat.year == ano, PrfAccidentStat.month == mes_ref]
    filtros_ant = [PrfAccidentStat.year == ano_ant, PrfAccidentStat.month == mes_ant]
    if uf:
        filtros_atual.append(PrfAccidentStat.uf == uf.upper())
        filtros_ant.append(PrfAccidentStat.uf == uf.upper())

    qtd_mes_atual = db.query(func.coalesce(func.sum(PrfAccidentStat.total_accidents), 0)).filter(*filtros_atual).scalar()
    qtd_mes_anterior = db.query(func.coalesce(func.sum(PrfAccidentStat.total_accidents), 0)).filter(*filtros_ant).scalar()
    variacao_pct = calcular_variacao(int(qtd_mes_atual), int(qtd_mes_anterior))

    # 3. GEOGRAFIA: Ranking das Rodovias com mais ocorrências
    ranking_rodovias = (
        db.query(
            PrfAccidentStat.highway,
            PrfAccidentStat.uf,
            func.sum(PrfAccidentStat.total_accidents).label("acidentes"),
        )
        .filter(*filtros)
        .group_by(PrfAccidentStat.highway, PrfAccidentStat.uf)
        .order_by(desc("acidentes"))
        .limit(8)
        .all()
    )

    # Ranking por Estado (UF)
    ranking_estados = (
        db.query(
            PrfAccidentStat.uf,
            func.sum(PrfAccidentStat.total_accidents).label("acidentes"),
        )
        .filter(PrfAccidentStat.year == ano, *([PrfAccidentStat.month == mes] if mes else []))
        .group_by(PrfAccidentStat.uf)
        .order_by(desc("acidentes"))
        .limit(10)
        .all()
    )

    # 4. TEMPO: Evolução Mensal e Dias da Semana
    filtros_ano = [PrfAccidentStat.year == ano]
    if uf:
        filtros_ano.append(PrfAccidentStat.uf == uf.upper())

    evolucao_mensal = (
        db.query(
            PrfAccidentStat.month,
            PrfAccidentStat.month_name,
            func.sum(PrfAccidentStat.total_accidents).label("acidentes"),
        )
        .filter(*filtros_ano)
        .group_by(PrfAccidentStat.month, PrfAccidentStat.month_name)
        .order_by(PrfAccidentStat.month)
        .all()
    )

    dias_semana_raw = (
        db.query(
            PrfAccidentStat.day_of_week,
            func.sum(PrfAccidentStat.total_accidents).label("acidentes"),
        )
        .filter(*filtros)
        .group_by(PrfAccidentStat.day_of_week)
        .all()
    )
    dias_semana = sorted(dias_semana_raw, key=lambda x: ORDEM_DIAS.get(x.day_of_week, 99))

    # 5. NATUREZA: Tipos e Causas
    top_tipos = (
        db.query(
            PrfAccidentStat.accident_type,
            func.sum(PrfAccidentStat.total_accidents).label("total"),
        )
        .filter(*filtros)
        .group_by(PrfAccidentStat.accident_type)
        .order_by(desc("total"))
        .limit(6)
        .all()
    )

    top_causas = (
        db.query(
            PrfAccidentStat.cause,
            func.sum(PrfAccidentStat.total_accidents).label("total"),
        )
        .filter(*filtros)
        .group_by(PrfAccidentStat.cause)
        .order_by(desc("total"))
        .limit(6)
        .all()
    )

    rodovia_critica = ranking_rodovias[0].highway if ranking_rodovias else "N/A"
    dia_critico = max(dias_semana, key=lambda x: x.acidentes).day_of_week if dias_semana else "N/A"

    return {
        "resumo": {
            "total_acidentes": int(total_acidentes),
            "mes_atual": int(qtd_mes_atual),
            "mes_anterior": int(qtd_mes_anterior),
            "variacao_pct": variacao_pct,
            "rodovia_critica": rodovia_critica,
            "dia_critico": dia_critico,
        },
        "geografia": {
            "rodovias": [
                {"rodovia": r.highway, "uf": r.uf, "acidentes": int(r.acidentes)}
                for r in ranking_rodovias
            ],
            "estados": [
                {"uf": e.uf, "acidentes": int(e.acidentes)}
                for e in ranking_estados
            ],
        },
        "tempo": {
            "mensal": [
                {"mes": m.month_name, "acidentes": int(m.acidentes)}
                for m in evolucao_mensal
            ],
            "dias_semana": [
                {"dia": d.day_of_week.replace("-feira", ""), "acidentes": int(d.acidentes)}
                for d in dias_semana
            ],
        },
        "natureza": {
            "tipos": [{"tipo": t.accident_type, "total": int(t.total)} for t in top_tipos],
            "causas": [{"causa": c.cause, "total": int(c.total)} for c in top_causas],
        },
    }
