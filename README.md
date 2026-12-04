# show-typers

Teste de digitação no terminal, no estilo do monkeytype. Você escolhe o modo (por tempo ou por quantidade de palavras), um dicionário, as opções de texto (pontuação, números, símbolos, maiúsculas, diacríticos) e a duração ou a quantidade de palavras; as palavras aparecem na cor normal do terminal e ganham cor conforme você digita (verde para certo, vermelho para errado, vermelho sublinhado para o que foi pulado). WPM, raw e precisão são atualizados ao vivo; no final aparecem o resultado e um gráfico de WPM, raw e burst ao longo do tempo, com os erros de cada segundo marcados em vermelho.

Usa apenas a biblioteca padrão (`curses`), então roda em Linux, macOS e WSL. No Windows nativo é preciso instalar `windows-curses`.

## Como rodar

```bash
make install   # cria o .venv com as dependências de desenvolvimento (uv)
make run       # ou: python3 -m show_typers [--words-dir CAMINHO]
```

Teclas:

| Tela        | Tecla              | Ação                                         |
|-------------|--------------------|----------------------------------------------|
| Menus       | `↑`/`↓` ou `k`/`j` | navegar                                      |
| Menus       | `enter` / `esc`    | confirmar / voltar (na tela inicial, sair)   |
| Inicial     | `espaço`/`enter` sobre um modo   | escolher o modo (time ou words) |
| Inicial     | `espaço`/`enter` sobre uma opção | ligar/desligar a opção         |
| Digitação   | `espaço`           | ir para a próxima palavra                    |
| Digitação   | `backspace`        | apagar; volta para a palavra anterior se ela estiver errada |
| Digitação   | `tab`              | recomeçar a mesma rodada (mesmas palavras e, se houver, o mesmo fantasma) |
| Digitação   | `shift+tab`        | começar uma rodada nova, com palavras novas e sem fantasma |
| Digitação   | `esc`              | voltar ao menu                               |
| Resultado   | `←`/`→`, `enter`   | escolher entre repeat, next, menu e quit (sem atalhos de letra, para não capturar o que foi digitado após o fim do tempo) |
| Resultado   | `tab` / `esc`      | atalhos para next / voltar ao menu           |

O tempo só começa a contar na primeira tecla. O modo e as opções escolhidos na tela inicial são mantidos ao voltar para ela.

A tela inicial tem três seções, nesta ordem: MODE, OPTIONS e DICTIONARY. Modo e opções são ajustados no lugar; confirmar um dicionário avança para a próxima etapa. A dica no rodapé muda conforme a seleção (`enter select mode`, `enter toggle` ou `enter continue`). Quando os dicionários não cabem na altura do terminal, a lista rola junto com a seleção, e `↑`/`↓` ao lado dela indicam que há itens acima ou abaixo. Depois do dicionário (e do item do grupo, se houver), o próximo menu depende do modo:

- **time**: DURATION, com 15s, 30s, 45s, 60s ou custom (em segundos). A rodada termina quando o tempo acaba.
- **words**: WORDS, com 10, 25, 50, 100 ou custom (em palavras). O texto tem só essa quantidade de palavras, e a rodada termina ao digitar corretamente a última palavra ou ao encerrá-la com espaço. Durante a rodada, o contador mostra as palavras concluídas (`07/25`).

A tela inicial já vem com Portuguese selecionado (`DEFAULT_SOURCE_NAME` em `__main__.py`, comparado com o nome exibido na lista, sem diferenciar maiúsculas); se nenhum item tiver esse nome, a seleção começa no primeiro. A duração já vem em 30s e a quantidade de palavras em 25 (`DEFAULT_DURATION_SECONDS` e `DEFAULT_WORD_COUNT` em `ui/setup_menu.py`).

## Dicionários

Cada arquivo `.json` em `words/` é um dicionário (UTF-8):

```json
{
    "group": "Portuguese",
    "label": "1k",
    "words": ["casa", "tempo", "ação"]
}
```

