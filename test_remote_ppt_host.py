import unittest

from RemotePPTHost import apply_command


class FakeView:
    def __init__(self, position: int):
        self.CurrentShowPosition = position

    def Next(self):
        self.CurrentShowPosition += 1

    def Previous(self):
        self.CurrentShowPosition -= 1

    def GotoSlide(self, position: int):
        self.CurrentShowPosition = position


class ApplyCommandTests(unittest.TestCase):
    def test_next_and_previous_change_slides(self):
        view = FakeView(1)
        self.assertEqual(apply_command(view, 3, "next"), 2)
        self.assertEqual(apply_command(view, 3, "previous"), 1)

    def test_navigation_stays_within_first_and_last_slide(self):
        first = FakeView(1)
        last = FakeView(3)
        self.assertEqual(apply_command(first, 3, "previous"), 1)
        self.assertEqual(apply_command(last, 3, "next"), 3)

    def test_first_and_last_commands_jump_to_edges(self):
        view = FakeView(2)
        self.assertEqual(apply_command(view, 3, "first"), 1)
        self.assertEqual(apply_command(view, 3, "last"), 3)

    def test_unknown_commands_are_rejected(self):
        with self.assertRaises(ValueError):
            apply_command(FakeView(1), 3, "run-command")


if __name__ == "__main__":
    unittest.main()
