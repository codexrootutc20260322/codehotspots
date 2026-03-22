import tempfile
import textwrap
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from codehotspots import analyze_file, analyze_tree, parse_extensions, render_markdown, render_table


class CodeHotspotsTests(unittest.TestCase):
    def test_analyze_file_scores_hotspot_signals(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            sample = root / "sample.py"
            sample.write_text(
                textwrap.dedent(
                    """
                    def outer():
                        # TODO: simplify this
                        def inner():
                            def deeper():
                                def deepest():
                                    value = "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
                                    # FIXME: stop nesting
                                    return value
                                return deepest()
                            return deeper()
                        return inner()
                    """
                ).strip()
                + "\n",
                encoding="utf-8",
            )

            hotspot = analyze_file(sample, root, max_line_length=100)

            self.assertEqual(hotspot.path, "sample.py")
            self.assertEqual(hotspot.todo_count, 1)
            self.assertEqual(hotspot.fixme_count, 1)
            self.assertEqual(hotspot.long_lines, 1)
            self.assertGreaterEqual(hotspot.max_indent, 4)
            self.assertGreater(hotspot.score, 0)

    def test_analyze_tree_skips_common_generated_directories(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            (root / "node_modules").mkdir()
            (root / "node_modules" / "ignored.js").write_text(
                "TODO: should not be scanned\n", encoding="utf-8"
            )
            (root / "real.py").write_text("print('ok')\n", encoding="utf-8")

            hotspots = analyze_tree(root)

            self.assertEqual([item.path for item in hotspots], ["real.py"])

    def test_render_table_handles_empty_results(self) -> None:
        table = render_table([], top=5)
        self.assertIn("No matching source files found.", table)

    def test_parse_extensions_normalizes_values(self) -> None:
        self.assertEqual(parse_extensions("py, .JS,ts"), {".py", ".js", ".ts"})

    def test_render_markdown_contains_table_row(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            sample = root / "sample.py"
            sample.write_text("print('ok')\n", encoding="utf-8")

            hotspot = analyze_file(sample, root)
            markdown = render_markdown([hotspot], top=5)

            self.assertIn("| score | lines | long |", markdown)
            self.assertIn("`sample.py`", markdown)


if __name__ == "__main__":
    unittest.main()
