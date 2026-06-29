# labirinto.py

class Labirinto:
    def __init__(self):
        # 0 = Caminho livre, 1 = Parede
        self.mapa = [
            [0, 1, 0, 0, 0, 1, 1, 0, 0, 0], 
            [0, 1, 0, 1, 1, 0, 1, 0, 1, 0], 
            [0, 0, 0, 0, 1, 0, 0, 0, 1, 0], 
            [1, 1, 1, 0, 1, 1, 1, 1, 1, 0], 
            [0, 0, 0, 0, 0, 0, 0, 0, 1, 0], 
            [0, 1, 1, 1, 1, 1, 1, 0, 1, 0], 
            [0, 1, 0, 0, 0, 0, 1, 0, 0, 0], 
            [0, 1, 0, 1, 1, 0, 1, 1, 1, 0], 
            [0, 0, 0, 1, 0, 0, 0, 0, 1, 0], 
            [1, 1, 0, 0, 0, 1, 1, 0, 0, 0]  
        ]
        self.inicio = (0, 0)
        self.fim = (2, 9)
        self.pos_atual = list(self.inicio)

    def get_sucessores(self):
        r, c = self.pos_atual
        movimentos = []
        direcoes = {'C': (-1, 0), 'B': (1, 0), 'E': (0, -1), 'D': (0, 1)}
        for dir_name, (dr, dc) in direcoes.items():
            nr, nc = r + dr, c + dc
            if 0 <= nr < 10 and 0 <= nc < 10 and self.mapa[nr][nc] == 0:
                movimentos.append(dir_name)
        return movimentos

    def is_objetivo(self):
        return tuple(self.pos_atual) == self.fim

    def mover(self, direcao):
        r, c = self.pos_atual
        direcoes = {'C': (-1, 0), 'B': (1, 0), 'E': (0, -1), 'D': (0, 1)}
        if direcao in direcoes:
            dr, dc = direcoes[direcao]
            nr, nc = r + dr, c + dc
            if 0 <= nr < 10 and 0 <= nc < 10 and self.mapa[nr][nc] == 0:
                self.pos_atual = [nr, nc]
                return True
        return False

    def validar_caminho(self, caminho_str):
        if not caminho_str:
            return False
        dirs = caminho_str.split(',')
        pos = list(self.inicio)
        direcoes = {'C': (-1, 0), 'B': (1, 0), 'E': (0, -1), 'D': (0, 1)}
        for d in dirs:
            if d not in direcoes:
                return False
            dr, dc = direcoes[d]
            pos[0] += dr
            pos[1] += dc
            if not (0 <= pos[0] < 10 and 0 <= pos[1] < 10) or self.mapa[pos[0]][pos[1]] == 1:
                return False
        return tuple(pos) == self.fim
