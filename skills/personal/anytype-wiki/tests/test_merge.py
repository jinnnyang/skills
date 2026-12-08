import copy
import json
import tempfile
import unittest
from pathlib import Path

from anytype_wiki import merge_blocks


class FakeMergeClient:
    def __init__(self, keep_obj, dup_obj):
        self.objects = {"keep": copy.deepcopy(keep_obj), "dup": copy.deepcopy(dup_obj)}
        self.writes = []

    def read(self, space, oid):
        return copy.deepcopy(self.objects[oid])

    def insert_markdown(self, space, oid, markdown, *, after=None):
        self.writes.append({"oid": oid, "markdown": markdown, "after": after})
        self.objects[oid]["blocks"].append({
            "id": f"new{len(self.writes)}", "type": "paragraph", "text": markdown,
        })


def obj(name, typ, texts):
    return {
        "name": name, "type": typ,
        "blocks": [{"id": f"{name}-{i}", "type": "paragraph", "text": t}
                   for i, t in enumerate(texts)],
    }


class MergeBlocksTest(unittest.TestCase):
    def test_dry_run_is_default_and_writes_nothing(self):
        fake = FakeMergeClient(obj("keep", "manual", ["same"]), obj("dup", "manual", ["same", "only dup"]))
        res = merge_blocks("s", "keep", "dup", client=fake)
        self.assertTrue(res["dry_run"])
        self.assertFalse(res["applied"])
        self.assertEqual(res["appended"], 1)
        self.assertEqual(res["skipped"], 1)
        self.assertEqual(fake.writes, [])
        self.assertIn("only dup", res["markdown"])
        self.assertNotIn("\nsame\n", res["markdown"])

    def test_apply_appends_only_unique_blocks(self):
        fake = FakeMergeClient(obj("keep", "manual", ["same"]), obj("dup", "manual", ["same", "only dup"]))
        res = merge_blocks("s", "keep", "dup", client=fake, dry_run=False)
        self.assertTrue(res["applied"])
        self.assertEqual(res["appended"], 1)
        self.assertEqual(len(fake.writes), 1)
        self.assertIn("only dup", fake.writes[0]["markdown"])
        self.assertNotIn("same", fake.writes[0]["markdown"])
        self.assertEqual(fake.writes[0]["after"], "keep-0")
        self.assertEqual(res["after_blocks"], 2)

    def test_no_unique_blocks_does_not_write(self):
        fake = FakeMergeClient(obj("keep", "manual", ["same"]), obj("dup", "manual", ["same"]))
        res = merge_blocks("s", "keep", "dup", client=fake, dry_run=False)
        self.assertFalse(res["applied"])
        self.assertEqual(res["appended"], 0)
        self.assertEqual(fake.writes, [])

    def test_unique_only_false_keeps_duplicates(self):
        fake = FakeMergeClient(obj("keep", "manual", ["same"]), obj("dup", "manual", ["same"]))
        res = merge_blocks("s", "keep", "dup", client=fake, dry_run=False, unique_only=False)
        self.assertEqual(res["appended"], 1)
        self.assertIn("same", fake.writes[0]["markdown"])

    def test_backup_written_before_apply(self):
        fake = FakeMergeClient(obj("keep", "manual", ["same"]), obj("dup", "manual", ["only dup"]))
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "backup.jsonl"
            res = merge_blocks("s", "keep", "dup", client=fake, dry_run=False, backup_path=path)
            self.assertTrue(path.exists())
            payload = json.loads(path.read_text(encoding="utf-8").splitlines()[0])
            self.assertEqual(payload["keep"], "keep")
            self.assertEqual(payload["dup"], "dup")
            self.assertEqual(res["backup_path"], str(path))

    def test_dup_name_block_is_not_appended(self):
        keep = {"name": "keep", "type": "manual", "blocks": [
            {"id": "k0", "type": "paragraph", "text": "keep"},
        ]}
        dup = {"name": "dup", "type": "manual", "blocks": [
            {"id": "d0", "type": "paragraph", "text": "dup"},
            {"id": "d1", "type": "paragraph", "text": "only dup"},
        ]}
        fake = FakeMergeClient(keep, dup)
        res = merge_blocks("s", "keep", "dup", client=fake, dry_run=False)
        self.assertEqual(res["appended"], 1)
        self.assertNotIn("\ndup\n", res["markdown"])
        self.assertIn("only dup", res["markdown"])

    def test_name_from_properties_is_skipped(self):
        keep = {"type": "manual", "properties": {"name": "keep"}, "blocks": [
            {"id": "k0", "type": "paragraph", "text": "keep"},
        ]}
        dup = {"type": "manual", "properties": {"name": "dup"}, "blocks": [
            {"id": "d0", "type": "paragraph", "text": "dup"},
            {"id": "d1", "type": "paragraph", "text": "only dup"},
        ]}
        fake = FakeMergeClient(keep, dup)
        res = merge_blocks("s", "keep", "dup", client=fake, dry_run=False)
        self.assertEqual(res["appended"], 1)
        self.assertIn("only dup", res["markdown"])
        self.assertNotIn("\ndup\n", res["markdown"])

    def test_same_id_rejected(self):
        fake = FakeMergeClient(obj("keep", "manual", ["x"]), obj("dup", "manual", ["y"]))
        with self.assertRaises(ValueError):
            merge_blocks("s", "keep", "keep", client=fake)

    def test_warns_about_link_blocks_and_type_mismatch(self):
        keep = obj("keep", "manual", ["x"])
        dup = obj("dup", "snippet", ["y"])
        dup["blocks"].append({"id": "l1", "type": "link", "object_id": "target"})
        fake = FakeMergeClient(keep, dup)
        res = merge_blocks("s", "keep", "dup", client=fake)
        self.assertTrue(any("link block" in w for w in res["warnings"]))
        self.assertTrue(any("类型不同" in w for w in res["warnings"]))


if __name__ == "__main__":
    unittest.main()
