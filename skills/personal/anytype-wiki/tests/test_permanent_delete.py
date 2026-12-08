import unittest

from anytype_wiki import Client, PermanentDeleteRefused


class DeleteClient(Client):
    def __init__(self, status):
        super().__init__({"base_url": "http://example.test", "api_key": "k"})
        self.status = status

    def _req(self, method, path, **kwargs):
        raise RuntimeError(f"DELETE {path} -> {self.status}: refused")


class PermanentDeleteTest(unittest.TestCase):
    def test_403_becomes_actionable_exception_with_cause(self):
        c = DeleteClient(403)
        with self.assertRaises(PermanentDeleteRefused) as ctx:
            c.permanent_delete("s", "o1")
        self.assertIsInstance(ctx.exception.__cause__, RuntimeError)
        self.assertIn("archive()", str(ctx.exception))

    def test_404_is_wrapped(self):
        c = DeleteClient(404)
        with self.assertRaises(PermanentDeleteRefused):
            c.permanent_delete("s", "missing")

    def test_500_is_not_misclassified(self):
        c = DeleteClient(500)
        with self.assertRaises(RuntimeError) as ctx:
            c.permanent_delete("s", "o1")
        self.assertNotIsInstance(ctx.exception, PermanentDeleteRefused)


if __name__ == "__main__":
    unittest.main()
