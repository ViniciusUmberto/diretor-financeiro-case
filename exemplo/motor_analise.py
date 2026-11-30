"""Versão simplificada e independente do motor de análises do Diretor Financeiro.

No sistema real, os lançamentos vêm do banco (PostgreSQL) depois da importação
das DREs exportadas do Nibo. Aqui eles vêm de um CSV com dados fictícios, para
que qualquer pessoa consiga rodar e ver a lógica funcionando.

Regras do modelo de dados:
- Resultado operacional = soma das contas dos grupos Receitas, Custos e Despesas.
- Saídas têm valor negativo; entradas, positivo.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import IntEnum

import numpy as np
import pandas as pd

GRUPOS_OPERACIONAIS = ("RECEITAS", "CUSTOS", "DESPESAS")
MESES = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]


# ---------------------------------------------------------------- importação
class TipoNo(IntEnum):
    KPI = 0
    GRUPO = 1
    SUBGRUPO = 2
    CONTA = 3
    TOTALIZADOR = 4


def classificar_no_arvore(descricao_original: str) -> TipoNo:
    """Descobre o papel de cada linha da DRE exportada pelo Nibo.

    O relatório chega como uma lista plana de linhas; a hierarquia está
    escondida na forma do texto (setas, letras entre parênteses, sinais).
    """
    descricao = str(descricao_original).strip().upper()

    if "%" in descricao or "÷" in descricao:
        return TipoNo.KPI
    if descricao.startswith("↑") or descricao.startswith("↓"):
        return TipoNo.CONTA
    if "=" in descricao:
        return TipoNo.TOTALIZADOR
    if re.search(r"\([A-Z](?:[+-][A-Z])+\)", descricao):
        return TipoNo.TOTALIZADOR
    if "(" in descricao and ")" in descricao:
        return TipoNo.GRUPO
    return TipoNo.SUBGRUPO


# ---------------------------------------------------------------- formatação
def moeda(v: float) -> str:
    s = f"{abs(v):,.0f}".replace(",", ".")
    return f"-R$ {s}" if v < 0 else f"R$ {s}"


def pct(v: float) -> str:
    return f"{v:.1f}%".replace(".", ",")


def _chave_periodo(p: str) -> tuple[int, int]:
    mes, ano = p.split("/")
    return int(ano), MESES.index(mes)


@dataclass
class Resposta:
    titulo: str
    paragrafos: list[str]
    tabela: pd.DataFrame | None = field(default=None)

    def __str__(self) -> str:
        texto = f"\n## {self.titulo}\n" + "\n".join(self.paragrafos)
        if self.tabela is not None and not self.tabela.empty:
            texto += "\n\n" + self.tabela.to_string(index=False)
        return texto


# ---------------------------------------------------------------- análises
class Analise:
    """Análises sobre um recorte (uma empresa ou um grupo consolidado)."""

    def __init__(self, df: pd.DataFrame, periodo: str):
        self.df = df
        self.meses = sorted(df["periodo"].unique(), key=_chave_periodo)
        self.periodo = periodo

    def anterior(self, periodo: str) -> str | None:
        i = self.meses.index(periodo)
        return self.meses[i - 1] if i > 0 else None

    def meses_ate(self, periodo: str) -> list[str]:
        return self.meses[: self.meses.index(periodo) + 1]

    def contas(self, periodo: str) -> pd.Series:
        d = self.df[self.df["periodo"] == periodo]
        d = d[d["grupo"].str.upper().str.startswith(GRUPOS_OPERACIONAIS)]
        return d.groupby(["grupo", "conta"])["valor"].sum()

    def kpis(self, periodo: str) -> dict:
        d = self.df[self.df["periodo"] == periodo]
        por_grupo = d.groupby(d["grupo"].str.upper())["valor"].sum()
        receita = por_grupo.get("RECEITAS", 0.0)
        custos = por_grupo.get("CUSTOS", 0.0)
        despesas = por_grupo.get("DESPESAS", 0.0)
        resultado = receita + custos + despesas
        return {
            "receita": receita,
            "custos": custos,
            "despesas": despesas,
            "resultado": resultado,
            "margem": (resultado / receita * 100) if receita else 0.0,
        }

    # -- "Por que o resultado mudou?"
    def ponte(self, de: str | None = None, para: str | None = None, limite: int = 5) -> Resposta:
        para = para or self.periodo
        de = de or self.anterior(para)
        ka, kb = self.kpis(de), self.kpis(para)
        delta = kb["resultado"] - ka["resultado"]

        dif = self.contas(para).subtract(self.contas(de), fill_value=0)
        dif = dif[dif.abs() >= 0.5]
        ajudaram = dif[dif > 0].sort_values(ascending=False).head(limite)
        atrapalharam = dif[dif < 0].sort_values().head(limite)

        verbo = "melhorou" if delta >= 0 else "piorou"
        par = [f"O resultado operacional {verbo} {moeda(abs(delta))}: de {moeda(ka['resultado'])} em {de} para {moeda(kb['resultado'])} em {para}."]
        if not atrapalharam.empty:
            par.append("Pesou contra: " + "; ".join(f"{c} ({moeda(v)})" for (_, c), v in atrapalharam.head(3).items()) + ".")
        if not ajudaram.empty:
            par.append("Ajudou: " + "; ".join(f"{c} (+{moeda(v)})" for (_, c), v in ajudaram.head(3).items()) + ".")

        tabela = pd.DataFrame(
            [(c, g, round(v, 2)) for (g, c), v in pd.concat([atrapalharam, ajudaram]).sort_values().items()],
            columns=["Conta", "Grupo", "Efeito no resultado"],
        )
        return Resposta(f"Por que o resultado {verbo}: {de} → {para}", par, tabela)

    # -- "O que está fora do padrão?"
    def fora_do_padrao(self, periodo: str | None = None, minimo_pct: float = 40.0) -> Resposta:
        """Compara cada conta com a média dos 6 meses anteriores.

        Uma conta só é sinalizada se a diferença for relevante em valor
        (pelo menos 1% da receita média ou R$ 1.000) E em percentual.
        """
        p = periodo or self.periodo
        anteriores = self.meses_ate(p)[:-1][-6:]
        if len(anteriores) < 2:
            return Resposta("Histórico insuficiente", ["São necessários pelo menos 2 meses anteriores."])

        receita_media = np.mean([self.kpis(m)["receita"] for m in anteriores]) or 1
        limiar = max(1000.0, abs(receita_media) * 0.01)

        hist = pd.concat([self.contas(m).rename(m) for m in anteriores], axis=1).fillna(0)
        tabela = pd.concat([self.contas(p).rename("atual"), hist.mean(axis=1).rename("media")], axis=1).fillna(0)
        tabela["efeito"] = tabela["atual"] - tabela["media"]
        tabela["var_%"] = np.where(tabela["media"].abs() > 0, tabela["efeito"] / tabela["media"].abs() * 100, np.nan)

        flag = tabela[(tabela["efeito"].abs() >= limiar) & ((tabela["var_%"].abs() >= minimo_pct) | tabela["var_%"].isna())]
        flag = flag.reindex(flag["efeito"].abs().sort_values(ascending=False).index).head(10)

        pioras = int((flag["efeito"] < 0).sum())
        par = [f"Comparei cada conta de {p} com a média dos {len(anteriores)} meses anteriores: {len(flag)} fora do padrão, {pioras} piorando o resultado."]
        saida = flag.reset_index().rename(columns={"conta": "Conta", "grupo": "Grupo"}).round(2)
        return Resposta(f"Contas fora do padrão em {p}", par, saida)
