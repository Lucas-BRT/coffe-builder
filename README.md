# Cozy Roast

Jogo de construção e simulação de cafeteria em 3D (repositório `coffe-builder`), feito em Python com PyOpenGL, GLFW e PyGLM.

## Dependências

O projeto usa **exatamente Python 3.8.20** (configurado no `mise.toml`). Se o `mise` reclamar de verificação de attestation ao baixar o Python, rode antes:

```bash
MISE_PYTHON_GITHUB_ATTESTATIONS=false mise install python@3.8.20
```

Depois, instale as dependências:

```bash
pip install -r requirements.txt
```

## Rodando

O projeto deve ser rodado como módulo, tendo como entrypoint o arquivo `src/main.py`:

```bash
python -m src.main
```

## Modos de jogo

O modo ativo aparece sempre no HUD do canto superior direito. A tecla `C` cicla entre os três modos:

1. **`CONSTRUCAO`** — câmera isométrica com grade, barra lateral de itens/revestimentos e ferramentas de edição. O tempo e os clientes ficam pausados.
2. **`SIMULACAO`** — câmera em primeira pessoa dentro da cafeteria, com colisão nas paredes e nos móveis, ciclo de dia e noite correndo e clientes entrando e circulando.
3. **`VISUALIZACAO`** — câmera isométrica limpa (sem barra lateral nem cursores de edição), acompanhando de cima o movimento dos clientes e a passagem do dia.

Ao apertar `C` para sair de `CONSTRUCAO`, o jogo valida o layout da cafeteria: é obrigatório ter ao menos **uma porta**, **um balcão** e **um assento** (`CHAIR`, `CAFE CHAIR` ou `STOOL`), além de caminho livre ligando **porta -> balcão -> assento**. Se faltar algo ou o caminho estiver bloqueado, a troca é barrada e o motivo aparece no HUD (ex.: `FALTA UMA PORTA`, `SEM CAMINHO ATE O BALCAO`).

Nos modos `SIMULACAO` e `VISUALIZACAO`, um dia completo dura **240 segundos**: as luminárias acendem sozinhas ao cair da noite e apagam ao amanhecer, enquanto os clientes entram pela porta, fazem o pedido no balcão, buscam um assento livre usando busca de caminho **A\*** na grade, sentam para tomar café e depois vão embora. Na câmera isométrica, o teto e as paredes da frente (junto com o que está pendurado nelas) ficam ocultos para não tapar a visão interna e trocam automaticamente quando você gira a câmera.

## Controles

### Modos e câmeras

| Tecla / ação             | O que faz                                                                                 |
| ------------------------ | ----------------------------------------------------------------------------------------- |
| `C`                      | cicla entre `CONSTRUCAO` -> `SIMULACAO` -> `VISUALIZACAO` (validando a cafeteria ao sair) |
| `W` `A` `S` `D`          | move a câmera pelo mapa (isométrica) ou anda pela cafeteria com colisão (primeira pessoa) |
| mouse                    | olha ao redor (modo `SIMULACAO`, primeira pessoa)                                         |
| roda do mouse, `=` e `-` | zoom (câmera isométrica)                                                                  |
| `Shift` + `Q` / `E`      | gira a câmera isométrica em 90° (atualizando quais paredes ficam ocultas)                 |
| `M`                      | alterna entre malha sólida e wireframe                                                    |
| `N`                      | pula para a meia-noite (se estiver de dia) ou para o meio-dia (se estiver de noite)       |
| `Esc`                    | fecha o jogo                                                                              |

### Edição (modo `CONSTRUCAO`)

| Tecla / ação                                  | O que faz                                                                              |
| --------------------------------------------- | -------------------------------------------------------------------------------------- |
| clique em uma aba da barra lateral            | troca a categoria exibida na barra lateral                                             |
| arrastar um item da barra lateral para a cena | cria o objeto respeitando seu encaixe (piso, parede visível, teto ou tampo/superfície) |
| arrastar um revestimento para parede ou piso  | aplica a textura/tinta apenas na parede visível ou no piso sob o mouse                 |
| roda do mouse sobre a barra lateral           | rola a lista de itens da aba ativa                                                     |
| clique e arraste um objeto                    | seleciona e move (na grade, na parede, no teto ou sobre balcões/mesas)                 |
| `Shift` + clique e arraste                    | pega também peças de dentro de um grupo e move em passos finos de 0,1                  |
| `R`                                           | gira o objeto selecionado em 90° (não gira objetos de parede)                          |
| `Backspace`                                   | apaga o objeto selecionado                                                             |
| `Espaço`                                      | liga ou desliga manualmente a luminária selecionada                                    |
| clique em área vazia                          | limpa a seleção                                                                        |
| `Tab` e setas                                 | seleciona o próximo objeto da lista e move o selecionado em pequenos passos            |
| `Enter`                                       | cria um quadrado                                                                       |

