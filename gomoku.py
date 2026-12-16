import base64
import json
import string
from functools import cache
from pathlib import Path
from typing import NamedTuple

EMPTY = chr(183)
STONE_X = "X"
STONE_O = "O"
STONES = (STONE_X, STONE_O)
LETTERS = string.ascii_uppercase
MIN_SIZE = 3
MAX_SIZE = 25
DEFAULT_SIZE = 15
MIN_WIN = 3
MAX_WIN = 5
DEFAULT_WIN = 5
SAVE_DIR = Path(".")
AUTOSAVE_PATH = SAVE_DIR / "_autosave.json"
DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))
HELP = f"""Доступные команды:
q        - завершить игру
sq       - сохранить игру в авто-сохранение и выйти
?        - показать эту справку
=        - начать новую игру
-        - отменить последний ход
-N       - отменить N последних ходов
b2       - поставить очередной камень в ячейку B2
c3 {STONE_X.lower()}     - поставить камень {STONE_X} в ячейку C3
s имя    - сохранить игру
l имя    - загрузить игру
l        - показать список сохранений"""


class Move(NamedTuple):
    row: int
    col: int
    stone: str


@cache
def find_win_start(win_len, line):
    for start in range(len(line) - win_len + 1):
        window = line[start:start + win_len]
        if window[0] in STONES and window == window[0] * win_len:
            return start
    return None


def save_path(name):
    return SAVE_DIR / f"{base64.b32encode(name.encode('utf-8')).decode('ascii')}.json"


def size_arg(text):
    value = int(text)
    if value not in range(MIN_SIZE, MAX_SIZE + 1, 2):
        raise ValueError
    return value


def win_arg(text):
    value = int(text)
    if value not in range(MIN_WIN, MAX_WIN + 1):
        raise ValueError
    return value


class Desk:
    def __init__(self, size=DEFAULT_SIZE, win_len=DEFAULT_WIN, history=None):
        self.size = size
        self.win_len = win_len
        self.messages = []
        self.start(history)

    def save(self, path):
        data = {"size": self.size, "win_len": self.win_len, "history": self.history}
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    @staticmethod
    def load(path):
        if not path.exists():
            raise ValueError("Файл сохранения не найден")
        data = json.loads(path.read_text(encoding="utf-8"))
        return Desk(data["size"], data["win_len"], [Move(*move) for move in data["history"]])

    @staticmethod
    def restore():
        if not AUTOSAVE_PATH.exists():
            return None
        try:
            return Desk.load(AUTOSAVE_PATH)
        except Exception as err:
            print(f"Ошибка: {err}")
            return None

    @staticmethod
    def list_saves():
        lines = []
        for path in SAVE_DIR.glob("*.json"):
            try:
                name = base64.b32decode(path.stem).decode("utf-8")
                data = json.loads(path.read_text(encoding="utf-8"))
                lines.append(
                    f"  {name}: поле {data['size']}x{data['size']}, победа {data['win_len']}, ходов {len(data['history'])}"
                )
            except Exception:
                continue
        return sorted(lines)

    def to_coords(self, text):
        text = text.strip().upper()
        if len(text) < 2 or text[0] not in LETTERS[:self.size] or not text[1:].isdigit():
            raise ValueError("Некорректные координаты")
        row = self.size - int(text[1:])
        if not 0 <= row < self.size:
            raise ValueError("Координаты вне поля")
        return row, LETTERS.index(text[0])

    def from_coords(self, row, col):
        return f"{LETTERS[col]}{self.size - row}"

    def show(self):
        header = "    " + " ".join(LETTERS[:self.size])
        rows = [f"{self.size - r:>2}  {' '.join(cells)}  {self.size - r}" for r, cells in enumerate(self.board)]
        footer = f"  Поле {self.size}x{self.size}, победа {self.win_len}, ходов {len(self.history)}"
        print(header, *rows, header, footer, *self.messages, sep="\n")
        self.messages.clear()

    def start(self, history=None):
        self.board = [[EMPTY] * self.size for _ in range(self.size)]
        self.history = []
        mid = self.size // 2
        for m in history or [Move(mid, mid, STONE_X)]:
            self.board[m.row][m.col] = m.stone
            self.history.append(m)

    def undo(self, count=1):
        if count < 1:
            raise ValueError("Количество отмен должно быть положительным")
        keep = max(len(self.history) - count, 1)
        for m in self.history[keep:]:
            self.board[m.row][m.col] = EMPTY
        del self.history[keep:]

    def is_full(self):
        return len(self.history) == self.size ** 2

    def move(self, coord, stone=None):
        if self.is_full():
            raise ValueError("Поле заполнено, ходов больше нет")
        row, col = self.to_coords(coord)
        if self.board[row][col] != EMPTY:
            raise ValueError("Ячейка уже занята")
        if stone is None:
            stone = STONE_O if self.history[-1].stone == STONE_X else STONE_X
        stone = stone.upper()
        if stone not in STONES:
            raise ValueError("Допустимы только камни X и O")
        self.board[row][col] = stone
        self.history.append(Move(row, col, stone))
        win = self.find_win_line()
        if win:
            self.messages.append("Победа: " + " ".join(self.from_coords(m.row, m.col) for m in win))
        elif self.is_full():
            self.messages.append("Ничья")

    def find_win_line(self):
        last = self.history[-1]
        for dr, dc in DIRECTIONS:
            ray = [(last.row + dr * k, last.col + dc * k) for k in range(-(self.win_len - 1), self.win_len)]
            cells = [Move(r, c, self.board[r][c]) for r, c in ray if 0 <= r < self.size and 0 <= c < self.size]
            start = find_win_start(self.win_len, "".join(m.stone for m in cells))
            if start is not None:
                return cells[start:start + self.win_len]
        return []


