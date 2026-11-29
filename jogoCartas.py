from typing import List, Optional, Any
from dataclasses import dataclass, replace
from random import randint, sample, shuffle
from time import sleep
import os

# --- IMPORTANDO BIBLIOTECA PARA MUDAR CORES
from colorama import Fore, Style, init
init(autoreset=True)

# yaspin é uma biblioteca externa (pip install yaspin).
# Se não estiver instalada, o jogo continua funcionando sem o spinner animado.
try:
    from yaspin import yaspin
except ImportError:
    yaspin = None

# ---- ESTRUTURAS DE DADOS ----
# PILHA DE COMPRA
class Stack:
    def __init__(self):
        self._data: List[Any] = []

    def push(self, item: Any) -> None:
        self._data.append(item)

    def pop(self) -> Any:
        try:
            if not self._data:
                raise IndexError("A pilha de compra está vazia")
            return self._data.pop()
        except IndexError as e:
            print(e)
        return None

    def peek(self) -> Any:
        try:
            if not self._data:
                raise IndexError("A pilha de compra está vazia")
            return self._data[-1]
        except IndexError as e:
            print(e)
        return None

    def is_empty(self) -> bool:
        return len(self._data) == 0

    def size(self) -> int:
        return len(self._data)

# PILHA DE DESCARTE
class Queue:
    def __init__(self):
        self._data: List[Any] = []

    def enqueue(self, item: Any) -> None:
        self._data.append(item)

    def dequeue(self) -> Any:
        try:
            if not self._data:
                raise IndexError("A pilha de descarte está vazia")
            return self._data.pop(0)
        except IndexError as e:
            print(e)
        return None

    def peek(self) -> Any:
        try:
            if not self._data:
                raise IndexError("A pilha de descarte está vazia")
            return self._data[0]
        except IndexError as e:
            print(e)
        return None

    def is_empty(self) -> bool:
        return len(self._data) == 0

    def size(self) -> int:
        return len(self._data)

# CAMPO DE BATALHA
@dataclass
class ElementPriority:
    item: Any
    priority: int


class PriorityQueue:
    def __init__(self, capacity: Optional[int] = None):
        self._data: List[ElementPriority] = []
        self.capacity = capacity

    def enqueue(self, item: Any, priority: int) -> bool:
        if self.is_full():
            print("A fila de prioridade está cheia")
            return False

        position = len(self._data)

        for i, element in enumerate(self._data):
            if priority > element.priority:
                position = i
                break

        self._data.insert(position, ElementPriority(item, priority))
        return True

    def dequeue(self) -> Any:
        try:
            if not self._data:
                raise IndexError("O campo de batalha está vazio")
            return self._data.pop(0).item
        except IndexError as e:
            print(e)
        return None

    def peek(self) -> Any:
        try:
            if not self._data:
                raise IndexError("O campo de batalha está vazio")
            return self._data[0].item
        except IndexError as e:
            print(e)
        return None

    def is_empty(self) -> bool:
        return len(self._data) == 0

    def is_full(self) -> bool:
        return self.capacity is not None and len(self._data) >= self.capacity

    def size(self) -> int:
        return len(self._data)

    def to_list(self) -> List[Any]:
        return [element.item for element in self._data]

    def remove(self, item: Any) -> bool:
        for i, element in enumerate(self._data):
            if element.item is item:
                self._data.pop(i)
                return True
        return False

# ---- CARTAS ----
TOTAL_POINTS = 15
MIN_POINTS = 1
MAX_POINTS = 10
MIN_FOCUS_POINTS = 7

ATTACK_MIN, ATTACK_MAX = 6, 10
DEFENSE_MIN, DEFENSE_MAX = 9, 15
SPEED_MIN, SPEED_MAX = 1, 10

CARD_NAMES = [
    "Cavaleiro", "Dragão", "Aranha Gigante", "Gigante", "Clériga",
    "Assassino", "Arqueira", "Mago", "Morto-Vivo", "Esqueleto",
    "Bárbaro", "Alcateia de Lobos", "Piromante", "Ladrão", "Feiticeira",
    "Caçador", "Rei", "Slime Grande", "Minotauro", "Fada",
    "Espírito da Floresta", "Druída", "Urso", "Golem de Pedra",
    "Homem-Peixe", "Anão", "Duende", "Elfo", "Orc", "Ogro", "Diabrete",
    "Demônio", "Draconato", "Centauro", "Grupo de Goblins",
]