## Catálogo da barra lateral

Cada aba mostra os modelos 3D girando em tempo real:

- **`MOBILIA`**: `CHAIR` (cadeira), `CAFE CHAIR` (cadeira de café), `STOOL` (banqueta alta), `ARMCHAIR` (poltrona), `SOFA` (sofá de 2 lugares), `BOOKSHELF` (estante com livros), `TABLE` (mesa quadrada), `ROUND TBL` (mesa redonda), `COFFEE TBL` (mesa de centro), `COUNTER` (balcão reto) e `L COUNTER` (balcão em L). Todos de chão; mesas e balcões aceitam objetos de superfície em cima.
- **`EQUIPAMENTOS`**: `ESPRESSO` (máquina de espresso, superfície), `GRINDER` (moedor de café, superfície), `DISP FRIDGE` (vitrine refrigerada com vidro translúcido, chão) e `FRIDGE` (geladeira, chão).
- **`ILUMINACAO`**: `LAMP` (luminária de piso, chão), `PENDANT` (luminária pendente, teto) e `WALL LAMP` (arandela, parede). Todas emitem luz real na cena.
- **`DECORACAO`**: `MENU` (quadro de cardápio, parede), `PLANT` (vaso de planta, chão), `PAINTING` (quadro decorativo, parede) e `CLOCK` (relógio, parede).
- **`MESA`**: `CUP` (xícara com pires), `NAPKINS` (porta-guardanapos) e `CRUET` (galheteiro) — itens apoiados sobre mesas e balcões.
- **`REVESTIMENTOS`**: `PAPEL PAREDE`, `AZULEJO`, `PORCELANATO`, `MADEIRA`, `MADEIRA CLARA` e as tintas `TINTA CREME`, `TINTA VERDE` e `TINTA CORAL` (aplicadas sobre o relevo do reboco).
- **`ESTRUTURA`**: `DOOR` (porta, encaixada na parede ao nível do chão, por onde os clientes entram e saem) e `BLOCK` (bloco básico).

## Tutorial

1. **Explore as abas e monte o salão.** O jogo abre em `CONSTRUCAO`. Clique nas abas no topo da barra lateral (`MOBILIA`, `EQUIPAMENTOS`, `ILUMINACAO`, `DECORACAO`, `MESA`, `REVESTIMENTOS`, `ESTRUTURA`) e arraste móveis para o piso.
2. **Encaixe em paredes, teto e tampos.** Objetos sabem onde moram: arraste `DOOR`, `PAINTING`, `CLOCK`, `WALL LAMP` ou `MENU` até uma parede visível para colá-los nela (gire a câmera com `Shift` + `Q`/`E` para revelar as outras paredes); arraste `PENDANT` para pendurá-la no teto; e solte `ESPRESSO`, `GRINDER`, `CUP`, `NAPKINS` ou `CRUET` em cima de mesas e balcões (eles passam a se mover junto com o móvel).
3. **Personalize piso e paredes.** Na aba `REVESTIMENTOS`, arraste `PAPEL PAREDE`, `AZULEJO`, `PORCELANATO`, madeiras ou tintas diretamente sobre o piso ou sobre cada parede visível para trocar o acabamento individualmente.
4. **Ajuste posições, peças e detalhes.** Clique e arraste para reorganizar. Segure `Shift` ao clicar para pegar uma peça individual dentro de um grupo (como puxar só uma cadeira ou uma xícara do balcão) e mover com ajuste fino. Use `R` para girar em 90° (exceto itens de parede) e `Backspace` para remover.
5. **Teste a iluminação.** Selecione qualquer luminária de piso, teto ou parede e aperte `Espaço` para ligar/desligar, ou use `N` para saltar entre meio-dia e meia-noite e conferir o clima noturno.
6. **Abra a cafeteria para os clientes.** Garanta que há porta, balcão, assentos e passagem livre entre eles, depois aperte `C` para entrar em `SIMULACAO` e caminhar pelo café em primeira pessoa (`W` `A` `S` `D` + mouse) vendo os clientes chegarem. Aperte `C` mais uma vez para ir a `VISUALIZACAO` e assistir ao movimento na visão isométrica sem interface, ou `C` de novo para voltar à `CONSTRUCAO`.

## Texturas

Boa parte das texturas foram geradas proceduralmente usando o código `scripts/gerar_texturas.py`. Elas são geradas em `assets/textures`. O foco é apenas não deixar o pacote do jogo muito pesado, então quando vc executa ele deve gerar as texutas antes de iniciar. O alogritmo de geração de texturas foi feito com ajuda de AI, mas como dito, é só pq ninguém merece ficar lotando o espaço alheio com texturas, além de asssim permitir que a gente calibre a aparência do jogo, oq ajuda no debug.

As texturas dos revestimentos (`azulejo.png`, `porcelanato.png` e `papel_parede.png`) saem do mesmo script, junto com as demais.
