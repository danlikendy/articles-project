from unittest.mock import Mock

import pytest

from article_parser import HabrParser, ProglibParser, VcRuParser


@pytest.mark.parametrize("parser,path", [
    (HabrParser(), "habr.com/ru/articles/12/"),
    (ProglibParser(), "proglib.io/p/example"),
    (VcRuParser(), "vc.ru/ai/123"),
])
def test_only_article_paths_on_supported_hosts(parser, path):
    assert parser.can_parse("https://" + path)
    assert not parser.can_parse("https://example.org/" + path)
    assert not parser.can_parse("https://" + path.split("/")[0] + "/?next=/" + path)


def test_redirect_checked_before_following():
    parser = HabrParser()
    parser.session.get = Mock(return_value=Mock(is_redirect=True, headers={"Location": "https://example.org/"}))
    with pytest.raises(Exception, match="Unsupported article URL"):
        parser.get_page("https://habr.com/ru/articles/12/")
    assert parser.session.get.call_count == 1