ATTACK_BY_POINTS = {
    1: 6, 2: 6,
    3: 7, 4: 7,
    5: 8, 6: 8,
    7: 9, 8: 9,
    9: 10, 10: 10,
}

DEFENSE_BY_POINTS = {
    1: 9,
    2: 10,
    3: 11, 4: 11,
    5: 12,
    6: 13, 7: 13,
    8: 14,
    9: 15, 10: 15,
}

@dataclass(frozen=True)
class Card:
    attack: int
    defense: int
    speed: int
    attack_points: int
    defense_points: int
    speed_points: int
    focus: str = "balanceada"
    nome: str = ""

    @property
    def total_points(self) -> int:
        return self.attack_points + self.defense_points + self.speed_points

    @property
    def stats_key(self) -> tuple[int, int, int]:
        return self.attack, self.defense, self.speed

    def __str__(self) -> str:
        return (
            f"{self.nome:20s} | "
            f"ATQ={self.attack:2d} | DEF={self.defense:2d} | "
            f"VEL={self.speed:2d} | "
            f"foco={self.focus} |"
        )

@dataclass(frozen=True)
class AttackResult:
    die_1: int
    die_2: int
    attack_total: int
    hit: bool
    critical: Optional[str] = None

    def __str__(self) -> str:
        if self.critical == "critical_miss":
            result = "ERRO CRÍTICO"
        elif self.critical == "critical_hit":
            result = "ACERTO CRÍTICO"
        elif self.hit:
            result = "ACERTO"
        else:
            result = "ERRO"

        return (
            f"dados={self.die_1}+{self.die_2} | "
            f"ataque final={self.attack_total} | {result}"
        )

def build_all_allocations() -> list[tuple[int, int, int]]:
    allocations = []

    for pa in range(MIN_POINTS, MAX_POINTS + 1):
        for pd in range(MIN_POINTS, MAX_POINTS + 1):
            pv = TOTAL_POINTS - pa - pd

            if MIN_POINTS <= pv <= MAX_POINTS:
                allocations.append((pa, pd, pv))

    return allocations

ALL_ALLOCATIONS = build_all_allocations()

def card_from_allocation(
    attack_points: int,
    defense_points: int,
    speed_points: int,
    focus: str = "balanceada",
    nome: str = "",
) -> Card:
    points = (attack_points, defense_points, speed_points)

    if any(p < MIN_POINTS or p > MAX_POINTS for p in points):
        raise ValueError("Cada atributo deve receber entre 1 e 10 pontos.")

    if sum(points) != TOTAL_POINTS:
        raise ValueError(f"A distribuição precisa somar {TOTAL_POINTS} pontos.")

    return Card(
        attack=ATTACK_BY_POINTS[attack_points],
        defense=DEFENSE_BY_POINTS[defense_points],
        speed=speed_points,
        attack_points=attack_points,
        defense_points=defense_points,
        speed_points=speed_points,
        focus=focus,
        nome=nome,
    )

FOCUS_INDEX = {
    "ataque": 0,
    "defesa": 1,
    "veloz": 2,
}

def normalize_focus(focus: str) -> str:
    aliases = {
        "ataque": "ataque",
        "atq": "ataque",
        "defesa": "defesa",
        "def": "defesa",
        "veloz": "veloz",
        "velocidade": "veloz",
        "vel": "veloz",
    }

    key = focus.strip().lower()

    if key not in aliases:
        raise ValueError("Tipo inválido. Use ataque, defesa ou veloz.")

    return aliases[key]

def build_focus_pool(focus: str) -> list[Card]:
    focus = normalize_focus(focus)
    index = FOCUS_INDEX[focus]
    unique: dict[tuple[int, int, int], Card] = {}

    for allocation in ALL_ALLOCATIONS:
        main = allocation[index]

        if main < MIN_FOCUS_POINTS:
            continue

        if any(main <= allocation[i] for i in range(3) if i != index):
            continue

        card = card_from_allocation(*allocation, focus=focus)
        unique.setdefault(card.stats_key, card)

    return list(unique.values())

FOCUS_POOLS = {
    focus: build_focus_pool(focus)
    for focus in FOCUS_INDEX
}

def take_random_cards(cards: list[Card], amount: int) -> list[Card]:
    result = []

    while amount > 0:
        cycle_size = min(amount, len(cards))
        result.extend(sample(cards, cycle_size))
        amount -= cycle_size

    return result

