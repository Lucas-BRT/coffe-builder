# Cozy Roast

Jogo de construção e simulação de cafeteria em 3D (repositório `coffe-builder`), feito em Python com PyOpenGL, GLFW e PyGLM.

## Dependências

O projeto usa **exatamente Python 3.8.20** (configurado no `mise.toml`). Se o `mise` reclamar de verificação de attestation ao baixar o Python, rode antes:

```bash
MISE_PYTHON_GITHUB_ATTESTATIONS=false mise install python@3.8.20
```

Depois, instale as dependências (incluindo `pygame==2.6.1`, usado apenas para tocar os sons):

```bash
pip install -r requirements.txt
```

## Rodando

O projeto deve ser rodado como módulo, tendo como entrypoint o arquivo `src/main.py` (abre em janela de `1280x720`):

```bash
python -m src.main
```

## Modos de jogo

O modo ativo aparece sempre no HUD do canto superior direito. A tecla `C` cicla entre os três modos:

1. **`CONSTRUCAO`** — câmera isométrica (a grade só aparece ao arrastar um objeto), barra lateral em tons de madeira e creme com itens/revestimentos e ferramentas de edição. O tempo e os clientes ficam pausados.
2. **`SIMULACAO`** — câmera em primeira pessoa dentro da cafeteria, com colisão nas paredes e nos móveis, ciclo de dia e noite correndo e clientes entrando e circulando.
3. **`VISUALIZACAO`** — câmera isométrica limpa (sem barra lateral nem cursores de edição), acompanhando de cima o movimento dos clientes e a passagem do dia.

A tecla `C` sempre troca de modo. Em `CONSTRUCAO`, o HUD mostra o checklist `PARA ABRIR A CAFETERIA` (**porta**, **balcão**, **assento** — `CADEIRA`, `CADEIRA CAFE` ou `BANQUETA` —, **caminho até o balcão** e **caminho até um assento**) ou `CAFETERIA PRONTA` quando tudo está ok. Clientes só entram com a cafeteria pronta; fora da construção, o HUD mostra `CAFETERIA FECHADA` se faltar algo.

O jogo abre com uma cafeteria de 10x10 m já montada, usando quase todo o catálogo. Em volta tem calçada, uma rua e casas e lojas vizinhas, cujas janelas acendem à noite, e a grama vai até o horizonte, sob céu em degradê e luz dourada no fim da tarde. Na isométrica, os prédios do lado da câmera somem junto com as paredes da frente. Nos modos `SIMULACAO` e `VISUALIZACAO`, um dia completo dura **600 segundos** (e `P` pausa ou retoma a hora, mostrando `HORA PAUSADA` no HUD): as luminárias acendem sozinhas ao cair da noite e apagam ao amanhecer, enquanto os clientes — com modelo de pessoa (pernas, braços e cabelo) — entram pela porta, fazem o pedido no balcão, buscam um assento livre usando busca de caminho **A\*** na grade, sentam de verdade para tomar café e depois vão embora. Na câmera isométrica, o teto e as paredes da frente (junto com o que está pendurado nelas) ficam ocultos para não tapar a visão interna e trocam automaticamente quando você gira a câmera.

## Controles

### Modos e câmeras

| Tecla / ação             | O que faz                                                                                 |
| ------------------------ | ----------------------------------------------------------------------------------------- |
| `C`                      | cicla livremente entre `CONSTRUCAO` -> `SIMULACAO` -> `VISUALIZACAO`                       |
| `W` `A` `S` `D`          | move a câmera pelo mapa (isométrica) ou anda pela cafeteria com colisão (primeira pessoa) |
| mouse                    | olha ao redor (modo `SIMULACAO`, primeira pessoa)                                         |
| roda do mouse, `=` e `-` | zoom (câmera isométrica)                                                                  |
| `Shift` + `Q` / `E`      | gira a câmera isométrica em 90° (atualizando quais paredes ficam ocultas)                 |
| `M`                      | alterna entre malha sólida e wireframe                                                    |
| `N`                      | pula para a meia-noite (se estiver de dia) ou para o meio-dia (se estiver de noite)       |
| `P`                      | pausa ou retoma a passagem da hora (`HORA PAUSADA` no HUD)                                |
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

Em tons de madeira e creme, com nomes em português, cada aba mostra os modelos 3D girando em tempo real:

