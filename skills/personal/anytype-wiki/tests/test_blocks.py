import unittest

from anytype_wiki import block_text, blocks_to_markdown, object_text


class BlocksTest(unittest.TestCase):
    def test_block_text_accepts_string_and_dict(self):
        self.assertEqual(block_text({"text": "hello"}), "hello")
        self.assertEqual(block_text({"text": {"text": "world"}}), "world")
        self.assertEqual(block_text({"text": None}), "")
        self.assertEqual(block_text({}), "")

    def test_object_text_skips_embedded_blocks(self):
        obj = {"blocks": [
            {"type": "paragraph", "text": "hello"},
            {"type": "image", "text": "ignored"},
            {"type": "paragraph", "text": {"text": "world"}},
            {"type": "html", "text": "<div>x</div>"},
        ]}
        self.assertEqual(object_text(obj), "hello\nworld")

    def test_blocks_to_markdown_common_blocks(self):
        blocks = [
            {"type": "heading_2", "text": "Title"},
            {"type": "paragraph", "text": "body"},
            {"type": "bulleted_list_item", "text": "item"},
            {"type": "numbered_list_item", "text": "step"},
            {"type": "quote", "text": "quote"},
            {"type": "code", "text": "print(1)", "language": "python"},
            {"type": "equation", "text": "x=1"},
            {"type": "divider"},
            {"type": "embed", "text": "ignored"},
        ]
        md = blocks_to_markdown(blocks)
        self.assertIn("## Title", md)
        self.assertIn("- item", md)
        self.assertIn("1. step", md)
        self.assertIn("> quote", md)
        self.assertIn("```python\nprint(1)\n```", md)
        self.assertIn("$$\nx=1\n$$", md)
        self.assertIn("---", md)
        self.assertNotIn("ignored", md)

    def test_code_fence_escapes_existing_backticks(self):
        md = blocks_to_markdown([{"type": "code", "text": "a ``` b"}])
        self.assertTrue(md.startswith("~~~"))
        self.assertTrue(md.endswith("~~~"))


if __name__ == "__main__":
    unittest.main()