def generate_cards(amount: int) -> list[Card]:
    focuses = ["ataque", "defesa", "veloz"]
    base, remainder = divmod(amount, 3)

    counts = {focus: base for focus in focuses}

    extra_focuses = focuses.copy()
    shuffle(extra_focuses)

    for focus in extra_focuses[:remainder]:
        counts[focus] += 1

    result = []

    for focus in focuses:
        result.extend(
            take_random_cards(
                FOCUS_POOLS[focus],
                counts[focus],
            )
        )

    nomes = sample(CARD_NAMES, amount)
    result = [replace(card, nome=nome) for card, nome in zip(result, nomes)]

    shuffle(result)
    return result

def attack_test(attacker: Card, defender: Card) -> AttackResult:
    d1 = randint(1, 4)
    d2 = randint(1, 4)
    attack_total = attacker.attack + d1 + d2

    if d1 == 1 and d2 == 1:
        return AttackResult(
            d1, d2, attack_total,
            hit=False,
            critical="critical_miss",
        )

    if d1 == 4 and d2 == 4:
        return AttackResult(
            d1, d2, attack_total,
            hit=True,
            critical="critical_hit",
        )

    return AttackResult(
        d1,
        d2,
        attack_total,
        hit=attack_total > defender.defense,
    )

def print_cards(cards: list[Card]) -> None:
    for i, card in enumerate(cards, start=1):
        print(f"{i:3d}. {card}")

def print_cards_box(cards: list[Card], titulo: str) -> None:
    linhas = [f'{i:3d}. {card}' for i, card in enumerate(cards, start=1)]

    if not linhas:
        linhas = ['  (vazia)']

    largura = max(len(titulo) + 2, *(len(linha) for linha in linhas))

    print(f'┌─ {titulo} ' + '─' * (largura - len(titulo) - 1) + '┐')
    for linha in linhas:
        print(f'│ {linha.ljust(largura)} │')
    print('└' + '─' * (largura + 2) + '┘')

def menu_generate_many() -> list[Card]:
    amount = 30
    cards = generate_cards(amount)

    counts = {"ataque": 0, "defesa": 0, "veloz": 0}

    for card in cards:
        counts[card.focus] += 1

    print("\nDistribuição:")
    for focus, count in counts.items():
        print(f"  {focus:7s}: {count}")

    return cards

# ---- INFOS JOGADORES ----
MAX_MAO = 10
MAX_CAMPO = 5
CARTAS_INICIAIS = 5
PAUSA_ENTRE_TURNOS = 3
MULT_DANO_CRITICO = 2

class Jogador:
    def __init__(self, nome, vida=20):
        self.nome = nome
        self.vida = vida
        self.pilhaCompra = Stack()
        self.mao = []
        self.pilhaDescarte = Queue()
        self.campo = PriorityQueue(MAX_CAMPO)

    def reabastecer_pilha_compra(self) -> bool:
        if not self.pilhaCompra.is_empty() or self.pilhaDescarte.is_empty():
            return False

        cartas = []

        while not self.pilhaDescarte.is_empty():
            cartas.append(self.pilhaDescarte.dequeue())

        shuffle(cartas)

        for carta in cartas:
            self.pilhaCompra.push(carta)

        print(
            f'\nA pilha de compra de {self.nome} acabou! '
            f'As {len(cartas)} cartas do descarte foram embaralhadas '
            f'e voltaram para a pilha de compra.'
        )
        return True

    def comprar_carta(self, acao) -> bool:
        if len(self.mao) >= MAX_MAO:
            print(f'{self.nome} já está com a mão cheia ({MAX_MAO} cartas).')
            return False

        if acao == '2':
            if self.pilhaDescarte.is_empty():
                print(f'{self.nome} não tem mais cartas na pilha de descarte.')
                return False

            self.mao.append(self.pilhaDescarte.dequeue())
            return True

        self.reabastecer_pilha_compra()

        if self.pilhaCompra.is_empty():
            print(f'{self.nome} não tem mais cartas na pilha de compra.')
            return False

        self.mao.append(self.pilhaCompra.pop())
        return True

    def jogar_no_campo(self, numero: int) -> Card:
        if self.campo.is_full():
            raise ValueError(
                f'Seu campo de batalha está cheio ({MAX_CAMPO} cartas).'
            )

        if not 1 <= numero <= len(self.mao):
            raise ValueError(
                f'Número inválido. Escolha uma carta de 1 a {len(self.mao)}.'
            )

        carta = self.mao.pop(numero - 1)

        self.campo.enqueue(carta, carta.speed)

        return carta