def execute(desk, parts):
    match parts:
        case ["q"]:
            return None
        case ["sq"]:
            desk.save(AUTOSAVE_PATH)
            return None
        case ["?"]:
            print(HELP)
        case ["="]:
            desk.start()
        case ["-"]:
            desk.undo()
        case [cmd] if cmd.startswith("-") and cmd[1:].isdigit():
            desk.undo(int(cmd[1:]))
        case ["s", name]:
            desk.save(save_path(name))
        case ["l"]:
            saves = Desk.list_saves()
            print("\n".join(["Сохранения:", *saves]) if saves else "Сохранений нет")
        case ["l", name]:
            desk = Desk.load(save_path(name))
        case [coord, *stone] if len(stone) < 2:
            desk.move(coord, *stone)
        case _:
            raise ValueError("Неизвестная команда")
    return desk


def main(size=DEFAULT_SIZE, win_len=DEFAULT_WIN, use_autosave=False):
    desk = (Desk.restore() if use_autosave else None) or Desk(size, win_len)
    AUTOSAVE_PATH.unlink(missing_ok=True)
    while True:
        try:
            desk.show()
            last = desk.history[-1]
            parts = input(f"[{desk.from_coords(last.row, last.col)} {last.stone}] > ").split()
            if not parts:
                continue
            desk = execute(desk, [parts[0].lower(), *parts[1:]])
            if desk is None:
                break
        except EOFError:
            break
        except Exception as err:
            print(f"Ошибка: {err}")


if __name__ == "__main__":
    import argparse
    import sys

    parser = argparse.ArgumentParser()
    parser.add_argument("-s", type=size_arg, default=DEFAULT_SIZE,
                        help=f"размер поля: нечётное от {MIN_SIZE} до {MAX_SIZE}, по умолчанию {DEFAULT_SIZE}")
    parser.add_argument("-w", type=win_arg, default=DEFAULT_WIN,
                        help=f"длина победной цепочки: от {MIN_WIN} до {MAX_WIN}, по умолчанию {DEFAULT_WIN}")
    args = parser.parse_args()
    if args.w > args.s:
        parser.error("длина цепочки не может превышать размер поля")
    main(args.s, args.w, use_autosave=len(sys.argv) == 1)