- `group` (opcional): dicionários com o mesmo `group` aparecem como um único item na tela inicial, com o nome do grupo seguido de `→`. Ao confirmá-lo, uma segunda lista mostra os `label` do grupo; `esc` volta à tela inicial, e `esc` na duração volta a essa lista. No título da rodada aparecem o grupo e o rótulo (`Portuguese · 1k · 30s`).
- `label`: texto exibido na lista de dicionários (ou na lista do grupo). A lista é ordenada pelo nome exibido (grupo ou, sem grupo, rótulo) e, dentro de um grupo, pelo rótulo, em ordem natural: números nos nomes são comparados pelo valor (`1k`, `2k`, `10k`, `100k`, e não `1k`, `10k`, `100k`, `2k`). Um rótulo `default` (sem diferenciar maiúsculas e espaços em volta) fica em primeiro no grupo e já vem selecionado ao abri-lo.
- `words`: lista de palavras. Uma entrada com espaço (ex.: `"nicht nur"`) é digitada como palavras em sequência.

Chaves desconhecidas são ignoradas, então novas configurações por dicionário entram como novas chaves. Um arquivo inválido interrompe a inicialização com uma mensagem indicando o arquivo e o problema.

Além dos arquivos, a lista termina com **Random**, que gera sequências de 2 a 7 caracteres aleatórios em vez de palavras. Nele, as opções de texto definem quais caracteres entram no sorteio (tabela abaixo).

## Opções de texto

| Opção        | Ligada, em um dicionário                                     | Desligada                    | Ligada, no Random            |
|--------------|--------------------------------------------------------------|------------------------------|------------------------------|
| Punctuation  | agrupa as palavras em frases de 3 a 12 palavras, terminadas em `.`, `?` ou `!`, com `,`, `;`, `:`, aspas e parênteses ocasionais | palavras soltas; a pontuação do dicionário vira espaço (`guarda-chuva` → `guarda chuva`) | sorteia também `.,;:!?'"()-` |
| Numbers      | intercala números de 1 a 4 dígitos entre as palavras (~12% das vezes); com pontuação, eles também são pontuados | sem números; os do dicionário viram espaço (`mp3player` → `mp player`) | sorteia também dígitos |
| Symbols      | mantém os símbolos do dicionário (`R$`, `a+b`)              | os símbolos do dicionário viram espaço (`a+b` → `a b`) | sorteia também `@#$%&*+=<>/\|^~_` |
| Capitals     | mantém as palavras como estão no dicionário; com pontuação, maiúscula no início de cada frase e, aleatoriamente, após `;` e `:` | tudo em minúsculas | sorteia também maiúsculas |
| Diacritics   | mantém acentos e cedilha                                     | remove os diacríticos (`ação` → `acao`) | sorteia também letras acentuadas |

Desligar uma opção remove do vocabulário do dicionário o que ela controla; pontuação, números e símbolos viram espaço, separando as partes em palavras, e entradas que ficam vazias (como `123` sem números) saem do sorteio. Símbolo é a categoria Unicode de símbolos (`$+<=>^|~`, `°`, `€`…) mais `@#%&*/\_`; pontuação é o resto da categoria Unicode de pontuação (`is_symbol` e `is_punctuation` em `vocabulary.py`). No Random, as letras minúsculas estão sempre no sorteio e têm peso maior que os demais grupos. As proporções ficam como constantes no topo de `punctuation.py`, `numerals.py` e `random_characters.py`.

## Métricas

- **WPM**: caracteres das palavras corretas (incluindo o espaço de cada uma) mais o trecho correto da palavra em andamento, divididos por 5 e pelos minutos decorridos.
- **Precisão**: teclas corretas ÷ teclas digitadas. Cada tecla é avaliada no momento em que é digitada; o espaço conta como correto quando a palavra está completa e certa. Caracteres além do tamanho da palavra contam como erro.
- **Raw**: todas as teclas digitadas, certas ou erradas, exceto backspace (letras e espaços), divididas por 5 e pelos minutos decorridos.
- **Consistency**: calculada como no monkeytype. Cada série de valores vira um coeficiente de variação (desvio padrão populacional ÷ média), convertido em porcentagem por `100 × (1 − tanh(c + c³/3 + c⁵/5))`: 100% é ritmo constante, e quanto mais variação, mais perto de 0%. O valor principal usa o burst de cada segundo, arredondado para inteiro; o `key` usa o intervalo, em milissegundos, entre teclas consecutivas (letras, espaços e backspaces que alteraram o texto). Sem dados, ou com média zero, vale 0%.
- **Caracteres** (`correct/incorrect/extra/missed`): o texto final de cada palavra, depois dos backspaces, comparado com o alvo posição a posição. `extra` são caracteres além do tamanho da palavra; `missed`, os que faltaram nas palavras encerradas com espaço. A palavra em andamento não conta `missed`, e espaços não entram na contagem.
- **Tempo**: no modo time, o resultado não repete o cronômetro (que passa alguns milissegundos do limite); a duração escolhida aparece no título, como em `Portuguese · 30s`. No modo words, a duração não é fixa, então a tela final mostra também a coluna `time` com o tempo gasto.

