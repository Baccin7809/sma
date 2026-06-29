# main_mas.py
"""
Executa o sistema multiagentes em memória, sem precisar de servidor XMPP.

Mock intercepta:
  - Agent.start    : inicializa _alive e chama setup() (sem XMPP)
  - Agent.stop     : limpa _alive e sinaliza _done
  - Agent.is_alive : lê o evento _alive
  - behaviour.send : roteia direto para queue do behaviour destino

O receive() do SPADE já usa self.queue (asyncio.Queue) internamente.

Uso:
    python main_mas.py          # DFS (padrão)
    python main_mas.py dfs
    python main_mas.py bfs
"""
import asyncio
import sys
import logging

logging.basicConfig(level=logging.WARNING)

# ─────────────────────────────────────────────────────────────────────────────
# Mock mínimo do runtime SPADE
# ─────────────────────────────────────────────────────────────────────────────
from spade.agent import Agent
from spade.behaviour import CyclicBehaviour, OneShotBehaviour
from spade.message import Message

_AGENTES: dict = {}   # JID str -> instância Agent


async def _mock_start(self, auto_register=False):
    _AGENTES[str(self.jid)] = self
    self._alive = asyncio.Event()
    self._done  = asyncio.Event()
    self._alive.set()
    await self.setup()


async def _mock_stop(self):
    if hasattr(self, "_alive"):
        self._alive.clear()
    if hasattr(self, "_done"):
        self._done.set()


def _mock_is_alive(self):
    return self._alive.is_set() if hasattr(self, "_alive") else False


async def _mock_send(self, msg: Message):
    """Roteia a mensagem para a queue do behaviour correto no agente destino."""
    if msg.empty_sender():
        msg.sender = str(self.agent.jid)
    destino = str(msg.to)
    agente_alvo = _AGENTES.get(destino)
    if agente_alvo is None:
        print(f"[mock] Agente '{destino}' não encontrado!")
        return
    for b in agente_alvo.behaviours:
        template = getattr(b, "template", None)
        if template is None or template.match(msg):
            await b.queue.put(msg)
            return
    print(f"[mock] Sem behaviour compatível em '{destino}': {msg.body!r}")


Agent.start    = _mock_start
Agent.stop     = _mock_stop
Agent.is_alive = _mock_is_alive
CyclicBehaviour.send  = _mock_send
OneShotBehaviour.send = _mock_send
# ─────────────────────────────────────────────────────────────────────────────

from AgenteLabirinto  import AgenteLabirinto
from AgenteResolvedor import AgenteResolvedor

AGENTE_LABIRINTO = "AgenteLabirinto@localhost"
AGENTE_RESOLVEDOR = "AgenteResolvedor@localhost"
SENHA = "senha123"


async def main():
    estrategia = sys.argv[1].lower() if len(sys.argv) > 1 else "dfs"
    if estrategia not in ("dfs", "bfs"):
        print(f"Estratégia inválida: '{estrategia}'. Use 'dfs' ou 'bfs'.")
        return

   
    print("  Sistema Multiagentes — Labirinto 10x10")
    print(f"  Estratégia: {estrategia.upper()}")
    

    lab = AgenteLabirinto(AGENTE_LABIRINTO, SENHA)
    await lab.start()
    print("Agente Labirinto pronto.\n")

    await asyncio.sleep(0.05)

    res = AgenteResolvedor(AGENTE_RESOLVEDOR, SENHA, estrategia=estrategia)
    await res.start()
    print("Agente Resolvedor iniciado.\n")

    try:
        # Aguarda sinalização de término do Resolvedor (agent.stop() seta _done)
        await asyncio.wait_for(res._done.wait(), timeout=60)
        print("\n[main] Execução finalizada com sucesso.")
    except asyncio.TimeoutError:
        print("\n[main] Tempo limite excedido.")
    except KeyboardInterrupt:
        print("\n[main] Interrompido pelo usuário.")
    finally:
        await res.stop()
        await lab.stop()


if __name__ == "__main__":
    asyncio.run(main())
