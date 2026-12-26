# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
_re_alternation() writes the continuations that a group of number words share
once (issue #461). It must match what the plain longest-first pattern from
_re_trie() does, including which length of match it prefers.
"""

import itertools
import random
import re
import unittest

import parsedatetime as pdt
from parsedatetime import _re_alternation, _re_trie, _shared_tails

LOCALES = ("en_US", "en_AU", "en_GB", "de_DE", "es", "fr_FR", "nl_NL", "pt_BR", "ru_RU")


def preference(pattern, text):
    """All match lengths at the start of text, the most preferred first."""
    found = []
    while True:
        skip = "".join("(?!.{%d}$)" % (len(text) - n) for n in found)
        m = re.match(r"(?s)(?:%s)%s(.*)$" % (pattern, skip), text)
        if not m:
            return found
        found.append(len(text) - len(m.group(1)))


class test(unittest.TestCase):
    def assertSameAsPlain(self, words, texts):
        words = sorted(set(words))
        factored, plain = _re_alternation(words), _re_trie(words)
        for text in texts:
            self.assertEqual(
                preference(factored, text), preference(plain, text), (text, words)
            )

    def testEveryLocaleMatchesThePlainPattern(self):
        for name in LOCALES:
            with self.subTest(locale=name):
                words = sorted(set(pdt.Constants(name, usePyICU=False).locale.numbers))
                texts = set()
                for word in words:
                    texts |= {
                        word,
                        word.upper(),
                        word + "x",
                        word + "-one",
                        word + " one two",
                        word + "  one",
                        word[:-1],
                    }
                for a, b in itertools.product(words[:15], words[:15]):
                    texts |= {a + " " + b, a + "-" + b, a + b}
                self.assertSameAsPlain(words, sorted(texts))

    def testSyntheticWordListsMatchThePlainPattern(self):
        rnd = random.Random(1)

        def word():
            return "".join(rnd.choice("abc") for _ in range(rnd.randint(1, 4)))

        factored = fallback = 0
        for _ in range(60):
            heads = {word() for _ in range(rnd.randint(2, 5))}
            tails = {rnd.choice(" -") + word() for _ in range(rnd.randint(3, 7))}
            words = heads | {h + t for h in heads for t in tails}
            for _ in range(rnd.randint(0, 6)):
                words.add(word())
            if rnd.random() < 0.3:
                words.add(rnd.choice(sorted(words)) + "s")
            words = sorted(words)
            shared = _shared_tails(tuple(words))
            if shared:
                heads, tails = shared
                covered = set(heads) | {h + t for h in heads for t in tails}
                rest = [w for w in words if w not in covered]
                if any(w.startswith(h) for w in rest for h in heads):
                    fallback += 1
                else:
                    factored += 1
            pieces = words + [" ", "-", "x"]
            texts = {
                "".join(rnd.choice(pieces) for _ in range(rnd.randint(1, 4)))
                for _ in range(10)
            }
            self.assertSameAsPlain(words, sorted(texts | set(words)))
        self.assertTrue(factored)
        self.assertTrue(fallback)

    def testSharedTailsAreWrittenOncePerFirstLetter(self):
        words = pdt.Constants("en_US", usePyICU=False).locale.numbers
        self.assertLess(
            len(_re_alternation(words)), len(_re_trie(sorted(set(words)))) * 0.85
        )
        self.assertEqual(
            len(_re_alternation(["a"])), len(_re_trie(["a"])), "nothing to share"
        )

    def testWordWithItsOwnPrefixKeepsThePlainPattern(self):
        # "twentyfold" starts with the head "twenty", so it is not factored
        words = ["twenty", "thirty", "twentyfold"] + [
            h + " " + n
            for h in ("twenty", "thirty")
            for n in ("one", "two", "three", "four")
        ]
        self.assertEqual(_re_alternation(words), _re_trie(sorted(words)))

    def testSameWordsGiveTheSamePattern(self):
        words = ["one", "two", "three"]
        self.assertIs(_re_alternation(words), _re_alternation(list(reversed(words))))
