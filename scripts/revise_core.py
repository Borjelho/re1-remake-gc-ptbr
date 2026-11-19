"""
Revises all 219 entries of etc/core.dat (core.json) directly against Capcom's USA original,
restoring deleted door/key clues, fixing shifted Mansion key emblems, fixing Memory Card softlocks,
unifying glossary terms, and polishing FMV subtitles.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from re1_codec import build_text_table, encode_words

REPO_ROOT = Path(__file__).resolve().parent.parent
BASE_DIR = Path(os.environ.get("RE1_WORK_DIR", REPO_ROOT))
EXTRACTED_DIR = BASE_DIR / "extracted"
if not EXTRACTED_DIR.exists() and (REPO_ROOT.parent / "tools" / "extracted").exists():
    EXTRACTED_DIR = REPO_ROOT.parent / "tools" / "extracted"
REVISED_DIR = REPO_ROOT / "texts"


def tw_loc(label: str, include_op18: bool = True) -> str:
    """Builds a typewriter save location string with per-character clack SE opcodes matching Capcom's format."""
    parts = ["{OP18:0}/{SE:0,20} {SE:0,21}" if include_op18 else "/{SE:0,20} {SE:0,21}"]
    words = label.split(" ")
    for w_idx, word in enumerate(words):
        for ch in word:
            parts.append(f"{ch}{{SE:0,20}}")
        if w_idx + 1 < len(words):
            parts.append(" {SE:0,21}")
    parts.append("{SE:0,22}")
    return "".join(parts)


