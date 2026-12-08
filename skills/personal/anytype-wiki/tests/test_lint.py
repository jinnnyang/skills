import unittest

import anytype_wiki
from anytype_wiki import Client


class LintClient(Client):
    def __init__(self):
        super().__init__({"base_url": "http://example.test", "api_key": "k"})
        self.rows = [
            {"id": "mem", "name": "空间章程", "type": "wiki_memory"},
            {"id": "log", "name": "日志", "type": "wiki_log"},
            {"id": "tpl", "name": "模板", "type": "template"},
            {"id": "page", "name": "内容页", "type": "note"},
        ]

    def spaces(self):
        return [{"id": "s", "name": "S"}]

    def list(self, space, *, limit=100, offset=0):
        page = self.rows[offset:offset + limit]
        return {"data": page, "has_more": offset + len(page) < len(self.rows)}

    def properties(self, space):
        return [{"name": "来源", "key": "lai_yuan", "format": "objects"}]

    def read(self, space, oid, **kwargs):
        return {"id": oid, "properties": {}, "blocks": []}


class LintInfraExclusionTest(unittest.TestCase):
    def test_infra_types_are_not_orphans(self):
        report = anytype_wiki.lint("s", client=LintClient())
        self.assertEqual(report["orphans"], ["page"])
        self.assertEqual(report["dead_ends"], ["page"])


if __name__ == "__main__":
    unittest.main()