def cadastro_jogador() -> list[Jogador]:
    jogadores = []

    for i in range(2):
        nomeJogador = input(f'Jogador {i + 1}, digite seu nome:\n')

        jogador = Jogador(nomeJogador)
        cartas = menu_generate_many()

        print(f'\nNome de jogador: {jogador.nome}')
        print('Baralho de jogador:')
        print_cards(cartas)
        print()

        shuffle(cartas)

        for carta in cartas:
            jogador.pilhaCompra.push(carta)

        jogadores.append(jogador)

    input('Aperte enter para iniciar o jogo')
    return jogadores

def mostrar_campo(titulo: str, jogador: Jogador) -> None:
    print(f'\n[{titulo}] ({jogador.campo.size()}/{MAX_CAMPO})')

    if jogador.campo.is_empty():
        print('  (vazio)')
    else:
        print_cards(jogador.campo.to_list())


# ---- COMBATE ----
def comparar_cartas(carta_j1: Card, carta_j2: Card) -> int:

    atributos_j1 = (
        carta_j1.speed,
        carta_j1.attack,
        carta_j1.defense,
    )

    atributos_j2 = (
        carta_j2.speed,
        carta_j2.attack,
        carta_j2.defense,
    )

    if atributos_j1 > atributos_j2:
        return 1

    if atributos_j2 > atributos_j1:
        return -1

    return 0

def resolver_ataque_carta(
    atacante: Jogador,
    carta_atacante: Card,
    defensor: Jogador,
    carta_defensora: Card,
) -> None:

    resultado = attack_test(carta_atacante, carta_defensora)

    print(
        f'\n{carta_atacante.nome} ({atacante.nome}) '
        f'ataca {carta_defensora.nome} ({defensor.nome})'
    )
    print(resultado)

    if not resultado.hit:
        print(f'{carta_defensora.nome} resistiu ao ataque!')
        return

    dano = resultado.attack_total

    if resultado.critical == 'critical_hit':
        dano *= MULT_DANO_CRITICO

    dano_excedente = max(0, dano - carta_defensora.defense)

    defensor.campo.remove(carta_defensora)
    defensor.pilhaDescarte.enqueue(carta_defensora)

    print(
        f'\n{carta_defensora.nome} foi destruída '
        f'e enviada para o descarte!'
    )

    if defensor.campo.is_empty() and dano_excedente > 0:
        defensor.vida -= dano_excedente

        print(
            f'\nO campo de batalha de {defensor.nome} está vazio!'
            f'\nO dano excedente de {dano_excedente} '
            f'foi aplicado diretamente à vida do jogador.'
            f'\nVida atual de {defensor.nome}: {max(defensor.vida, 0)}'
        )

        if defensor.vida <= 0:
            print(f'\n{defensor.nome} foi derrotado!')

    elif dano_excedente > 0:
        print(
            f'{defensor.nome} ainda possui cartas no campo. '
        )


def ataque_direto(atacante: Jogador, defensor: Jogador, carta: Card) -> None:
    d1 = randint(1, 4)
    d2 = randint(1, 4)
    dano = carta.attack + d1 + d2

    defensor.vida -= dano

    print(
        f'\n{carta.nome} ({atacante.nome}) não encontrou adversária '
        f'e ataca {defensor.nome} diretamente!'
    )
    print(
        f'Dano: {carta.attack}+{d1}+{d2} = {dano}. '
        f'Vida de {defensor.nome}: {max(defensor.vida, 0)}'
    )

    if defensor.vida <= 0:
        print(f'{defensor.nome} foi derrotado!')