REVISED_CORE = {
    0: "",
    # Doors & Locks (001..019) — Restored SE:1,25 / SE:1,26 and all deleted/shifted clues!
    1: "{SE:1,25}Está trancada.{BTN}{PAGE}É uma fechadura antiga, com\nmecanismo bem simples.",
    2: "{SE:1,25}Está trancada.{BTN}{PAGE}Com uma {GRN}Gazua{/C}, eu\nprovavelmente a abriria.",
    3: "{SE:1,25}Está trancada.{BTN}{PAGE}{GRN}O emblema de uma espada\n{/C}está gravado na fechadura.",
    4: "{SE:1,26}Está trancada.{BTN}{PAGE}{GRN}O emblema de uma espada\n{/C}está gravado na fechadura.",
    5: "{SE:1,25}Está trancada.{BTN}{PAGE}{GRN}O emblema de um escudo\n{/C}está gravado na fechadura.",
    6: "{SE:1,26}Está trancada.{BTN}{PAGE}{GRN}O emblema de uma armadura\n{/C}está gravado na fechadura.",
    7: "{SE:1,25}Está trancada.{BTN}{PAGE}{GRN}O emblema de uma armadura\n{/C}está gravado na fechadura.",
    8: "{SE:1,25}Está trancada.{BTN}{PAGE}{GRN}O emblema de um elmo\n{/C}está gravado na fechadura.",
    9: "{SE:1,25}Está trancada.\nA placa na porta diz “001”.",
    10: "{SE:1,25}Está trancada.\nA placa na porta diz “003”.",
    11: "{SE:1,25}Está trancada.{BTN}{PAGE}Um símbolo de energia está\ngravado na fechadura.",
    12: "{SE:1,25}A porta de saída do\nlaboratório está trancada.",
    13: "{SE:1,25}A porta do armário está\ntrancada.",
    14: "{SE:1,25}Está trancada.{BTN}{PAGE}O emblema da família Spencer\nestá gravado na maçaneta.",
    15: "{SE:1,25}Está trancada.{BTN}{PAGE}Na porta está escrito\n“Sala de Energia”.",
    16: "{SE:1,25}Está trancada.{BTN}{PAGE}A placa na porta diz\n“GALERIA”.",
    17: "{SE:1,25}Está trancada pelo outro\nlado.",
    18: "Está trancada.",
    19: "{SE:1,25}A placa diz:{BTN}{PAGE}“NÃO ABRIR EXCETO EM\n{X:70}EMERGÊNCIA MÁXIMA”",
    # Key Usage Messages (020..045)
    20: "Você usou a {GRN}Gazua{/C}.{SE:1,29}",
    21: "Você usou a {GRN}Chave Antiga{/C}.{SE:1,29}",
    22: "Você usou a\n{GRN}Chave da Espada{/C}.{SE:1,29}",
    23: "Você usou a\n{GRN}Chave do Escudo{/C}.{SE:1,29}",
    24: "Você usou a\n{GRN}Chave da Armadura{/C}.{SE:1,29}",
    25: "Você usou a {GRN}Chave do Elmo{/C}.{SE:1,29}",
    26: "Você usou a\n{GRN}Chave do Quarto 001{/C}.{SE:1,29}",
    27: "Você usou a\n{GRN}Chave do Quarto 003{/C}.{SE:1,29}",
    28: "Você usou a\n{GRN}Chave da Energia{/C}.{SE:1,29}",
    29: "Você usou a {GRN}Chave-Mestra{/C}.{SE:1,29}",
    30: "Você usou a\n{GRN}Chave do Armário{/C}.{SE:1,29}",
    31: "Você usou a\n{GRN}Chave do Emblema{/C}.{SE:1,29}",
    32: "Você usou a\n{GRN}Chave do Controle{/C}.{SE:1,29}",
    33: "Você usou a\n{GRN}Chave da Mansão{/C}.{SE:1,29}",
    34: "Você usou a\n{GRN}Chave da Residência{/C}.{SE:1,29}",
    35: "Você usou a\n{GRN}Chave do Laboratório{/C}.{SE:1,29}",
    36: "Você usou a\n{GRN}Chave da Galeria{/C}.{SE:1,29}",
    37: "Você destrancou a porta.{SE:1,29}",
    38: "Esta chave não tem mais\nutilidade.{BTN}{PAGE}  Descartar?\n{YESNO}",
    39: "Talvez dê para destrancar\ncom uma {GRN}Chave Antiga{/C}.{BTN}{PAGE}Usar a {GRN}Chave Antiga{/C}?\n{YESNO}",
    40: "A tranca foi liberada.",
    41: "Há ervas azuis crescendo\naqui.{BTN}{PAGE}Usar?\n{YESNO}",
    42: "A gaveta da escrivaninha\nestá trancada.",
    43: "Usar a {GRN}Chave Antiga{/C}? {YESNO}",
    44: "Usar a {GRN}Gazua{/C}? {YESNO}",
    45: "Você usou a {GRN}Chave Antiga{/C}.",
    46: "Preciso me apressar!",
    47: "Preciso ajudar o Chris.",
    48: "{X:300}{CHOICE}Sim {CHOICE}Não{BTN}",
    49: "Não é hora para isso!",
    # Memory Card & Save System (050..091)
    50: "{OP2:0}{OP1A:0}{PAGE}{OP17}",
    51: "{OP2:0}Slot A",
    52: "{OP2:0}Slot B",
    53: "{OP2:0}SALVO COM SUCESSO",
    54: "{OP2:0}CARREGAMENTO CONCLUÍDO",
    55: "{OP2:0}\nFALHA AO SALVAR",
    56: "{OP2:0}\nFALHA AO CARREGAR{BTN}",
    57: "{OP2:0}FORMATAÇÃO CONCLUÍDA",
    58: "{OP2:0}O Memory Card no Slot\ncontém dados corrompidos e{BTN}{PAGE}precisa ser formatado.{BTN}{PAGE}Deseja formatar?{W:1}\n{YESNO}",
    59: "{OP2:0}Falha ao formatar.{BTN}",
    60: "",
    61: "",
    62: "{OP2:0}O acesso foi cancelado.{BTN}",
    63: "{OP2:0}O Memory Card no Slot não\npode ser usado neste jogo.{BTN}",
    64: "{OP2:0}\nNão há nenhum Memory Card\ninserido.{BTN}{PAGE}Para salvar este jogo, são\nnecessários 8 blocos livres.{BTN}",
    65: "{OP2:0}Acessando. Não toque no\nMemory Card nem no botão POWER.",
    66: "{OP2:0}\nNão há espaço livre suficiente\nno Memory Card.{BTN}{PAGE}Para salvar este jogo, são\nnecessários 8 blocos livres.{BTN}",
    67: "{OP2:0}Como o limite de arquivos\nserá excedido, não é possível{BTN}{PAGE}criar novos arquivos.{BTN}",
    68: "",
    69: "{OP2:0}{CENTER}Memory Card",
    70: "{OP2:0}SEM DADOS",
    71: "{OP18:0}C{SE:0,20}h{SE:0,20}r{SE:0,20}i{SE:0,20}s{SE:0,20}{X:184}/{SE:0,20}{OP18:18}",
    72: "{OP18:0}J{SE:0,20}i{SE:0,20}l{SE:0,20}l{SE:0,20}{X:184}/{SE:0,20}{OP18:18}",
    73: tw_loc("Mans. Enferm."),
    74: tw_loc("Mans. Jantar"),
    75: tw_loc("Mans. Esc. L."),
    76: tw_loc("Área de Minas"),
    77: tw_loc("Cabana"),
    78: tw_loc("Pátio S2", include_op18=False),
    79: tw_loc("Escadaria"),
    80: tw_loc("Resid. Depós."),
    81: tw_loc("Quarto 003"),
    82: tw_loc("Entrada Lab."),
    83: tw_loc("Sala do Lab."),
    84: "{OP18:0}/{SE:0,20} {SE:0,21}F{SE:0,20}I{SE:0,20}M{SE:0,20} {SE:0,21}/{SE:0,20}",
    85: "1{SE:0,20}.{SE:0,20}",
    86: "2{SE:0,20}.{SE:0,20}",
    87: "3{SE:0,20}.{SE:0,20}",
    88: "4{SE:0,20}.{SE:0,20}",
    89: "5{SE:0,20}.{SE:0,20}",
    90: "{OP2:0}Não Salvar",
    91: "{OP2:0}Não Carregar",
    # Herbs & Typewriters in Rooms (092..100)
    92: "Você neutralizou o veneno\nem seu corpo.",
    93: "Há ervas azuis crescendo\naqui.{BTN}{PAGE}Você não precisa usá-las\nagora.",
    94: "Há ervas verdes crescendo\naqui.{BTN}{PAGE}Mas só há o suficiente para\nalguns usos.{BTN}{PAGE}Usar?\n{YESNO}",
    95: "Há ervas verdes crescendo\naqui.{BTN}{PAGE}Só resta o suficiente para\nmais um uso.{BTN}{PAGE}Usar?\n{YESNO}",
    96: "Você tratou seus ferimentos.",
    97: "Há ervas verdes crescendo\naqui.{BTN}{PAGE}Você não precisa usá-las\nagora.",
    98: "Você não precisa mais tratar\nseus ferimentos.",
    99: "É uma máquina de escrever\nantiga. Permite salvar.{BTN}{PAGE}Usar uma {GRN}Fita de Tinta{/C}?\n{YESNO}",
    100: "É uma máquina de escrever\nantiga.{BTN}{PAGE}Se eu tivesse uma {GRN}Fita de\nTinta{/C}, poderia salvar.",
    # Options & Disc Errors (101..117)
    101: "{OP2:0}Ajustar o brilho da tela.",
    102: "{OP2:0}Alterar configuração do controle.",
    103: "{OP2:0}Ajustar volume de música e efeitos.",
    104: "{OP2:0}Sair do jogo e voltar à tela\nde título.",
    105: "{OP2:0}Voltar ao jogo.",
    106: "{OP2:0}Restaurar as configurações\npadrão?\n{CENTER}{OP15}{CHOICE}Sim  {CHOICE}Não{BTN}",
    107: "{OP2:0}Sair do jogo e voltar à tela\nde título?\n{CENTER}{OP15}{CHOICE}Sim  {CHOICE}Não{BTN}",
    108: "{OP2:0}Ocorreu um erro.\nDesligue o console e consulte\no manual de instruções do\nNintendo GameCube™ para\nmais informações.",
    109: "{OP2:0}Insira o Disco 1 de\nResident Evil.",
    110: "{OP2:0}Feche a tampa do disco.",
    111: "{OP2:0}Este não é o disco de\nResident Evil.\nInsira o disco de jogo\nResident Evil.",
    112: "{OP2:0}Feche a tampa do disco.",
    113: "{OP2:0}Não foi possível ler o disco.\nConsulte o manual de\ninstruções do Nintendo\nGameCube™ para mais\ninformações.",
    114: "{OP2:0}Não existem dados salvos de\nResident Evil.{BTN}",
    115: "{BTN}",
    116: "{OP2:0}",
    117: "{OP2:3}",
    # Map Pickup Names & Prompts (118..129) — Proper uppercase accents & unified floor names!
    118: "MANSÃO 1º ANDAR",
    119: "MANSÃO 1º ANDAR",
    120: "MANSÃO 2º ANDAR",
    121: "MANSÃO S1",
    122: "PÁTIO",
    123: "PÁTIO S1",
    124: "PÁTIO S2",
    125: "RESIDÊNCIA",
    126: "AQUÁRIO",
    127: "LABORATÓRIO",
    128: "Há um {GRN}Mapa:\n{VAR:ffff}{/C}.{BTN}{PAGE}Pegar?  {YESNO}",
    129: "Você obteve o {GRN}Mapa:\n{VAR:ffff}{/C}.",
    # Difficulty / Survival Horror Flavour Prompts (130..137)
    130: "{OP2:0}Entre no survival horror.",
    131: "{OP2:0}Entre no survival horror.",
    132: "{OP2:0}O medo não pode matar você.\nMas…",
    133: "{OP2:0}Enfrente seus medos e sobreviva.",
    134: "{OP2:0}Na escuridão habitam seus\nmedos.",
    135: "{OP2:0}\nBoa sorte!",
    136: "{OP2:0}Sobrescrever?\n{YESNO}",
    137: "{OP2:0}Voltar à tela de título sem\nsalvar. Confirmar?{YESNO}",
    # Kerosene / Fuel Canteen (138..150) — Unified to "cantil"!
    138: "Ainda resta bastante\nquerosene.{BTN}{PAGE}Encher seu cantil?\n{YESNO}",
    139: "Ainda resta cerca de metade\ndo querosene.{BTN}{PAGE}Encher seu cantil?\n{YESNO}",
    140: "Resta apenas um pouco de\nquerosene.{BTN}{PAGE}Encher seu cantil?\n{YESNO}",
    141: "Não resta uma única gota de\nquerosene.",
    142: "Ainda resta bastante\nquerosene.",
    143: "Ainda resta cerca de metade\ndo querosene.",
    144: "Resta apenas um pouco de\nquerosene.",
    145: "Não resta uma única gota de\nquerosene.",
    146: "Ainda resta bastante\nquerosene.{BTN}{PAGE}Mas seu cantil já está\ncheio.",
    147: "Ainda resta cerca de metade\ndo querosene.{BTN}{PAGE}Mas seu cantil já está\ncheio.",
    148: "Resta apenas um pouco de\nquerosene.{BTN}{PAGE}Mas seu cantil já está\ncheio.",
    149: "Não resta uma única gota de\nquerosene.",
    150: "Você encheu seu cantil com\nquerosene.",
    # Opening & Ending FMV Subtitles (151..180, plus continuations 213..218)
    151: "{OP2:0}Julho de 1998, Floresta de Raccoon",
    152: "{OP2:0}A Equipe Alpha sobrevoa a zona\nflorestal {IF:7,13}{BR2:ffff,d5}{W:14}",
    153: "{OP2:0}em busca do helicóptero de\nnossos colegas, {IF:7,13}{BR2:ffff,d6}{W:18}",
    154: "{OP2:0}Assassinatos bizarros ocorreram\nrecentemente em {IF:7,13}{BR2:ffff,d7}{W:13}",
    155: "{OP2:0}Há relatos chocantes de famílias\ninteiras {IF:7,13}{BR2:ffff,d8}{W:14}",
    156: "{OP2:0}A Equipe Bravo foi enviada\npara investigar…",
    157: "{OP2:0}…mas perdemos todo o\ncontato.",
    158: "{OP2:0}Olhe, Chris!",
    159: "{OP2:0}O helicóptero da Equipe Bravo\nestava caído.",
    160: "{OP2:0}Só restava o corpo de\nKevin lá dentro.",
    161: "{OP2:0}Continuamos as buscas pelos\noutros {IF:7,13}{BR2:ffff,da}{W:10}",
    162: "{OP2:0}E então, tudo se transformou\nem um pesadelo.",
    163: "{OP2:0}Ei, Brad!",
    164: "{OP2:0}Aonde ele vai?!",
    165: "{OP2:0}Chris, por aqui!",
    166: "{OP2:0}Droga!",
    167: "{OP2:0}Corram para aquela mansão!",
    168: "{OP2:0}Cansada?",
    169: "{OP2:0}Chris, me desculpe por…",
    170: "{OP2:0}Rebecca, você deu o seu\nmelhor.",
    171: "{OP2:0}Esse caso todo foi uma\nloucura.",
    172: "{OP2:0}É verdade.",
    173: "{OP2:0}Sua esposa?",
    174: "{OP2:0}Sim… minha esposa e filhas…",
    175: "{OP2:0}Elas estão esperando por mim.",
    176: "{OP2:0}A mais velha…",
    177: "{OP2:0}…Me desculpe, não quis…",
    178: "{OP2:0}Tudo bem.",
    179: "{OP2:0}Ele sobreviveu.",
    180: "{OP2:0}Eu sei.",
    # Boot / Save Memory Card Screens (181..212) — Restored {X:35}, {YESNO}, masculine "O Memory Card"!
    181: "{OP2:0}Não há espaço suficiente no\nMemory Card do Slot A.\nPara salvar, são necessários\n1 arquivo e 8 blocos livres.\nPara gerenciar os dados, use\na tela do Memory Card.\n{X:35}{CHOICE}Tentar de novo\n{X:35}{CHOICE}Continuar sem salvar{BTN}",
    182: "{OP2:0}Não há espaço suficiente no\nMemory Card do Slot B.\nPara salvar, são necessários\n1 arquivo e 8 blocos livres.\nPara gerenciar os dados, use\na tela do Memory Card.\n{X:35}{CHOICE}Tentar de novo\n{X:35}{CHOICE}Continuar sem salvar{BTN}",
    183: "{OP2:0}Como o limite de arquivos no\nMemory Card do Slot A será\nexcedido, não é possível criar\nnovos arquivos.\nPara gerenciar os dados, use\na tela do Memory Card.\n{X:35}{CHOICE}Tentar de novo\n{X:35}{CHOICE}Continuar sem salvar{BTN}",
    184: "{OP2:0}Como o limite de arquivos no\nMemory Card do Slot B será\nexcedido, não é possível criar\nnovos arquivos.\nPara gerenciar os dados, use\na tela do Memory Card.\n{X:35}{CHOICE}Tentar de novo\n{X:35}{CHOICE}Continuar sem salvar{BTN}",
    185: "{OP2:0}Nenhum Memory Card inserido.\n{X:35}{CHOICE}Tentar de novo\n{X:35}{CHOICE}Continuar sem salvar{BTN}",
    186: "{OP2:0}Há outro dispositivo no Slot.\nInsira um Memory Card.{BTN}",
    187: "{OP2:0}O Memory Card do Slot A está\ndanificado e não pode ser usado.{BTN}",
    188: "{OP2:0}O Memory Card do Slot B está\ndanificado e não pode ser usado.{BTN}",
    189: "{OP2:0}O Memory Card do Slot A está\ndanificado e não pode ser usado.{BTN}",
    190: "{OP2:0}O Memory Card do Slot B está\ndanificado e não pode ser usado.{BTN}",
    191: "{OP2:0}O Memory Card do Slot A não é\ncompatível com este jogo.{BTN}",
    192: "{OP2:0}O Memory Card do Slot B não é\ncompatível com este jogo.{BTN}",
    193: "{OP2:0}O dispositivo no Slot A não\npode ser usado.{BTN}",
    194: "{OP2:0}O dispositivo no Slot B não\npode ser usado.{BTN}",
    195: "{OP2:0}\nNão há nada no Slot A.{BTN}",
    196: "{OP2:0}\nNão há nada no Slot B.{BTN}",
    197: "{OP2:0}O Memory Card do Slot A\ncontém dados corrompidos e\nprecisa ser formatado.{BTN}{PAGE}Deseja formatar?{W:1}\n{YESNO}",
    198: "{OP2:0}O Memory Card do Slot B\ncontém dados corrompidos e\nprecisa ser formatado.{BTN}{PAGE}Deseja formatar?{W:1}\n{YESNO}",
    199: "{OP2:0}O Memory Card do Slot A\nfoi formatado.{BTN}",
    200: "{OP2:0}O Memory Card do Slot B\nfoi formatado.{BTN}",
    201: "{OP2:0}Os dados salvos 1 estão\ncorrompidos.{BTN}{PAGE}Deseja excluí-los?\n{YESNO}",
    202: "{OP2:0}Os dados salvos 2 estão\ncorrompidos.{BTN}{PAGE}Deseja excluí-los?\n{YESNO}",
    203: "{OP2:0}Os dados salvos 3 estão\ncorrompidos.{BTN}{PAGE}Deseja excluí-los?\n{YESNO}",
    204: "{OP2:0}Os dados salvos 4 estão\ncorrompidos.{BTN}{PAGE}Deseja excluí-los?\n{YESNO}",
    205: "{OP2:0}Os dados salvos 5 estão\ncorrompidos.{BTN}{PAGE}Deseja excluí-los?\n{YESNO}",
    206: "{OP2:0}Dados salvos excluídos.{BTN}",
    207: "{OP2:0}Falha ao carregar.\nOs dados salvos estão\ncorrompidos.{BTN}",
    208: "{OP2:0}{CENTER}Licenciado pela Nintendo",
    209: "{OP2:0}O Memory Card do Slot A não é\ncompatível com este jogo.\n{X:35}{CHOICE}Tentar de novo\n{X:35}{CHOICE}Continuar sem salvar{BTN}",
    210: "{OP2:0}O Memory Card do Slot B não é\ncompatível com este jogo.\n{X:35}{CHOICE}Tentar de novo\n{X:35}{CHOICE}Continuar sem salvar{BTN}",
    211: "{OP2:0}O Memory Card do Slot A está\ndanificado e não pode ser usado.\n{X:35}{CHOICE}Tentar de novo\n{X:35}{CHOICE}Continuar sem salvar{BTN}",
    212: "{OP2:0}O Memory Card do Slot B está\ndanificado e não pode ser usado.\n{X:35}{CHOICE}Tentar de novo\n{X:35}{CHOICE}Continuar sem salvar{BTN}",
    # Opening FMV Subtitle Continuations (213..218)
    213: "{W:66}{PAGE}a noroeste de Raccoon City,",
    214: "{W:89}{PAGE}a Equipe Bravo, que desapareceu\ndurante a missão.",
    215: "{W:62}{PAGE}Raccoon City.",
    216: "{W:66}{PAGE}atacadas por um grupo de\ncerca de dez pessoas. {IF:7,13}{BR2:ffff,d9}{W:14}",
    217: "{W:66}{PAGE}As vítimas aparentemente\nforam devoradas.",
    218: "{W:50}{PAGE}membros da equipe.",
}

