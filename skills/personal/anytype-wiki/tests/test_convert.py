import unittest

from anytype_wiki.convert import BatchMigrator


class FakeCollectionClient:
    def __init__(self, cap=25):
        self.cap = cap
        self.items = []
        self.add_calls = 0

    def add_items(self, space, coll_id, ids):
        self.add_calls += 1
        for oid in ids[:self.cap]:
            if oid not in self.items:
                self.items.append(oid)

    def collection_items(self, space, coll_id):
        return [{"id": oid} for oid in self.items]


class AddToCollectionCheckedTest(unittest.TestCase):
    def test_backfills_when_server_applies_25_at_a_time(self):
        c = FakeCollectionClient(cap=25)
        m = BatchMigrator(c, "s", delay=0)
        ids = [f"o{i}" for i in range(60)]
        self.assertEqual(m.add_to_collection_checked("coll", ids), 60)
        self.assertEqual(c.add_calls, 3)
        self.assertEqual(len(c.items), 60)

    def test_backfills_when_server_applies_50_at_a_time(self):
        c = FakeCollectionClient(cap=50)
        m = BatchMigrator(c, "s", delay=0)
        self.assertEqual(m.add_to_collection_checked("coll", [f"o{i}" for i in range(60)]), 60)
        self.assertEqual(c.add_calls, 2)

    def test_existing_members_are_not_readded(self):
        c = FakeCollectionClient(cap=50)
        c.items = [f"o{i}" for i in range(10)]
        m = BatchMigrator(c, "s", delay=0)
        self.assertEqual(m.add_to_collection_checked("coll", [f"o{i}" for i in range(60)]), 60)
        self.assertEqual(len(c.items), 60)

    def test_second_call_is_idempotent(self):
        c = FakeCollectionClient(cap=25)
        m = BatchMigrator(c, "s", delay=0)
        ids = [f"o{i}" for i in range(60)]
        m.add_to_collection_checked("coll", ids)
        calls = c.add_calls
        self.assertEqual(m.add_to_collection_checked("coll", ids), 60)
        self.assertEqual(c.add_calls, calls)


if __name__ == "__main__":
    unittest.main()