Na tela final, as métricas ficam lado a lado, com o rótulo sobre o valor, e quebram em mais de uma linha quando não cabem na largura do terminal.

### Repetir contra a rodada anterior

Na tela final, `repeat` refaz a rodada com as mesmas palavras e reproduz a rodada anterior como um fantasma, no mesmo ritmo, a partir da sua primeira tecla. `next` sorteia palavras novas, sem fantasma.

Os caracteres que o fantasma já digitou e você ainda não aparecem em ciano (sublinhados onde ele errou), e a posição dele é um bloco ciano. Ao repetir de novo, o fantasma passa a ser a última rodada.

Ao fim de uma rodada repetida, a tela final mostra embaixo de cada métrica, esmaecido, o valor da rodada anterior (`vs 68.1`). Nas outras rodadas essa linha não aparece.

O fantasma é reconstruído pelos eventos do arquivo temporário (ver abaixo): `GhostReplay` aplica cada tecla com tempo menor ou igual ao instante atual, com as mesmas regras da sessão, inclusive backspace voltando para a palavra anterior. As palavras, os eventos e o resultado (`RoundResult`) da rodada repetida ficam em memória, em `app.play` (`PreviousRound`).

### Gráfico

Durante a rodada, cada tecla é gravada como uma linha JSON (`KeystrokeEvent`) em `keystrokes.jsonl`, dentro de um diretório temporário criado na inicialização e removido ao sair. O arquivo é zerado a cada rodada.

```json
{"elapsed_seconds": 1.42, "kind": "character", "char": "a", "is_error": false, "word_index": 2, "correct_chars": 11}
```

`kind` é `character`, `space` ou `backspace`; `correct_chars` é o total de caracteres que contam para o WPM logo após a tecla. Ao fim da rodada, `build_timeline` lê o arquivo e gera uma amostra por segundo: o WPM e o raw acumulados no fim do segundo, o burst (raw WPM só das teclas daquele segundo) e quantos erros houve nele. O gráfico desenha o WPM (amarelo), o raw (ciano) e o burst (esmaecido) como linhas (em braille, 2×4 pontos por célula) na escala do eixo esquerdo, e marca com `•` vermelho os erros de cada segundo na altura da sua contagem, na escala do eixo direito. Uma legenda abaixo identifica as séries; itens que não cabem na largura são omitidos. Ele só aparece se o terminal tiver altura suficiente.

## Arquitetura

```
show_typers/
├── __main__.py        # entrypoint: argumentos, carga dos dicionários, locale e curses
├── app.py             # orquestra o fluxo menu → teste → resultado
├── config.py          # TextOptions (toggles), WordSource (contrato de dicionário) e SessionConfig
├── source_groups.py   # group_sources: agrupa as fontes pelo group para a lista de dicionários
├── dictionaries.py    # DictionaryRepository: lê e valida words/*.json
├── vocabulary.py      # remove do vocabulário o que as opções desligadas excluem
├── punctuation.py     # transforma a sequência de palavras em frases pontuadas
├── numerals.py        # intercala números aleatórios entre as palavras
├── random_characters.py # RandomCharacters: o dicionário Random
├── word_generator.py  # palavras aleatórias e composição do fluxo de palavras do teste
├── session.py         # TypingSession: estado do teste (entrada, teclas, tempo); emite KeystrokeEvent
├── typed_words.py     # TypedWords: palavras encerradas e palavra em andamento (sessão e fantasma)
├── word_comparison.py # compare_word: estado de cada caractere de uma palavra (certo, errado, extra, faltante)
├── keystrokes.py      # KeystrokeEvent: o que aconteceu em cada tecla
├── keystroke_log.py   # KeystrokeLog: grava e lê os eventos da rodada em JSON Lines
├── timeline.py        # build_timeline: eventos → uma amostra (WPM, raw, burst, erros) por segundo
├── consistency.py     # compute_consistency: constância do burst e do intervalo entre teclas
├── ghost.py           # GhostReplay: reprodução de uma rodada gravada
├── round_result.py    # RoundResult: métricas de uma rodada concluída (stats + consistency)
├── stats.py           # compute_stats: WPM, raw, precisão e contagem de caracteres (via compare_word)
├── limits.py          # LimitMode, SessionLimit (protocolo), TimeLimit e WordLimit
└── ui/
    ├── terminal.py      # Terminal (protocolo) e Palette: o contrato das telas
    ├── curses_terminal.py # CursesTerminal: implementação de Terminal, único módulo que conversa com o curses
    ├── keys.py          # constantes de teclas
    ├── layout.py        # funções puras: marcação do fantasma, quebra de linhas, janela visível
    ├── braille.py       # BrailleCanvas: pontos e linhas em caracteres braille
    ├── chart.py         # render_wpm_chart: timeline → células com estilo (função pura)
    ├── menu.py          # componentes genéricos: Selection, opções verticais/horizontais, campo numérico
    ├── setup_menu.py    # tela inicial (dicionários + toggles) e escolha da duração
    ├── typing_screen.py # tela de digitação
    └── results_screen.py
```

