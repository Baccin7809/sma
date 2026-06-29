# AgenteLabirinto.py
from spade.agent import Agent
from spade.behaviour import CyclicBehaviour
from spade.template import Template
from spade.message import Message
from labirinto import Labirinto


class AgenteLabirinto(Agent):
    def __init__(self, jid, password):
        super().__init__(jid, password)
        self.labirinto = Labirinto()

    async def setup(self):#metodo que configura o agente assim q liga
        print("Iniciando Agente Labirinto...")

        # Comportamento para escutar REQUISIÇÕES (sucessores, mover, objetivo)
        escuta_req = EscutaRequisicoes(self)
        t_req = Template(metadata={"performative": "request"})#filtro q so aceita msg request
        self.add_behaviour(escuta_req, t_req)

        # Comportamento para escutar PROPOSTAS de caminhos finais
        escuta_prop = EscutaPropostas(self)
        t_prop = Template(metadata={"performative": "propose"})#filtro q so aceita msg propose
        self.add_behaviour(escuta_prop, t_prop)


class EscutaRequisicoes(CyclicBehaviour):
    def __init__(self, agent):
        super().__init__()
        self.agent = agent

    async def run(self):#meetodo loop
        msg = await self.receive(timeout=5)#fica espereando msg
        if msg:
            resposta = Message(to=str(msg.sender), metadata={"performative": "inform"})

            if msg.body == "sucessores":
                # Retorna direções livres a partir da posição atual
                suc = self.agent.labirinto.get_sucessores()
                resposta.body = ",".join(suc) if suc else ""

            elif msg.body == "objetivo":
                # Informa se a posição atual é o objetivo
                resposta.body = str(self.agent.labirinto.is_objetivo())

            elif msg.body.startswith("mover:"):
                # Tenta mover o agente resolvedor na direção solicitada
                direcao = msg.body.split(":", 1)[1]
                sucesso = self.agent.labirinto.mover(direcao)
                resposta.body = "OK" if sucesso else "ERRO"

            else:
                resposta.body = "INVALIDO"

            await self.send(resposta)


class EscutaPropostas(CyclicBehaviour):
    def __init__(self, agent):
        super().__init__()
        self.agent = agent

    async def run(self):
        msg = await self.receive(timeout=5)
        if msg:
            print("[Labirinto] Recebeu proposta de caminho final para validação.")
            resposta = Message(to=str(msg.sender), metadata={"performative": "inform"})

            caminho = msg.body.replace("caminho:", "")
            valido = self.agent.labirinto.validar_caminho(caminho)

            if valido:
                resposta.body = "VALIDO"
                print("[Labirinto] O caminho enviado é VÁLIDO! Objetivo concluído.")
            else:
                resposta.body = "INVALIDO"
                print("[Labirinto] O caminho enviado é INVÁLIDO.")

            await self.send(resposta)
            print("[Labirinto] Desligando o sistema...")
            await self.agent.stop()
