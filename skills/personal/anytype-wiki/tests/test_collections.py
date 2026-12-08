import unittest

from anytype_wiki import Client


class PagedClient(Client):
    def __init__(self, total, cap):
        super().__init__({"base_url": "http://example.test", "api_key": "k"})
        self.data = [{"id": f"o{i}"} for i in range(total)]
        self.cap = cap
        self.offsets = []

    def _req(self, method, path, *, params=None, **kwargs):
        offset = params["offset"]
        self.offsets.append(offset)
        page = self.data[offset:offset + min(params["limit"], self.cap)]
        return {"data": page, "has_more": offset + len(page) < len(self.data)}


class ListClient(Client):
    def __init__(self, total, cap):
        super().__init__({"base_url": "http://example.test", "api_key": "k"})
        self.data = [{"id": f"o{i}"} for i in range(total)]
        self.cap = cap

    def list(self, space, *, limit=100, offset=0):
        page = self.data[offset:offset + min(limit, self.cap)]
        return {"data": page, "has_more": offset + len(page) < len(self.data)}


class CollectionPaginationTest(unittest.TestCase):
    def test_server_cap_25_is_followed(self):
        c = PagedClient(total=35, cap=25)
        items = c.collection_items("s", "c")
        self.assertEqual(len(items), 35)
        self.assertEqual(c.offsets, [0, 25])

    def test_limit_1000_reads_all(self):
        c = PagedClient(total=1010, cap=1000)
        items = c.collection_items("s", "c")
        self.assertEqual(len(items), 1010)
        self.assertEqual(c.offsets, [0, 1000])

    def test_empty_collection(self):
        c = PagedClient(total=0, cap=25)
        self.assertEqual(c.collection_items("s", "c"), [])
        self.assertEqual(c.offsets, [0])

    def test_iter_objects_follows_has_more(self):
        c = ListClient(total=35, cap=25)
        self.assertEqual(len(list(c.iter_objects("s"))), 35)
        self.assertEqual(len(list(c.iter_objects("s"))), 35)

    def test_properties_follow_has_more(self):
        c = PagedClient(total=55, cap=25)
        props = c.properties("s")
        self.assertEqual(len(props), 55)
        self.assertEqual(c.offsets, [0, 25, 50])

    def test_types_follow_has_more(self):
        c = PagedClient(total=30, cap=25)
        self.assertEqual(len(c.types("s")), 30)
        self.assertEqual(c.offsets, [0, 25])

    def test_query_items_follow_has_more(self):
        c = PagedClient(total=55, cap=25)
        self.assertEqual(len(c.query_items("s", "q")), 55)
        self.assertEqual(c.offsets, [0, 25, 50])

    def test_spaces_follow_has_more(self):
        c = PagedClient(total=30, cap=25)
        self.assertEqual(len(c.spaces()), 30)
        self.assertEqual(c.offsets, [0, 25])

    def test_properties_empty(self):
        c = PagedClient(total=0, cap=25)
        self.assertEqual(c.properties("s"), [])
        self.assertEqual(c.offsets, [0])


if __name__ == "__main__":
    unittest.main()
