# compound-interest

Você quer saber quanto seu dinheiro vira se você guardar um valor todo
mês — e quanto desse resultado é seu esforço e quanto é o juro
trabalhando por você. Calculadora de site não mostra a conta, não
exporta a tabela e some quando você fecha a aba. Esta ferramenta simula
mês a mês no seu terminal, com a matemática aberta no código.

## Uso

Sem dependências: só Python 3.10+.

```bash
# R$ 10.000 iniciais + R$ 500 por mês, 10,5% ao ano, por 10 anos
python compound_interest.py --principal 10000 --monthly 500 --rate 10.5 --years 10

# evolução ano a ano
python compound_interest.py --monthly 500 --rate 10.5 --years 20 --yearly

# valores no formato que você digita, tabela mensal em CSV
python compound_interest.py --principal 10.000,00 --monthly 500,00 \
    --rate 10,5 --months 120 --csv simulacao.csv

# aporte no início do mês e saída em JSON pra outro script consumir
python compound_interest.py --monthly 500 --rate 10.5 --years 10 \
    --contribution-at-start --json
```

Saída do primeiro comando:

```text
Você colocou:   R$ 70.000,00
Juros geraram:  R$ 59.717,04
Saldo final:    R$ 129.717,04
```

## Decisões técnicas

- **Taxa anual vira mensal pela conversão efetiva, não dividindo por
  12.** Dividir é o erro clássico: 12% ao ano não são 1% ao mês,
  porque 1% ao mês rende 12,68% ao ano. A conversão correta é
  `(1 + taxa_anual) ** (1/12) - 1`, e é ela que mantém sua simulação
  honesta ao longo de 120 meses.
- **Dinheiro em `Decimal`, não em `float`.** Float binário não
  representa centavos exatamente e o erro acumula mês a mês. Aqui o
  saldo só é arredondado pra exibição; a simulação carrega a precisão
  inteira até o fim.
- **Simulação mês a mês, não fórmula fechada.** A fórmula fechada é
  mais curta, mas não gera a tabela mensal, não aceita aporte no
  início ou no fim do mês e esconde onde o dinheiro cresceu. O loop
  custa nada e entrega a evolução inteira pra você conferir.
- **Entrada no seu formato.** `10000`, `10000.50` e `10.000,50` são o
  mesmo valor pra ferramenta — quem digita não deveria traduzir número
  pra máquina.
- **CSV não sobrescreve sem `--force`.** Sua simulação anterior é um
  arquivo seu; apagar ela por um comando repetido é erro bobo que
  custa caro.

## Trade-off

A taxa é constante durante todo o prazo: é uma simulação de cenário,
não uma previsão. Inflação, imposto e taxa de custódia ficam fora de
propósito — cada um é uma decisão sua sobre o cenário, e embutir todos
transformaria uma ferramenta pequena numa planilha que ninguém confere.
Você roda cenários diferentes mudando `--rate` e compara.

## Testes

```bash
python -m pytest
```

Cobrem a conversão efetiva da taxa (o erro de dividir por 12), o saldo
contra a fórmula fechada, a soma dos aportes, aporte no início vs. fim
do mês, taxa zero, simulação vazia e o parse/formatação de valores em
real.
