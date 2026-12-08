"""Leitura, normalização e exportação da base de vendas."""

import argparse
import csv
from decimal import Decimal
from pathlib import Path

import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parents[1] / "data" / "sales.csv"
COLUNAS = (
    "pedido_id", "data", "cliente", "produto", "categoria", "cidade",
    "quantidade", "preco_unitario", "status",
)
DIMENSOES = ("cliente", "produto", "categoria", "cidade")
STATUS = {
    "concluido": "Concluído",
    "cancelado": "Cancelado",
    "pendente": "Pendente",
}


def carregar(caminho: Path = BASE) -> pd.DataFrame:
    with caminho.open(encoding="utf-8-sig", newline="") as arquivo:
        cabecalho = arquivo.readline()
    separador = ";" if ";" in cabecalho else ","
    nomes = [nome.strip() for nome in next(csv.reader([cabecalho], delimiter=separador), [])]
    if len(nomes) != len(set(nomes)):
        raise ValueError("O CSV contém nomes de colunas duplicados.")
    faltantes = set(COLUNAS).difference(nomes)
    if faltantes:
        raise ValueError(f"Colunas obrigatórias ausentes: {', '.join(sorted(faltantes))}.")
    dados = pd.read_csv(caminho, sep=separador, dtype="string", encoding="utf-8-sig")
    dados.columns = dados.columns.str.strip()
    dados = dados.loc[:, list(COLUNAS)].apply(lambda coluna: coluna.str.strip())
    dados = dados.replace("", pd.NA)
    datas = pd.to_datetime(dados["data"], format="%Y-%m-%d", errors="coerce")
    datas_br = pd.to_datetime(dados["data"], format="%d/%m/%Y", errors="coerce")
    dados["data"] = datas.fillna(datas_br)
    dados["status"] = (
        dados["status"].str.normalize("NFKD").str.encode("ascii", errors="ignore")
        .str.decode("ascii").str.casefold().map(STATUS)
    )
    quantidade = pd.to_numeric(dados["quantidade"].where(
        dados["quantidade"].str.fullmatch(r"[0-9]{1,6}")
    ), errors="coerce")
    preco = dados["preco_unitario"].str.replace(",", ".", regex=False)
    preco = preco.where(preco.str.fullmatch(r"[0-9]{1,6}(\.[0-9]{1,2})?"))
    centavos = preco.map(lambda valor: int(Decimal(valor) * 100), na_action="ignore")
    dados["quantidade"] = quantidade.where(quantidade.gt(0))
    dados["preco_centavos"] = centavos
    dados = dados.drop(columns="preco_unitario").dropna(
        subset=["pedido_id", "data", "status", "quantidade", "preco_centavos"]
    )
    dados = dados.assign(
        quantidade=dados["quantidade"].astype("int64"),
        preco_centavos=dados["preco_centavos"].astype("int64"),
    )
    dados[list(DIMENSOES)] = dados[list(DIMENSOES)].fillna("Não informado")
    dados = dados.drop_duplicates()
    por_pedido = dados.groupby("pedido_id")[["data", "cliente", "status"]].nunique()
    if (por_pedido > 1).any().any():
        raise ValueError("Há pedidos com datas, clientes ou status conflitantes.")
    return dados.assign(
        receita_centavos=np.multiply(dados["quantidade"], dados["preco_centavos"])
    ).reset_index(drop=True)


def csv_tratado(dados: pd.DataFrame) -> str:
    exportacao = dados.assign(
        preco_unitario=dados["preco_centavos"] / 100,
        receita=dados["receita_centavos"] / 100,
    )
    return exportacao[[*COLUNAS, "receita"]].to_csv(
        index=False, sep=";", decimal=",", float_format="%.2f", date_format="%Y-%m-%d"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Limpa e exporta um CSV de vendas.")
    parser.add_argument("--entrada", type=Path, default=BASE)
    parser.add_argument("--saida", type=Path, default=BASE.with_stem("sales_tratado"))
    opcoes = parser.parse_args()
    if opcoes.entrada.resolve() == opcoes.saida.resolve():
        parser.error("Escolha uma saída diferente do arquivo de entrada.")
    vendas = carregar(opcoes.entrada)
    opcoes.saida.write_text(csv_tratado(vendas), encoding="utf-8")
    print(f"{len(vendas)} linhas válidas exportadas para {opcoes.saida}")
