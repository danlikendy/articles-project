"""Convert a supported article URL or a local HTML snapshot to Markdown."""

import argparse
from pathlib import Path

from article_parser import ArticleParser


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("url", help="Source URL for adapter selection and relative links")
    cli.add_argument("--html", type=Path, help="Read UTF-8 HTML locally without HTTP")
    target = cli.add_mutually_exclusive_group()
    target.add_argument("-o", "--output", help="New Markdown file")
    target.add_argument(
        "-p", "--print", action="store_true", help="Print without writing a file"
    )
    args = cli.parse_args()
    parser = ArticleParser()
    try:
        if args.html:
            article = parser.parse_html(args.html.read_text(encoding="utf-8"), args.url)
        else:
            article = parser.parse_article(args.url)
        if args.print:
            print(parser.to_markdown(article))
        else:
            print(parser.save_to_file(article, args.output))
    except (ValueError, OSError) as error:
        cli.error(str(error))


if __name__ == "__main__":
    main()