def combate_recursivo(
    j1: Jogador,
    j2: Jogador,
    cartas_j1: list[Card],
    cartas_j2: list[Card],
    indice: int = 0,
) -> None:

    total_posicoes = max(len(cartas_j1), len(cartas_j2))

    if indice >= total_posicoes:
        return

    if j1.vida <= 0 or j2.vida <= 0:
        return

    tem_carta_j1 = indice < len(cartas_j1)
    tem_carta_j2 = indice < len(cartas_j2)

    if tem_carta_j1 and tem_carta_j2:
        carta_j1 = cartas_j1[indice]
        carta_j2 = cartas_j2[indice]

        vencedor = comparar_cartas(carta_j1, carta_j2)

        if vencedor == 1:
            print(
                f'\nComparação da posição {indice + 1}: '
                f'{carta_j1.nome} vence pelos atributos.'
            )

            resolver_ataque_carta(
                j1, carta_j1,
                j2, carta_j2,
            )

            if any(c is carta_j2 for c in j2.campo.to_list()):
                resolver_ataque_carta(
                    j2, carta_j2,
                    j1, carta_j1,
                )

        elif vencedor == -1:
            print(
                f'\nComparação da posição {indice + 1}: '
                f'{carta_j2.nome} vence pelos atributos.'
            )

            resolver_ataque_carta(
                j2, carta_j2,
                j1, carta_j1,
            )

            if any(c is carta_j1 for c in j1.campo.to_list()):
                resolver_ataque_carta(
                    j1, carta_j1,
                    j2, carta_j2,
                )

        else:
            print(
                f'\nComparação da posição {indice + 1}: '
                f'{carta_j1.nome} e {carta_j2.nome} empataram '
                f'em velocidade, ataque e defesa. Ninguém ataca.'
            )

    elif tem_carta_j1:
        carta_j1 = cartas_j1[indice]
        ataque_direto(j1, j2, carta_j1)

    elif tem_carta_j2:
        carta_j2 = cartas_j2[indice]
        ataque_direto(j2, j1, carta_j2)

    sleep(1)

    combate_recursivo(
        j1,
        j2,
        cartas_j1,
        cartas_j2,
        indice + 1,
    )


def fase_combate(j1: Jogador, j2: Jogador) -> bool:
    cartas_j1 = j1.campo.to_list()
    cartas_j2 = j2.campo.to_list()

    if not cartas_j1 and not cartas_j2:
        print('\nNenhum jogador possui cartas no campo. Não haverá combate.')
        return False

    print('\n========== FASE DE COMBATE ==========')
    print(f'Campo de {j1.nome}:')
    print_cards(cartas_j1)

    print(f'\nCampo de {j2.nome}:')
    print_cards(cartas_j2)

    combate_recursivo(
        j1,
        j2,
        cartas_j1,
        cartas_j2,
    )

    print('\n========== FIM DO COMBATE ==========')
    return True



# ---- TURNO DO JOGADOR ----
def executar_turno(jogador: Jogador, inimigo: Jogador, turno: int) -> None:
    comprou = False
    jogou = False

    jogador.reabastecer_pilha_compra()

    while True:
        print(f'\n===== Turno {turno} =====')
        print(f'Vez de: {Fore.BLUE}{jogador.nome}{Style.RESET_ALL}\n')

        print(
            f'Vida: {Fore.BLUE}{jogador.nome}{Style.RESET_ALL} = {jogador.vida} | '
            f'{Fore.RED}{inimigo.nome}{Style.RESET_ALL} = {inimigo.vida}'
        )

        mostrar_campo(f'Campo de {inimigo.nome} (inimigo)', inimigo)
        mostrar_campo(f'Campo de {jogador.nome} (você)', jogador)

        print(f'\nCartas na pilha de descarte: {jogador.pilhaDescarte.size()}')
        print(f'Cartas na pilha de compra: {jogador.pilhaCompra.size()}')
        print()

        print_cards_box(jogador.mao, f'Sua mão ({len(jogador.mao)}/{MAX_MAO})')

        print(Fore.GREEN + '\n1 - Comprar carta da pilha de compra')
        print(Fore.GREEN + '\n2 - Comprar carta da pilha de descarte')
        print(Fore.BLUE + '\n3 - Adicionar carta no campo de batalha')
        print(Fore.YELLOW + '\n4 - Passar a vez')

        acao = input('\nEscolha sua ação: ').strip()

        try:
            if acao == '1':
                if comprou:
                    print('Você já comprou uma carta neste turno.')

                elif jogador.comprar_carta(acao):
                    comprou = True

            elif acao == '2':
                if comprou:
                    print('Você já comprou uma carta neste turno.')

                elif jogador.comprar_carta(acao):
                    comprou = True

            elif acao == '3':
                if jogou:
                    print('Você já adicionou uma carta ao campo neste turno.')

                elif jogador.campo.is_full():
                    print(f'Seu campo de batalha está cheio ({MAX_CAMPO} cartas).')

                elif not jogador.mao:
                    print('Você não tem cartas na mão.')

                else:
                    entrada = input(
                        'Qual carta deseja colocar em campo? (número): '
                    ).strip()

                    if not entrada.isdigit():
                        print('Digite um número válido.')

                    else:
                        carta = jogador.jogar_no_campo(int(entrada))
                        jogou = True

                        print(f'{carta.nome} foi colocada no campo!')

            elif acao == '4':
                print(f'{jogador.nome} passou a vez.')
                break

            else:
                print('Opção inválida.')

        except ValueError as erro:
            print(erro)

        sleep(1)


