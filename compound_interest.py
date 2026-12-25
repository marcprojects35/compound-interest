#!/usr/bin/env python3
"""Calculadora de juros compostos com aportes mensais.

Simula, mês a mês, quanto um valor inicial mais aportes mensais viram
ao longo do tempo. Dinheiro é calculado com Decimal: float binário
acumula erro de centavos em simulações longas, e centavo errado em
ferramenta financeira destrói a confiança de quem usa.
"""

import argparse
import csv
import json
import sys
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

CENT = Decimal("0.01")


def money(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def monthly_rate(annual_percent: Decimal) -> Decimal:
    """Converte taxa anual efetiva para a taxa mensal equivalente.

    Dividir a taxa anual por 12 superestima o rendimento: 12% ao ano
    não são 1% ao mês (1% ao mês rende 12,68% ao ano). A conversão
    correta é (1 + taxa_anual) ** (1/12) - 1.
    """
    annual = annual_percent / Decimal(100)
    return (Decimal(1) + annual) ** (Decimal(1) / Decimal(12)) - Decimal(1)


@dataclass(frozen=True)
class MonthRow:
    month: int
    contribution: Decimal
    interest: Decimal
    balance: Decimal


@dataclass(frozen=True)
class Result:
    principal: Decimal
    total_contributed: Decimal
    total_interest: Decimal
    final_balance: Decimal
    rows: tuple[MonthRow, ...]


def simulate(
    principal: Decimal,
    monthly_contribution: Decimal,
    annual_rate_percent: Decimal,
    months: int,
    *,
    contribution_at_start: bool = False,
) -> Result:
    if principal < 0:
        raise ValueError("o valor inicial não pode ser negativo")
    if monthly_contribution < 0:
        raise ValueError("o aporte mensal não pode ser negativo")
    if annual_rate_percent <= Decimal(-100):
        raise ValueError("a taxa anual precisa ser maior que -100%")
    if months < 1:
        raise ValueError("o prazo precisa ser de pelo menos 1 mês")
    if principal == 0 and monthly_contribution == 0:
        raise ValueError("informe um valor inicial ou um aporte mensal")

    rate = monthly_rate(annual_rate_percent)
    balance = principal
    total_interest = Decimal(0)
    rows: list[MonthRow] = []

    for month in range(1, months + 1):
        if contribution_at_start:
            balance += monthly_contribution
            interest = balance * rate
            balance += interest
        else:
            interest = balance * rate
            balance += interest + monthly_contribution
        total_interest += interest
        rows.append(
            MonthRow(
                month=month,
                contribution=monthly_contribution,
                interest=money(interest),
                balance=money(balance),
            )
        )

    total_contributed = principal + monthly_contribution * months
    return Result(
        principal=money(principal),
        total_contributed=money(total_contributed),
        total_interest=money(total_interest),
        final_balance=money(balance),
        rows=tuple(rows),
    )


def format_brl(value: Decimal) -> str:
    text = f"{value:,.2f}"  # 1,234.56
    return "R$ " + text.replace(",", "X").replace(".", ",").replace("X", ".")


def parse_decimal(text: str) -> Decimal:
    """Aceita 1000, 1000.50 e 1.000,50 — o formato que você digitar."""
    cleaned = text.strip().replace("R$", "").strip()
    if "," in cleaned:
        cleaned = cleaned.replace(".", "").replace(",", ".")
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        raise argparse.ArgumentTypeError(f"valor inválido: {text!r}") from None


def write_csv(result: Result, path: Path, *, force: bool) -> None:
    if path.exists() and not force:
        raise ValueError(f"{path} já existe; use --force para sobrescrever")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["mes", "aporte", "juros_no_mes", "saldo"])
        for row in result.rows:
            writer.writerow([row.month, row.contribution, row.interest, row.balance])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Simule juros compostos com aportes mensais, mês a mês."
    )
    parser.add_argument("--principal", type=parse_decimal, default=Decimal(0),
                        help="valor inicial (ex.: 10000 ou 10.000,00)")
    parser.add_argument("--monthly", type=parse_decimal, default=Decimal(0),
                        help="aporte mensal (ex.: 500)")
    parser.add_argument("--rate", type=parse_decimal, required=True,
                        help="taxa anual efetiva em %% (ex.: 10.5)")
    parser.add_argument("--years", type=int, default=None, help="prazo em anos")
    parser.add_argument("--months", type=int, default=None, help="prazo em meses")
    parser.add_argument("--contribution-at-start", action="store_true",
                        help="aporte no início do mês (padrão: fim do mês)")
    parser.add_argument("--yearly", action="store_true",
                        help="mostra a evolução ano a ano")
    parser.add_argument("--csv", type=Path, default=None,
                        help="exporta a tabela mensal para este arquivo CSV")
    parser.add_argument("--json", action="store_true", help="saída em JSON")
    parser.add_argument("--force", action="store_true",
                        help="sobrescreve o CSV se ele já existir")
    args = parser.parse_args(argv)

    if (args.years is None) == (args.months is None):
        parser.error("informe exatamente um prazo: --years ou --months")
    months = args.years * 12 if args.years is not None else args.months

    try:
        result = simulate(
            args.principal,
            args.monthly,
            args.rate,
            months,
            contribution_at_start=args.contribution_at_start,
        )
        if args.csv is not None:
            write_csv(result, args.csv, force=args.force)
    except ValueError as error:
        print(f"erro: {error}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps({
            "valor_inicial": str(result.principal),
            "total_aportado": str(result.total_contributed),
            "total_em_juros": str(result.total_interest),
            "saldo_final": str(result.final_balance),
            "meses": months,
        }, ensure_ascii=False, indent=2))
        return 0

    if args.yearly:
        for row in result.rows:
            if row.month % 12 == 0 or row.month == months:
                print(f"ano {row.month // 12 or 1:>2} (mês {row.month:>3}): "
                      f"{format_brl(row.balance)}")
        print()

    print(f"Você colocou:   {format_brl(result.total_contributed)}")
    print(f"Juros geraram:  {format_brl(result.total_interest)}")
    print(f"Saldo final:    {format_brl(result.final_balance)}")
    if args.csv is not None:
        print(f"Tabela mensal:  {args.csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
