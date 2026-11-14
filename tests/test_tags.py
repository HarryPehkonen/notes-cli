#!/usr/bin/env python3
"""Tests for deliberate tag creation: `notes tags create`.

The command exists so that a tag is never created as a side effect of working
with notes: a tag typed while writing, twice, or typed as `printing 3d` beside an
existing `3d printing`, is how a tag list fills up with near-duplicates. Offline:
Client.request() is the seam and is faked here.
"""

import json
import unittest

import test_client  # noqa: E402
from test_client import FakeClient, run  # noqa: E402

notes = test_client.notes

TAGS = [
    {"id": 6, "name": "c++", "note_count": 13},
    {"id": 7, "name": "3d printing", "note_count": 2},
]


class TagClient(FakeClient):
    """FakeClient whose request() records writes, so a refusal can be proven by
    the absence of a POST rather than by a message."""

    def __init__(self, tags=None):
        super().__init__()
        self.tags = TAGS if tags is None else tags
        self.writes = []

    def get(self, path, params=None):
        if path == "/tags":
            self.calls.append(("GET", path, params))
            return self.tags
        return super().get(path, params)

    def request(self, method, path, params=None, body=None):
        if method == "GET":
            return self.get(path, params)
        self.writes.append((method, path, body))
        return {"id": 21, **(body or {})}


class CreateTagTests(unittest.TestCase):
    def test_creates_a_tag_by_name(self):
        c = TagClient()
        rc, out, _ = run(["tags", "create", "fermenting"], c)
        self.assertEqual(rc, 0)
        self.assertEqual(c.writes, [("POST", "/tags", {"name": "fermenting"})])
        self.assertIn("created tag 'fermenting' (id 21)", out)

    def test_passes_a_colour_through(self):
        c = TagClient()
        run(["tags", "create", "fermenting", "--color", "#abcdef"], c)
        self.assertEqual(c.writes[0][2], {"name": "fermenting", "color": "#abcdef"})

    def test_json_prints_the_created_tag(self):
        c = TagClient()
        rc, out, _ = run(["tags", "create", "fermenting", "--json"], c)
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(out)["name"], "fermenting")

    def test_refuses_a_name_that_already_exists(self):
        c = TagClient()
        with self.assertRaises(notes.NotesError) as ctx:
            run(["tags", "create", "C++"], c)
        self.assertIn("already exists", str(ctx.exception))
        self.assertEqual(c.writes, [], "a refusal must not reach the server")

    def test_refuses_the_same_name_without_spaces(self):
        c = TagClient()
        with self.assertRaises(notes.NotesError) as ctx:
            run(["tags", "create", "3dprinting"], c)
        self.assertIn("3d printing", str(ctx.exception))
        self.assertEqual(c.writes, [])

    def test_refuses_the_same_words_in_another_order(self):
        c = TagClient()
        with self.assertRaises(notes.NotesError) as ctx:
            run(["tags", "create", "printing 3d"], c)
        self.assertIn("another order", str(ctx.exception))
        self.assertEqual(c.writes, [])

    def test_refuses_the_same_characters_in_another_order(self):
        c = TagClient()
        with self.assertRaises(notes.NotesError) as ctx:
            run(["tags", "create", "printing3d"], c)
        self.assertIn("another order", str(ctx.exception))
        self.assertEqual(c.writes, [])

    def test_a_short_anagram_is_not_a_duplicate(self):
        c = TagClient([{"id": 8, "name": "rat", "note_count": 1}])
        rc, _, _ = run(["tags", "create", "art"], c)
        self.assertEqual(rc, 0)
        self.assertEqual(c.writes[0][2], {"name": "art"})

    def test_a_name_is_required(self):
        c = TagClient()
        with self.assertRaises(notes.NotesError) as ctx:
            run(["tags", "create"], c)
        self.assertIn("usage", str(ctx.exception))

    def test_bare_tags_still_lists(self):
        c = TagClient()
        rc, out, _ = run(["tags"], c)
        self.assertEqual(rc, 0)
        self.assertIn("c++", out)
        self.assertEqual(c.writes, [], "listing must not write")


class UnknownTagTests(unittest.TestCase):
    def test_create_points_at_the_deliberate_command(self):
        c = TagClient()
        with self.assertRaises(notes.NotesError) as ctx:
            notes.find_tag_id(c, "nope")
        self.assertIn("notes tags create", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
