# AgenteResolvedor.py
import asyncio
from spade.agent import Agent
from spade.behaviour import OneShotBehaviour
from spade.message import Message

# Mapeamento de direções e suas opostas (para backtracking no DFS)
MOVIMENTOS = {'C': (-1, 0), 'B': (1, 0), 'E': (0, -1), 'D': (0, 1)}
OPOSTO = {'C': 'B', 'B': 'C', 'E': 'D', 'D': 'E'}


def mover_logico(pos, direcao):
    """Calcula a próxima posição lógica dada uma direção."""
    dr, dc = MOVIMENTOS[direcao]
    return (pos[0] + dr, pos[1] + dc)


class AgenteResolvedor(Agent):
    def __init__(self, jid, password, estrategia="dfs"):
        super().__init__(jid, password)
        self.estrategia = estrategia

    async def setup(self):
        print(f"Iniciando Agente Resolvedor (estratégia: {self.estrategia.upper()})...")
        if self.estrategia == "bfs":
            self.add_behaviour(self.NavegacaoBFS())
        else:
            self.add_behaviour(self.NavegacaoDFS())

    # =========================================================================
    # Mixin de comunicação FIPA-ACL — usado pelos dois comportamentos
    # =========================================================================
    class _ComunicacaoMixin:
        """Métodos auxiliares de troca de mensagens com o AgenteLabirinto."""

        async def _enviar_request(self, corpo):
            """Envia uma mensagem 'request' e aguarda o 'inform' de resposta."""
            msg = Message(to=self._alvo, metadata={"performative": "request"})
            msg.body = corpo
            await self.send(msg)
            resposta = await self.receive(timeout=10)
            return resposta.body if resposta else ""

        async def _pedir_sucessores(self):
            """Retorna lista de direções livres a partir da posição atual."""
            corpo = await self._enviar_request("sucessores")
            return [d for d in corpo.split(",") if d] if corpo else []

        async def _pedir_objetivo(self):
            """Retorna True se a posição atual é o objetivo."""
            corpo = await self._enviar_request("objetivo")
            return corpo == "True"

        async def _pedir_mover(self, direcao):
            """Solicita movimento físico numa direção. Retorna True se OK."""
            corpo = await self._enviar_request(f"mover:{direcao}")
            return corpo == "OK"

        async def _enviar_proposta(self, caminho_lista):
            """Envia o caminho final como PROPOSE e exibe o resultado."""
            caminho_str = ",".join(caminho_lista)
            print(f"[Resolvedor] Enviando proposta: {caminho_str}")
            msg = Message(to=self._alvo, metadata={"performative": "propose"})
            msg.body = f"caminho:{caminho_str}"
            await self.send(msg)
            resposta = await self.receive(timeout=10)
            if resposta:
                print(f"[Resolvedor] Resposta do Labirinto: {resposta.body}")

    
    class NavegacaoDFS(_ComunicacaoMixin, OneShotBehaviour):
        """
        Busca em profundidade cega:
        - Mantém uma pilha com o caminho percorrido até a posição atual.
        - Quando não há vizinhos não visitados, faz backtracking físico
          movendo-se na direção oposta ao último passo.
        - Ao atingir o objetivo, aplica a otimização BFS sobre o grafo
          descoberto e envia o caminho MÍNIMO no propose (+5%).
        """

        async def run(self):
            domain = self.agent.jid.domain
            self._alvo = f"AgenteLabirinto@{domain}"

            pos_logica = (0, 0)          # posição lógica do agente resolvedor
            visitados = {pos_logica}
            pilha_caminho = []           # caminho físico percorrido até aqui
            grafo = {}                   # grafo descoberto: pos -> [direções livres]

            print("[Resolvedor-DFS] Iniciando exploração...")

            while True:
                # Verifica se chegamos ao objetivo
                if await self._pedir_objetivo():
                    print(f"[Resolvedor-DFS] Objetivo alcançado! Posição lógica: {pos_logica}")
                    break

                # Descobre os vizinhos livres nesta posição (e armazena no grafo)
                if pos_logica not in grafo:
                    grafo[pos_logica] = await self._pedir_sucessores()

                direcoes = grafo[pos_logica]

                # Procura a primeira direção que leva a um nó ainda não visitado
                prox_dir = None
                for d in direcoes:
                    if mover_logico(pos_logica, d) not in visitados:
                        prox_dir = d
                        break

                if prox_dir is not None:
                    # Avança para o vizinho não visitado
                    ok = await self._pedir_mover(prox_dir)
                    if ok:
                        pos_logica = mover_logico(pos_logica, prox_dir)
                        visitados.add(pos_logica)
                        pilha_caminho.append(prox_dir)
                else:
                    # Backtracking: volta um passo pela direção oposta
                    if not pilha_caminho:
                        print("[Resolvedor-DFS] Labirinto sem solução!")
                        await self.agent.stop()
                        return
                    ultimo = pilha_caminho.pop()
                    retorno = OPOSTO[ultimo]
                    ok = await self._pedir_mover(retorno)
                    if ok:
                        pos_logica = mover_logico(pos_logica, retorno)

            # --- Otimização do caminho (+5%): BFS sobre o grafo descoberto ---
            caminho_otimizado = self._bfs_no_grafo(grafo, (0, 0), pos_logica)
            if caminho_otimizado is not None:
                print(f"[Resolvedor-DFS] Caminho DFS bruto: {len(pilha_caminho)} passos")
                print(f"[Resolvedor-DFS] Caminho otimizado (BFS no grafo): {len(caminho_otimizado)} passos")
                caminho_final = caminho_otimizado
            else:
                caminho_final = pilha_caminho

            await self._enviar_proposta(caminho_final)
            print("[Resolvedor-DFS] Finalizando.")
            await self.agent.stop()

        def _bfs_no_grafo(self, grafo, inicio, fim):
            """
            BFS sobre o grafo de posições descoberto durante a DFS.
            Retorna o caminho mais curto (lista de direções) de `inicio` a `fim`,
            ou None se não encontrado.
            """
            from collections import deque
            fila = deque([(inicio, [])])
            visitados = {inicio}
            while fila:
                pos, caminho = fila.popleft()
                if pos == fim:
                    return caminho
                for d in grafo.get(pos, []):
                    prox = mover_logico(pos, d)
                    if prox not in visitados and prox in grafo:
                        visitados.add(prox)
                        fila.append((prox, caminho + [d]))
            return None

    # =========================================================================
    # BFS (20% da nota)
    # =========================================================================
    class NavegacaoBFS(_ComunicacaoMixin, OneShotBehaviour):
        """
        Busca em largura "online" (agente cego):
        - Mantém uma fila de posições lógicas a explorar em ordem de distância.
        - Para explorar cada posição da fila, navega fisicamente até ela
          usando o caminho já conhecido (navegar_para).
        - Como BFS expande por camadas, o primeiro objetivo encontrado já
          corresponde ao caminho de comprimento mínimo.
        """

        async def run(self):
            from collections import deque

            domain = self.agent.jid.domain
            self._alvo = f"AgenteLabirinto@{domain}"

            inicio = (0, 0)
            # pais[pos] = (pos_pai, direcao_usada) — para reconstruir o caminho
            pais = {inicio: None}
            visitados = {inicio}
            fila = deque([inicio])
            caminho_fisico = []   # caminho físico atual do agente
            objetivo = None

            print("[Resolvedor-BFS] Iniciando exploração em largura...")

            while fila:
                pos_alvo = fila.popleft()

                # Navega fisicamente até pos_alvo
                caminho_ate_alvo = self._reconstruir_caminho(pais, pos_alvo)
                await self._navegar_para(caminho_ate_alvo, caminho_fisico)
                caminho_fisico = caminho_ate_alvo

                # Verifica objetivo
                if await self._pedir_objetivo():
                    objetivo = pos_alvo
                    print(f"[Resolvedor-BFS] Objetivo alcançado! Posição: {pos_alvo}")
                    break

                # Expande vizinhos
                direcoes = await self._pedir_sucessores()
                for d in direcoes:
                    prox = mover_logico(pos_alvo, d)
                    if prox not in visitados:
                        visitados.add(prox)
                        pais[prox] = (pos_alvo, d)
                        fila.append(prox)

            if objetivo is None:
                print("[Resolvedor-BFS] Labirinto sem solução!")
                await self.agent.stop()
                return

            caminho_final = self._reconstruir_caminho(pais, objetivo)
            print(f"[Resolvedor-BFS] Caminho mínimo encontrado: {len(caminho_final)} passos")
            await self._enviar_proposta(caminho_final)
            print("[Resolvedor-BFS] Finalizando.")
            await self.agent.stop()

        def _reconstruir_caminho(self, pais, pos):
            """Reconstrói a lista de direções do início até `pos` usando o dicionário pais."""
            caminho = []
            atual = pos
            while pais[atual] is not None:
                pai, direcao = pais[atual]
                caminho.append(direcao)
                atual = pai
            caminho.reverse()
            return caminho

        async def _navegar_para(self, destino, atual):
            """
            Move o agente fisicamente do caminho `atual` para o caminho `destino`.
            Encontra o prefixo comum e recua/avança conforme necessário.
            """
            # Encontra o comprimento do prefixo comum
            i = 0
            while i < len(atual) and i < len(destino) and atual[i] == destino[i]:
                i += 1

            # Recua os passos que diferem do caminho atual
            for j in range(len(atual) - 1, i - 1, -1):
                await self._pedir_mover(OPOSTO[atual[j]])

            # Avança até o destino
            for j in range(i, len(destino)):
                await self._pedir_mover(destino[j])