- **`MOBILIA`**: `CADEIRA` (cadeira), `CADEIRA CAFE` (cadeira de café), `BANQUETA` (banqueta alta), `POLTRONA` (poltrona), `SOFA` (sofá de 2 lugares), `ESTANTE` (estante com livros), `MESA` (mesa quadrada), `MESA REDONDA` (mesa redonda), `MESA CENTRO` (mesa de centro), `BALCAO` (balcão reto) e `BALCAO L` (balcão em L). Todos de chão; mesas e balcões aceitam objetos de superfície em cima.
- **`EQUIPAMENTOS`**: `ESPRESSO` (máquina de espresso, superfície), `MOEDOR` (moedor de café, superfície), `VITRINE` (vitrine refrigerada com vidro translúcido, chão) e `GELADEIRA` (geladeira, chão).
- **`ILUMINACAO`**: `LUMINARIA` (luminária de piso, chão), `PENDENTE` (luminária pendente, teto) e `ARANDELA` (arandela, parede). Todas emitem luz real na cena.
- **`DECORACAO`**: `CARDAPIO` (quadro de cardápio, parede), `PLANTA` (vaso de planta, chão), `QUADRO` (quadro decorativo, parede) e `RELOGIO` (relógio, parede).
- **`MESA`**: `XICARA` (xícara com pires), `GUARDANAPOS` (porta-guardanapos) e `GALHETEIRO` (galheteiro) — itens apoiados sobre mesas e balcões.
- **`REVESTIMENTOS`**: `PAPEL PAREDE`, `AZULEJO`, `PORCELANATO`, `MADEIRA`, `MADEIRA CLARA` e as tintas `TINTA CREME`, `TINTA VERDE` e `TINTA CORAL` (aplicadas sobre o relevo do reboco).
- **`ESTRUTURA`**: `PORTA` (porta, encaixada na parede ao nível do chão, por onde os clientes entram e saem), `JANELA` (objeto de parede com peitoril a 0,9 m que abre um furo de verdade na parede; a cena inicial já traz algumas) e `BLOCO` (bloco básico).

## Tutorial

1. **Explore as abas e monte o salão.** O jogo abre em `CONSTRUCAO`. Clique nas abas no topo da barra lateral (`MOBILIA`, `EQUIPAMENTOS`, `ILUMINACAO`, `DECORACAO`, `MESA`, `REVESTIMENTOS`, `ESTRUTURA`) e arraste móveis para o piso.
2. **Encaixe em paredes, teto e tampos.** Objetos sabem onde moram: arraste `PORTA`, `JANELA`, `QUADRO`, `RELOGIO`, `ARANDELA` ou `CARDAPIO` até uma parede visível para colá-los nela (gire a câmera com `Shift` + `Q`/`E` para revelar as outras paredes); arraste `PENDENTE` para pendurá-la no teto; e solte `ESPRESSO`, `MOEDOR`, `XICARA`, `GUARDANAPOS` ou `GALHETEIRO` em cima de mesas e balcões (eles passam a se mover junto com o móvel).
3. **Personalize piso e paredes.** Na aba `REVESTIMENTOS`, arraste `PAPEL PAREDE`, `AZULEJO`, `PORCELANATO`, madeiras ou tintas diretamente sobre o piso ou sobre cada parede visível para trocar o acabamento individualmente.
4. **Ajuste posições, peças e detalhes.** Clique e arraste para reorganizar. Segure `Shift` ao clicar para pegar uma peça individual dentro de um grupo (como puxar só uma cadeira ou uma xícara do balcão) e mover com ajuste fino. Use `R` para girar em 90° (exceto itens de parede) e `Backspace` para remover.
5. **Teste a iluminação.** Selecione qualquer luminária de piso, teto ou parede e aperte `Espaço` para ligar/desligar, use `N` para saltar entre meio-dia e meia-noite e conferir o clima noturno, ou `P` para pausar/retomar a passagem da hora.
6. **Abra a cafeteria para os clientes.** Acompanhe o checklist no HUD até aparecer `CAFETERIA PRONTA` (porta, balcão, assento e caminhos livres), depois aperte `C` para entrar em `SIMULACAO` e caminhar pelo café em primeira pessoa (`W` `A` `S` `D` + mouse) vendo os clientes chegarem e sentarem. Aperte `C` mais uma vez para ir a `VISUALIZACAO` e assistir ao movimento na visão isométrica sem interface, ou `C` de novo para voltar à `CONSTRUCAO`.

## Texturas

Boa parte das texturas foram geradas proceduralmente usando o código `scripts/gerar_texturas.py`. Elas são geradas em `assets/textures`. O foco é apenas não deixar o pacote do jogo muito pesado, então quando vc executa ele deve gerar as texutas antes de iniciar. O alogritmo de geração de texturas foi feito com ajuda de AI, mas como dito, é só pq ninguém merece ficar lotando o espaço alheio com texturas, além de asssim permitir que a gente calibre a aparência do jogo, oq ajuda no debug.

As texturas procedurais — refeitas em tons mais suaves (`madeira.png`, `madeira_clara.png`, `reboco.png`, `tecido.png`, `marmore.png`, `azulejo.png`, `porcelanato.png` e `papel_parede.png`) — saem todas desse mesmo script e são regeradas automaticamente se faltarem.

## Sons

O jogo traz música e som ambiente em loop, além de efeitos ao colocar, girar, apagar, revestir, ligar luminária e quando um cliente entra ou senta. Todos os sons são gerados proceduralmente por `scripts/gerar_sons.py` (`numpy` + `wave`) em `assets/sounds` — script feito com ajuda de IA pelo mesmo motivo das texturas, para manter o repositório leve sem embutir arquivos de áudio — e regerados automaticamente se faltarem. O `pygame` (`2.6.1`) é usado apenas para tocar os sons; sem dispositivo de áudio, o jogo segue normalmente no mudo.
