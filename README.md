# analise2026

Análise semanal do padrão `___scalp4_Pedro_2026_` no WINFUT (Renko), com dashboard.

## Estrutura

| Pasta/arquivo | Conteúdo |
|---|---|
| `semanas/semana_<1º dia>_<N>R.csv` | CSV consolidado de cada semana (um tijolo por linha, com e sem sinal). É o que o dashboard lê. |
| `dados/precos_AAAA-MM-DD.csv` | Preços do dia reduzidos (só mudanças de preço, ordem cronológica). |
| `scripts/` | `reduce.py`, `renko.py`, `gerar_semana.py`, `gerar_dashboard.py`, `modelo_dashboard.tpl` (modelo interno do dashboard, não é para abrir), `analise_medias.py` (estudo das médias e filtros) `avaliar_operacional.py` (mede os candidatos de operacional), `htf.py` (médias 27 e 55 do 42R e do 98R), `analise_contexto.py` (efeito do 42R/98R a favor ou contra) `anotar_prints.py` (anota as capturas do Profit com as setas e os sinais calculados), `toques.py` (retorno às médias: detecta os toques em 14 médias/VWAPs e simula a entrada no toque e na virada de box) e `analise_toques.py` (ranking das médias, horários, confluências). |
| `imagens/` | Print do Profit anotado mostrando como cada sinal é analisado. `imagens/prints/` traz as 14 capturas anotadas de 23 a 27/11 e `conferencia_setas.csv`. |
| `dashboard.html` | Dashboard. Abre no navegador, carrega as semanas deste repositório e aceita arrastar um CSV. |

## Fluxo para uma nova semana

1. No Profit: Arquivo → Exportar Dados Históricos → Intervalo "Trade", um dia por vez (mais o dia útil anterior, só para aquecer os indicadores).
2. Reduzir: `tac <bruto.csv> | python -I scripts/reduce.py > dados/precos_AAAA-MM-DD.csv` e apagar o bruto.
3. Gerar a semana: `python -I scripts/gerar_semana.py --ticks 23 --aquecimento <dia> --dias <d1,d2,...>`.
4. Gerar o dashboard: `python -I scripts/gerar_dashboard.py`.
5. Subir para este repositório (`git add . && git commit && git push`).

## Regras usadas

- Renko 23R = 23 ticks × 5 pts = 115 pts por tijolo. O Renko recomeça a cada dia.
- Stop de 2 tijolos (230 pts) e gain de 5 tijolos (575 pts) para o 23R; janela 09:00–14:00.
- Sinal calculado pela lógica literal do indicador (`abertura` = abertura do tijolo). Conferido com as setas do Profit na segunda 23/11 (candles 24, 28 e 29).
- A grade do Renko é ancorada no primeiro preço do dia; o gap de abertura é preenchido com tijolos (arredondado para cima) e eles alimentam as médias, mas não são operáveis.

## Operacional proposto (semana 23–27/11/2026, 23R)

Só o 1º e o 2º sinal do episódio, fechamento atravessando 2 ou 3 médias, depois das 10:00, stop 230 / gain 575: 25 trades, 48% de acerto, +167 pts por trade, positivo nos 5 dias. Foi escolhido olhando a mesma semana, então precisa ser confirmado em semanas novas (`python -I scripts/avaliar_operacional.py <csv>` mede os mesmos candidatos sem reotimizar).

## Retorno à média (aba "Retorno à média" do dashboard)

- Médias: MME 9, 17, 25, 29, 42 e 55 do 23R; MME 20 e 72 do 20R; MME 27 e 55 do 42R e do 98R; VWAP diária e semanal (calculada dos dados de 1 minuto, validada contra o Profit).
- Toque: o preço estava a ≥ 1 tijolo da média (2 tijolos fechados do mesmo lado) e volta a encostar. Entrada no toque = ordem limite no nível; entrada na virada = 1º tijolo a favor depois do toque (se a média não foi rompida por 2 tijolos).
- Vários toques no mesmo movimento (até 5 min, mesmo lado) formam um cluster: use "só o 1º toque" para não contar a mesma subida várias vezes (373 toques = 137 movimentos na semana 23–27/11).
- `python -I scripts/anotar_trades.py` marca nas capturas do Profit (`imagens/prints/toques/`) os 28 trades de venda no toque de média lenta (posição aproximada: horário do eixo + nível da média); o dashboard mostra essa captura ao abrir o trade.
- Cada trade tem um gráfico reconstruído e o link da captura do Profit que cobre o horário.
- `python -I scripts/toques.py --dias <d1,d2,...>` gera `semanas/toques_*.csv`, `rejeicao_*.csv` e `toques_graficos_*.json` (precisa de `dados/WINZ26_F_0_1min_*.csv` para a VWAP).

