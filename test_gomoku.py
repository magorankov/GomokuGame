import unittest

from gomoku import Desk, find_win_start


class WinLineTest(unittest.TestCase):
    def test_logic_1(self):
        cases = [
            (4, " X·XXXX·X", True),
            (5, " X·XXXX·X", False),
            (5, "·XOOOOOX·", True),
            (5, "····OOOOXXXXX", True),
            (3, "XXX", True),
            (3, "XOXOX", False),
            (4, "OOOO·XXXX", True),
            (5, "·········", False),
            (3, "··OO·OO··", False),
            (4, "X·O·OOOO·X", True),
        ]
        for win_len, line, expected in cases:
            with self.subTest(win_len=win_len, line=line):
                self.assertEqual(find_win_start(win_len, line) is not None, expected)

    def test_logic_2(self):
        cases = [
            ([("a1", "X"), ("b1", "X")], "c1", "X", True),
            ([("a3", "O"), ("a2", "O")], "a1", "O", True),
            ([("a1", "X"), ("c3", "X")], "a2", "O", False),
            ([("a3", "X"), ("c1", "X")], "b1", "O", False),
            ([("c3", "O"), ("c2", "O")], "c1", "O", True),
        ]
        for setup_moves, coord, stone, expected in cases:
            with self.subTest(coord=coord, stone=stone):
                desk = Desk(3, 3)
                for c, s in setup_moves:
                    desk.move(c, s)
                desk.messages.clear()
                desk.move(coord, stone)
                self.assertEqual(any(m.startswith("Победа") for m in desk.messages), expected)


if __name__ == "__main__":
    unittest.main()