Direção das dependências: `ui` e `app` dependem do domínio; o domínio não conhece a UI nem o curses. As telas dependem do protocolo `Terminal`; `__main__.py` injeta o `CursesTerminal`, e os testes usam um terminal falso (`tests/conftest.py`).

Cada dicionário é um `WordSource`: um `label`, um `group` opcional e um `word_stream(options)` que gera as palavras do teste. `group_sources` monta os itens da tela inicial a partir deles. `Dictionary` (os arquivos JSON) monta o iterador em `build_word_stream`: vocabulário preparado (`vocabulary.py`) → sorteio (`random_words`) → separação de entradas com espaço → números (`numerals.py`) → pontuação (`punctuation.py`), conforme as opções. `RandomCharacters` sorteia caracteres dos grupos habilitados pelas opções. A `TypingSession` só consome o iterador, sem saber de onde ele vem.

As telas usam os papéis de cor de `Palette` (`ui/terminal.py`), nunca cores diretas: `text` para o conteúdo (palavras a digitar, opções do menu), `muted` para títulos, rótulos, unidades e dicas, `accent` para números, seleção e a linha de WPM, `correct`/`incorrect`/`missed` para o retorno da digitação, `secondary` para o raw no gráfico e `ghost*` para o fantasma.

### Estendendo

- **Novo modo de jogo** (ex.: citação inteira): adicionar o valor em `LimitMode`, criar uma classe em `limits.py` que implemente `SessionLimit` (`mode`, `label`, `restrict_words`, `is_reached`, `describe_progress`) e registrar em `LIMIT_CHOOSERS` (`ui/setup_menu.py`) o menu que escolhe o limite. O modo aparece sozinho na seção MODE; a tela de digitação e o cálculo de métricas não mudam.
- **Nova opção de texto**: adicionar um campo `bool` em `TextOptions` (ele aparece automaticamente como toggle na tela inicial) e aplicá-lo em `prepare_vocabulary` ou `build_word_stream` e em `character_groups`, para o Random.
- **Nova fonte de palavras** (ex.: citações, código): criar uma classe com `label`, `group` e `word_stream`, seguindo `WordSource`, e incluí-la na lista montada em `__main__.py`.
- **Nova configuração por dicionário**: adicionar a chave no JSON, o campo em `Dictionary` e a validação em `dictionaries.py`.
- **Nova métrica**: adicionar o campo em `SessionStats` (`stats.py`) e exibi-lo em `ui/results_screen.py`.
- **Outro fantasma** (ex.: melhor rodada em vez da última): guardar outros eventos em `ghost_events` em `app.play`; a tela só depende de `GhostReplay`.
- **Nova análise da rodada** (ex.: teclas mais erradas, consistência): derivar dos eventos de `KeystrokeLog.read()`, como faz `timeline.py`. Se precisar de um dado que ainda não é gravado, adicioná-lo em `KeystrokeEvent` e preenchê-lo em `TypingSession._notify`.
- **Nova série no gráfico**: adicionar o campo em `TimelinePoint` e desenhá-lo em `ui/chart.py` com um novo `ChartStyle`.

## Desenvolvimento

```bash
make test     # pytest
make lint     # ruff check + ruff format --check
make format   # aplica correções do ruff
```

Os testes espelham a estrutura do pacote (`tests/` e `tests/ui/`).