# ---- TELA DE CARREGAMENTO ----
VERSAO_JOGO = "Beta"
criadores = ['Rafael Villela','Rafael Nascimento','Heitor Zanchi','Gabriel Lorenssetti', 'Fernanda Diel']
TEMPO_CARREGAMENTO = 0.065

NOME_JOGO = "Gurus TCG"

LOGO_JOGO = """
     ██████╗ ██╗   ██╗██████╗ ██╗   ██╗███████╗
    ██╔════╝ ██║   ██║██╔══██╗██║   ██║██╔════╝
    ██║  ███╗██║   ██║██████╔╝██║   ██║███████╗
    ██║   ██║██║   ██║██╔══██╗██║   ██║╚════██║
    ╚██████╔╝╚██████╔╝██║  ██║╚██████╔╝███████║
     ╚═════╝  ╚═════╝ ╚═╝  ╚═╝ ╚═════╝ ╚══════╝

    ████████╗ ██████╗ ██████╗
    ╚══██╔══╝██╔════╝██╔════╝
       ██║   ██║     ██║  ███╗
       ██║   ██║     ██║   ██║
       ██║   ╚██████╗╚██████╔╝
       ╚═╝    ╚═════╝ ╚═════╝
"""

def limpar_tela() -> None:
    # 'cls' funciona no Windows; 'clear' no Linux e no Mac
    os.system('cls' if os.name == 'nt' else 'clear')

def tela_carregamento() -> None:
    print(f'\nBem-vindo ao {NOME_JOGO}!')
    print(f'\nVersão do Jogo: {VERSAO_JOGO}\n')
    print(f'\nDesenvolvido por: {", ".join(criadores)}\n')
    print(LOGO_JOGO)

    if yaspin is None:
        # Plano B: sem a biblioteca, mostra só a porcentagem na mesma linha
        for i in range(101):
            print(f'\rPreparando Batalhas... {i}%', end='', flush=True)
            sleep(TEMPO_CARREGAMENTO)
        print()
    else:
        with yaspin(text='...', color='blue') as spinner:
            for i in range(101):
                spinner.text = f'Preparando Batalhas... {i}%'
                sleep(TEMPO_CARREGAMENTO)


# ---- TRANSIÇÃO ENTRE JOGADORES ----
def transicao_jogador(jogador: Jogador) -> None:
    print(f'\n\n>>> Preparando a vez de {Fore.BLUE}{jogador.nome}{Style.RESET_ALL}', end='', flush=True)

    for _ in range(3):
        sleep(0.5)
        print('.', end='', flush=True)

    sleep(0.5)
    print()


# ---- JOGO ----

def Main():
    # Tela de carregamento (logo + barra de progresso)
    tela_carregamento()

    # Depois de carregar, espera o jogador apertar enter
    input('Jogo Carregado!\n\nAperte enter para iniciar')
    limpar_tela()

    print('---- CRIAÇÃO DE JOGADOR ----')
    jogadores = cadastro_jogador()

    for jogador in jogadores:
        for _ in range(CARTAS_INICIAIS):
            jogador.comprar_carta(acao=0)

    rodada = 0
    indice_inicial = 0

    while all(j.vida > 0 for j in jogadores):
        rodada += 1

        print(f'\n\n========== RODADA {rodada} ==========')

        ordem = [
            indice_inicial,
            1 - indice_inicial,
        ]

        for indice in ordem:
            if any(j.vida <= 0 for j in jogadores):
                break

            jogador = jogadores[indice]
            inimigo = jogadores[1 - indice]

            transicao_jogador(jogador)

            executar_turno(
                jogador,
                inimigo,
                rodada,
            )

        if all(j.vida > 0 for j in jogadores):
            fase_combate(jogadores[0], jogadores[1])

        indice_inicial = 1 - indice_inicial

        if all(j.vida > 0 for j in jogadores):
            print('\nPróxima rodada em:')
            for segundos in range(PAUSA_ENTRE_TURNOS, 0, -1):
                print(f'{segundos}...')
                sleep(1)

    for jogador in jogadores:
        if jogador.vida > 0:
            print(f'\nFim de jogo! {jogador.nome} venceu!')

    return jogadores


if __name__ == "__main__":
    Main()