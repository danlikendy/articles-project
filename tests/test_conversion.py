import ast
import html
from pathlib import Path
from unittest.mock import patch

import pytest
from article_parser import ArticleParser

URL = "https://habr.com/ru/articles/12/"
ROOT = Path(__file__).resolve().parents[1]


def test_published_sample():
    with patch(
        "requests.Session.get", side_effect=AssertionError("unexpected network")
    ):
        data = ArticleParser().parse_html((ROOT / "sample.html").read_text(), URL)
    assert "**one season**" in data.content
    assert "[protocol](https://habr.com/notes)" in data.content
    assert "Related posts" not in data.content
    code = data.content.split("```")[1]
    assert "    evaluate()" in code
    ast.parse(code)
    assert data.content in html.unescape((ROOT / "docs/index.html").read_text())


@pytest.mark.parametrize(
    "url,selector",
    [
        (URL, "tm-article-body"),
        ("https://proglib.io/p/demo", "post-content"),
        ("https://vc.ru/ai/123", "content"),
    ],
)
def test_adapter(url, selector):
    data = ArticleParser().parse_html(
        f'<h1>Demo</h1><span>luvgreyair</span><div class="{selector}"><p>AI</p><p>42</p><script>ignored()</script></div>',
        url,
    )
    assert data.title == "Demo"
    assert not data.author
    assert data.content == "AI\n\n42"


def test_missing_body():
    with pytest.raises(ValueError, match="No article body"):
        ArticleParser().parse_html("<h1>Title only</h1>", URL)


def test_no_overwrite(tmp_path):
    parser = ArticleParser()
    data = parser.parse_html("<article>Sample</article>", URL)
    path = tmp_path / "saved.md"
    path.write_text("Original")
    with pytest.raises(FileExistsError):
        parser.save_to_file(data, str(path))
    assert path.read_text() == "Original"


def test_table_list_and_inline_code():
    data = ArticleParser().parse_html(
        "<article><ul><li><code>mean</code></li></ul><table><tr><th>Metric</th></tr><tr><td>Recall</td></tr></table></article>",
        URL,
    )
    assert "- `mean`" in data.content
    assert "| Metric |" in data.content and "| Recall |" in data.content
