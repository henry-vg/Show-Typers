# show-typers

Teste de digitação no terminal, no estilo do monkeytype, com corridas multiplayer pela rede.

## Features

### Singleplayer

- **Dois modos**: por tempo (15, 30, 45 ou 60 segundos, ou um valor personalizado) e por quantidade de palavras (10, 25, 50 ou 100, ou um valor personalizado).
- **Dicionários** de vários tamanhos em Portuguese, English, Spanish, French, Italian, German e Japanese, além de Klingon, Quenya e Lorem Ipsum. Há também o **Random**, que gera sequências de caracteres aleatórios.
- **Opções de texto** que se ligam e desligam: pontuação, números, símbolos, maiúsculas e diacríticos.
- **Retorno ao vivo**: cada caractere fica verde quando certo, vermelho quando errado e vermelho sublinhado quando foi pulado. WPM, raw e precisão são atualizados durante a rodada.
- **Resultado**: WPM, raw, precisão, consistência, contagem de caracteres (certos, errados, extras e faltantes) e, no modo por palavras, o tempo gasto. Um gráfico mostra o WPM, o raw e o burst a cada segundo, com os erros marcados.
- **Repetir a rodada**: refaz a rodada com as mesmas palavras, contra um fantasma que reproduz a anterior no mesmo ritmo, e compara os resultados das duas.

### Multiplayer

- Um jogador hospeda uma sala na própria máquina, e os outros entram com o endereço dele e o código da sala. A conexão é por SSH, já embutido no app.
- Até 6 jogadores por sala, cada um com uma cor.
- O anfitrião escolhe a configuração da sala (as mesmas opções do singleplayer) e inicia a corrida. Todos largam juntos e digitam o mesmo texto.
- Durante a corrida, cada um vê o cursor e o WPM dos adversários.
- No fim, um ranking por WPM com as métricas de cada jogador, atualizado enquanto os outros terminam.

## Como rodar

Requer Python 3.11+ e Linux, macOS ou WSL.

```bash
make install   # instala as dependências com o uv
make run       # abre o app
```

Sem o uv, instale o `asyncssh` e rode `python3 -m show_typers`.

Ao abrir, escolha entre **singleplayer** e **multiplayer**.

### Multiplayer

- **host room**: informe o seu nome e a porta (2222 por padrão). A sala mostra o endereço do servidor e o código que os outros jogadores devem usar. A sala existe enquanto você estiver nela.
- **join room**: informe o seu nome, o endereço e a porta do servidor e o código da sala.

Os outros jogadores precisam alcançar a porta do anfitrião, seja na mesma rede ou com a porta liberada. Não há senha: qualquer um que alcance a porta pode entrar. Por isso, use o multiplayer só em redes de confiança.

### Teclas

| Tela             | Tecla                        | Ação                                                  |
|------------------|------------------------------|-------------------------------------------------------|
| Menus            | `↑`/`↓` ou `k`/`j`           | navegar                                               |
| Menus            | `enter` / `esc`              | confirmar / voltar (na tela inicial, sair)            |
| Configuração     | `espaço` ou `enter`          | escolher o modo ou ligar/desligar uma opção           |
| Formulários      | `↑`/`↓` ou `tab`/`shift+tab` | trocar de campo                                       |
| Digitação        | `tab` / `shift+tab`          | recomeçar com as mesmas palavras / com palavras novas |
| Digitação        | `esc`                        | voltar ao menu (no multiplayer, sair da sala)         |
| Resultado        | `←`/`→` e `enter`            | escolher entre repeat, next, menu e quit              |
| Resultado        | `tab` / `esc`                | next / menu                                           |
| Sala             | `←`/`→`                      | trocar de cor                                         |
| Sala (anfitrião) | `enter` / `c`                | iniciar a corrida / mudar a configuração              |
| Sala e ranking   | `esc`                        | sair da sala                                          |

Sair do app ou de uma sala pede confirmação.

### Dicionários próprios

Para usar outros dicionários, rode `python3 -m show_typers --words-dir CAMINHO`. Cada arquivo `.json` do diretório é um dicionário:

```json
{
    "group": "Portuguese",
    "label": "1k",
    "words": ["casa", "tempo", "ação"]
}
```

O `group` é opcional e junta numa mesma entrada do menu os dicionários que o compartilham. O `label` é o nome exibido. Uma palavra com espaço (`"nicht nur"`) é digitada como palavras em sequência.

## Desenvolvimento

```bash
make test     # testes
make lint     # verificação de estilo
make format   # corrige o estilo
```
