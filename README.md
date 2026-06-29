# Sistema Multiagentes — Labirinto (SPADE)

Implementação de um sistema multiagentes com **dois agentes cegos** (sem
sensores) que cooperam, exclusivamente por troca de mensagens FIPA-ACL via
SPADE, para resolver um labirinto 10×10.

## Agentes

* **AgenteLabirinto** — conhece o mapa e responde:
  * `request` (`sucessores`) → direções livres a partir da posição atual (C/B/E/D)
  * `request` (`objetivo`) → informa se a posição atual é o destino (`True`/`False`)
  * `request` (`mover:<dir>`) → move o resolvedor, responde `OK`/`ERRO`
  * `propose` (`caminho:<seq>`) → valida a sequência de direções, responde `VALIDO`/`INVALIDO`

* **AgenteResolvedor** — cego; só se comunica com o AgenteLabirinto.
  Implementa duas estratégias, selecionáveis pelo construtor:

  | Estratégia | Classe | Nota |
  |---|---|---|
  | `dfs` | `NavegacaoDFS` | 75 % + 5 % (otimização) |
  | `bfs` | `NavegacaoBFS` | 20 % |

## Como os critérios do trabalho foram atendidos

| Critério | Implementação |
|---|---|
| **DFS (75 %)** | `NavegacaoDFS` — pilha de caminho + backtracking físico pela direção oposta ao último passo. |
| **Otimização do propose (+5 %)** | Após atingir o objetivo via DFS, roda BFS sobre o grafo de posições descoberto durante a exploração e envia o caminho **mínimo** no propose. |
| **BFS (20 %)** | `NavegacaoBFS` — expande posições em ordem de distância (BFS lógico); antes de explorar cada posição da fronteira, navega fisicamente até ela usando o prefixo comum do caminho já percorrido. O primeiro objetivo encontrado já é o de menor custo. |

## Protocolo de Interação (diagrama de sequência)

```
loop [NOT VALIDO]
    Resolvedor  -> Labirinto : request(sucessores)
    Labirinto   -> Resolvedor: inform([C B E D])
    Resolvedor  -> Labirinto : request(mover:<dir>)
    Labirinto   -> Resolvedor: inform(OK | ERRO)
    Resolvedor  -> Labirinto : request(objetivo)
    Labirinto   -> Resolvedor: inform(True | False)
    alt [objetivo alcançado]
        Resolvedor -> Labirinto : propose(caminho:<seq>)
        Labirinto  -> Resolvedor: inform(VALIDO | INVALIDO)
    end
end
```

## Pré-requisitos

```bash
pip install spade
```

## Como executar

```bash
# Teste offline (sem servidor XMPP — recomendado para validar a lógica)
python teste_offline_busca.py

# Sistema multiagentes completo (sem servidor XMPP, usa mock em memória)
python main_mas.py dfs     # estratégia DFS + otimização (padrão)
python main_mas.py bfs     # estratégia BFS
```

## Arquivos

| Arquivo | Descrição |
|---|---|
| `labirinto.py` | Define o mapa 10×10, movimentação e validação de caminhos. |
| `AgenteLabirinto.py` | Agente que conhece e responde sobre o labirinto. |
| `AgenteResolvedor.py` | Agente cego com DFS (+ otimização BFS) e BFS online. |
| `main_mas.py` | Orquestra os dois agentes com mock SPADE em memória. |
| `teste_offline_busca.py` | Valida DFS e BFS diretamente, sem SPADE/XMPP. |