## Guia e melhor operacional (aba inicial do dashboard)

Glossário com exemplos reais, desenhos explicativos, o melhor operacional e a melhor confluência (busca de até 3 filtros, ordenada pela expectativa conservadora), melhores confluências por payoff e por acerto, e quantos tijolos o preço anda a favor. Tudo é recalculado no navegador a partir dos CSVs de toques, então se atualiza sozinho a cada semana nova.

## Gatilho no Renko menor

`python -I scripts/gatilho.py --dias <d1,d2,...>` (depois de `toques.py`) reconstrói o 15R e o 20R, espera o 1º tijolo a favor depois de cada toque do 23R e simula stop (100/150/230/estrutural) e gain (345/575/805). O resultado aparece na seção 3c da aba Guia.

## Regra do topo da zona e comparacao de media

`toques.py` grava `c_nivel`, `c_fill` e `c_S*_T*`: ordem limite na media mais alta (venda) ou mais baixa (compra) a ate 1 tijolo do nivel tocado, executada so se o preco chegar la em 30 min sem se afastar 2 tijolos. A aba Guia compara essa regra realista com a escolha com antevisao (secao 3d) e traz um comparador de media, padrao MME 29 (secao 3a).

## Semana com outros Renkos (ex.: 16-19/11 com 24R / 43R / 107R)

1. Exportar do Profit: Trade de cada dia da semana (um por vez) e o 1 Minuto do periodo (VWAP) mais as 2 semanas anteriores (aquecimento). O Profit so guarda ticks dos ultimos dias; para dias antigos use `python -I scripts/sintetizar_precos.py --csv <1min.csv> --so_se_faltar` (ticks aproximados, listados em `dados/SINTETICOS.txt`).
2. `python -I scripts/gerar_semana.py --ticks 24 --ctx 43,107 --aquecimento <dia anterior> --dias <d1,...>`
3. `python -I scripts/toques.py --ticks 24 --r15 43 --r60 107 --dias <d1,...>` e `python -I scripts/gatilho.py --ticks 24 --dias <d1,...>`
4. `python -I scripts/gerar_dashboard.py`. O dashboard converte semanas com outro tijolo para pts equivalentes ao 23R (tijolos x 115) para somar as semanas.
5. Calibracao da grade do 15 min e do 60 min (`htf.GRADE`): comparar com a legenda do Profit no fim de um dia (43R: +98, 107R: -40).

## Muitas semanas de uma vez

- `bash scripts/rodar_todas.sh` reprocessa toques e gatilho das 8 semanas (5 min / 15 min / 60 min por semana: 29/54/107, 37/67/128, 34/62/126, 31/57/119, 40/77/159, 32/59/135, 24/43/107, 23/42/98). Edite a lista no script para novas semanas.
- Semanas antes de 16/11 usam ticks aproximados do gráfico de 1 minuto (`sintetizar_precos.py`, ativo WINFUT, set a out/2026).
- Dias com gap de abertura maior que 60 tijolos (05/10 e 26/10) ficam fora dos toques e do scalp4.
- O dashboard abre na aba "Guia e melhor operacional": semanas com stop/alvo reais, melhor operacional, média x horário, toque x virada, validação entre semanas. O seletor "1º toque / último toque" muda todas as tabelas.

## Limitações

- O histograma do MACD calculado difere cerca de 47 pts do Profit.
- O viés do gráfico 98R (60 min) não está incluído.
- Resultados de poucas semanas não são conclusivos.
