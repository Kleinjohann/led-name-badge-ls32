from array import array
from unittest import TestCase

from lednamebadge import HeatOverlay as testee


def block(cols, height=11):
    """A completely lit bitmap"""
    return array('B', [255] * (cols * height)), cols


def frames_of(animation, height=11):
    buf, cols = animation
    size = testee.FRAME_COLS * height
    return [testee._to_rows(buf[i:i + size], testee.FRAME_COLS, height) for i in range(0, len(buf), size)]


class Test(TestCase):
    def test_size(self):
        for height in (11, 12):
            for cols in (0, 1, 10, 40):
                (buf, length), = testee.animate([block(cols, height)], [0], height)
                self.assertEqual(len(buf), length * height)
                self.assertEqual(0, length % testee.FRAME_COLS)
                self.assertLessEqual(len(buf) + 64, 8192)

    def test_multiple_texts_share_memory(self):
        animations = testee.animate([block(10), block(3), block(2)], [0, 1, 4])
        self.assertEqual(3, len(animations))
        self.assertLessEqual(sum(len(a[0]) for a in animations) + 64, 8192)

    def test_density(self):
        for density in (2, 4, 10):
            frames = frames_of(testee.animate([block(0)], [0], density=density)[0])
            lit = sum(sum(row) for frame in frames for row in frame)
            self.assertAlmostEqual(density, 100.0 * lit / (len(frames) * 11 * 48), delta=0.5)

    def test_text_moves(self):
        # With nearly no heat, the position of the lit block is that of the text.
        for mode, expected in ((0, [48 - 10, 48 - 20]), (1, [10 - 8, 20 - 8])):
            frames = frames_of(testee.animate([block(1)], [mode], density=0.01)[0])
            for frame, left in zip((frames[10], frames[20]), expected):
                majority = [x for x in range(48) if sum(row[x] for row in frame) > 5]
                self.assertEqual(list(range(left, left + 8)), majority)

    def test_still_text_is_centered(self):
        for display_width, left in ((44, 14), (48, 16)):
            for frame in frames_of(testee.animate([block(2)], [4], 11, display_width, 0.01)[0]):
                majority = [x for x in range(48) if sum(row[x] for row in frame) > 5]
                self.assertEqual(list(range(left, left + 16)), majority)

    def test_heat_rises(self):
        import random
        heat = [set() for _ in range(60)]
        testee._add_wisp(heat, 20, 50, 11, random.Random(1))  # also wraps around the end
        heads = [min(y for _, y in heat[(50 + age) % 60]) for age in range(12)]
        self.assertEqual(sorted(heads, reverse=True), heads)
        self.assertEqual(10, heads[0])
        self.assertLess(heads[-1], 7)

    def test_reproducible(self):
        self.assertEqual(testee.animate([block(3)], [0]), testee.animate([block(3)], [0]))
        self.assertNotEqual(testee.animate([block(3)], [0]), testee.animate([block(3)], [0], seed=2))

    def test_errors(self):
        for args in (([block(3)], [2]), ([block(100)], [0]), ([block(6)], [4]), ([block(3)] * 3, [4]),
                     ([block(3)], [0], 11, 44, 0), ([block(3)], [0], 11, 44, 21)):
            with self.assertRaises(ValueError):
                testee.animate(*args)
