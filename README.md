# Article Parser

[HTML and Markdown comparison](https://danlikendy.github.io/articles-project/) · [Local example](sample.html) · [Conversion tests](tests/test_conversion.py)

This Python CLI extracts an article body and metadata from Habr, Proglib or vc.ru. HTML selection is site-specific. All three adapters share the same conversion path.

## Try it offline

Use Python 3.11+ in a virtual environment from the repository root.

```sh
python -m pip install -r requirements.txt
python main.py https://habr.com/ru/articles/12/ --html sample.html --print
python -m pytest -q
```

The URL selects the Habr adapter and resolves relative links in the synthetic example. The offline command makes no network request. Check that the output preserves the protocol link, the bold phrase and the indentation inside the Python block.

## Use the CLI

- Omit `--html` to fetch an accessible article you are allowed to process. Each redirect is checked against the selected adapter.
- Use `--print` for standard output only or `--output new-note.md` to create a file. Existing files are never overwritten.
- Without either flag, the filename is derived from the title. Missing titles fall back to article.md.

## What the tests cover

The suite checks URL selection, redirect handling, three local layouts, exact agreement with the published example, lists, tables, missing bodies and output collisions. The code example is parsed with Python's AST module without executing it.

The converter uses Beautiful Soup and markdownify. It does not run JavaScript, bypass access controls or guarantee compatibility with future site layouts. Treat generated Markdown as untrusted. Review links and embedded content before rendering or sharing it.