# PAL 50Hz/60Hz FMV subtitle fall-through ordering: in 60Hz ({IF:7,13} true),
# entries 152..155, 216, 161 wait extra frames and fall through into 213..218!
PAL_FMV_ORDER = [
    151,
    152, 213,
    153, 214,
    154, 215,
    155, 216, 217,
    156, 157, 158, 159, 160,
    161, 218,
] + list(range(162, 213))
PAL_FMV_PHYS_RANK = {eid: 151 + idx for idx, eid in enumerate(PAL_FMV_ORDER)}
PAL_FMV_UNTERMINATED = {152, 153, 154, 155, 161, 216}


def main() -> None:
    REVISED_DIR.mkdir(parents=True, exist_ok=True)
    data = json.loads((EXTRACTED_DIR / "core.json").read_text(encoding="utf-8"))
    assert len(REVISED_CORE) == len(data["entries"]) == 219

    for e in data["entries"]:
        eid = e["id"]
        if eid in PAL_FMV_PHYS_RANK:
            e["phys_rank"] = PAL_FMV_PHYS_RANK[eid]
            e["terminated"] = eid not in PAL_FMV_UNTERMINATED
        e["text_pt"] = REVISED_CORE[eid]
        # Validate encoding immediately
        encode_words(e["text_pt"], has_lead_zero=e["lead_zero"], terminated=e["terminated"])

    blob = build_text_table(int(data["magic"], 16), data["entries"], text_field="text_pt", align=32)
    (REVISED_DIR / "core.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved revised/core.json! Built table size: {len(blob)} bytes (219 entries verified).")


if __name__ == "__main__":
    main()
