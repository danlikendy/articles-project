import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import re
from abc import ABC, abstractmethod
import copy
from markdownify import markdownify


def matches_article(url: str, domain: str, sections: tuple) -> bool:
    try:
        parsed = urlparse(url)
        return (
            parsed.scheme in {"http", "https"}
            and parsed.netloc.lower() in {domain, "www." + domain}
            and any(section in parsed.path for section in sections)
        )
    except ValueError:
        return False


class ArticleData:
    """Структура данных для статьи"""

    def __init__(self):
        self.title: str = ""
        self.author: str = ""
        self.date: str = ""
        self.content: str = ""
        self.tags: list = []
        self.url: str = ""
        self.source: str = ""


class BaseArticleParser(ABC):
    """Базовый класс для парсеров статей"""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
            }
        )

    @abstractmethod
    def can_parse(self, url: str) -> bool:
        """Проверяет, может ли парсер обработать данную ссылку"""
        pass

    @abstractmethod
    def parse(self, url: str, soup=None) -> ArticleData:
        """Парсит статью по ссылке"""
        pass

    def get_page(self, url: str) -> BeautifulSoup:
        """Получает HTML страницы"""
        try:
            for _ in range(5):
                if not self.can_parse(url):
                    raise ValueError("Unsupported article URL")
                response = self.session.get(url, timeout=10, allow_redirects=False)
                if not response.is_redirect:
                    break
                url = urljoin(url, response.headers["Location"])
            else:
                raise ValueError("Too many redirects")
            response.raise_for_status()
            page = BeautifulSoup(response.content, "html.parser")
            page.source_url = url
            return page
        except requests.RequestException as e:
            raise ValueError("Article request failed") from e

    def clean_text(self, text: str) -> str:
        """Очищает текст от лишних символов"""
        if not text:
            return ""
        # Удаляем лишние пробелы и переносы строк
        text = re.sub(r"\s+", " ", text.strip())
        return text

    def extract_formatted_content(self, content_elem, base_url=""):
        """Keep markup until conversion so inline structure survives."""
        if not content_elem:
            return ""
        body = copy.deepcopy(content_elem)
        for node in body.select(
            "script, style, nav, aside, footer, header, iframe, form, noscript"
        ):
            node.decompose()
        for node in body.select("a, img"):
            attr = "href" if node.name == "a" else "src"
            raw = node.get(attr, "").strip()
            try:
                url = urljoin(base_url, raw)
                parts = urlparse(url)
                valid = raw and parts.scheme in {"https", "http"} and parts.hostname
            except ValueError:
                valid = False
            if valid:
                node[attr] = url
            else:
                node.replace_with(
                    node.get("alt", "") if node.name == "img" else node.get_text()
                )
        return markdownify(str(body), heading_style="ATX", bullets="-").strip()

    def convert_table_to_markdown(self, table):
        return self.extract_formatted_content(table)

    def format_date(self, date_str):
        return self.clean_text(date_str)


class HabrParser(BaseArticleParser):
    """Парсер для Хабра"""

    def can_parse(self, url: str) -> bool:
        return matches_article(url, "habr.com", ("/post/", "/articles/"))

    def parse(self, url: str, soup=None) -> ArticleData:
        article = ArticleData()
        article.url = url
        article.source = "Хабр"

        soup = self.get_page(url) if soup is None else soup

        # Заголовок - пробуем разные селекторы
        title_elem = soup.find("h1", class_="tm-title")
        if not title_elem:
            title_elem = soup.find("h1")
        if title_elem:
            article.title = self.clean_text(title_elem.get_text())

        # Автор - пробуем разные селекторы
        author_elem = soup.find("a", class_="tm-user-info__username")
        if not author_elem:
            author_elem = soup.find("span", class_="tm-user-info__username")
        if not author_elem:
            author_elem = soup.find("a", class_="tm-user-info__name")
        if author_elem:
            article.author = self.clean_text(author_elem.get_text())

        # Дата - пробуем разные селекторы
        date_elem = soup.find("time")
        if not date_elem:
            date_elem = soup.find("span", class_="tm-article-datetime-published")
        if date_elem:
            article.date = self.format_date(
                date_elem.get("datetime", date_elem.get_text())
            )

        # Контент - пробуем разные селекторы
        content_elem = soup.find("div", class_="tm-article-body")
        if not content_elem:
            content_elem = soup.find("div", class_="article-formatted-body")
        if not content_elem:
            content_elem = soup.find("article")
        if not content_elem:
            content_elem = soup.find("div", class_="post__text")
        if content_elem:
            article.content = self.extract_formatted_content(
                content_elem, vars(soup).get("source_url", url)
            )

        # Теги - пробуем разные селекторы
        tags_elem = soup.find_all("a", class_="tm-tags-list__link")
        if not tags_elem:
            tags_elem = soup.find_all("a", class_="tm-tag")
        if not tags_elem:
            tags_elem = soup.find_all("span", class_="tm-tag")
        article.tags = [self.clean_text(tag.get_text()) for tag in tags_elem]

        return article


class ProglibParser(BaseArticleParser):
    """Парсер для Proglib"""

    def can_parse(self, url: str) -> bool:
        return matches_article(url, "proglib.io", ("/p/",))

    def parse(self, url: str, soup=None) -> ArticleData:
        article = ArticleData()
        article.url = url
        article.source = "Proglib"

        soup = self.get_page(url) if soup is None else soup

        # Заголовок
        title_elem = soup.find("h1", class_="post-title")
        if not title_elem:
            title_elem = soup.find("h1")
        if title_elem:
            article.title = self.clean_text(title_elem.get_text())

        # Автор
        author_elem = soup.find("a", class_="author-name")
        if not author_elem:
            author_elem = soup.find("span", class_="author")
        if author_elem:
            article.author = self.clean_text(author_elem.get_text())

        # Дата
        date_elem = soup.find("time")
        if not date_elem:
            date_elem = soup.find("span", class_="date")
        if date_elem:
            article.date = self.format_date(date_elem.get_text())

        # Контент
        content_elem = soup.find("div", class_="post-content")
        if not content_elem:
            content_elem = soup.find("article")
        if content_elem:
            article.content = self.extract_formatted_content(
                content_elem, vars(soup).get("source_url", url)
            )

        # Теги
        tags_elem = soup.find_all("a", class_="tag")
        if not tags_elem:
            tags_elem = soup.find_all("span", class_="tag")
        article.tags = [self.clean_text(tag.get_text()) for tag in tags_elem]

        return article


class VcRuParser(BaseArticleParser):
    """Парсер для vc.ru"""

    def can_parse(self, url: str) -> bool:
        return matches_article(
            url,
            "vc.ru",
            (
                "/post/",
                "/ai/",
                "/marketing/",
                "/money/",
                "/travel/",
                "/career/",
                "/education/",
            ),
        )

    def parse(self, url: str, soup=None) -> ArticleData:
        article = ArticleData()
        article.url = url
        article.source = "vc.ru"

        soup = self.get_page(url) if soup is None else soup

        # Заголовок
        title_elem = soup.find("h1", class_="content-title")
        if not title_elem:
            title_elem = soup.find("h1")
        if title_elem:
            article.title = self.clean_text(title_elem.get_text())

        # Автор
        author_elem = soup.find("a", class_="user-name")
        if not author_elem:
            author_elem = soup.find("span", class_="author")
        if author_elem:
            article.author = self.clean_text(author_elem.get_text())

        # Дата
        date_elem = soup.find("time")
        if not date_elem:
            date_elem = soup.find("span", class_="date")
        if date_elem:
            article.date = self.format_date(date_elem.get_text())

        # Контент
        content_elem = soup.find("div", class_="content")
        if not content_elem:
            content_elem = soup.find("article")
        if content_elem:
            article.content = self.extract_formatted_content(
                content_elem, vars(soup).get("source_url", url)
            )

        # Теги
        tags_elem = soup.find_all("a", class_="tag")
        if not tags_elem:
            tags_elem = soup.find_all("span", class_="tag")
        article.tags = [self.clean_text(tag.get_text()) for tag in tags_elem]

        return article


class ArticleParser:
    """Основной класс для парсинга статей"""

    def __init__(self):
        self.parsers = [HabrParser(), ProglibParser(), VcRuParser()]

    def parse_html(self, html: str, source_url: str) -> ArticleData:
        """Parse a saved document through the same selectors without HTTP."""
        for adapter in self.parsers:
            if adapter.can_parse(source_url):
                soup = BeautifulSoup(html, "html.parser")
                article = adapter.parse(source_url, soup)
                if not article.content.strip():
                    raise ValueError("No article body found")
                return article
        raise ValueError("Unsupported article URL")

    def parse_article(self, url: str) -> ArticleData:
        """Парсит статью по URL"""
        for parser in self.parsers:
            if parser.can_parse(url):
                article = parser.parse(url)
                if not article.content.strip():
                    raise ValueError("No article body found")
                return article

        raise ValueError("Unsupported article URL")

    def to_markdown(self, article: ArticleData) -> str:
        """Конвертирует статью в Markdown формат"""
        md = []

        # Заголовок
        if article.title:
            md.append(f"# {article.title}")
            md.append("")

        # Метаинформация
        meta = []
        if article.author:
            meta.append(f"**Автор:** {article.author}")
        if article.date:
            meta.append(f"**Дата:** {article.date}")
        if article.source:
            meta.append(f"**Источник:** {article.source}")
        if article.url:
            meta.append(f"**Ссылка:** {article.url}")

        if meta:
            md.extend(meta)
            md.append("")

        # Теги
        if article.tags:
            tags_str = ", ".join([f"`{tag}`" for tag in article.tags])
            md.append(f"**Теги:** {tags_str}")
            md.append("")

        # Разделитель
        md.append("---")
        md.append("")

        # Контент
        if article.content:
            md.append(article.content)

        return "\n".join(md)

    def save_to_file(self, article: ArticleData, filename: str = None) -> str:
        """Сохраняет статью в Markdown файл"""
        if not filename:
            # Генерируем имя файла из заголовка
            safe_title = re.sub(r"[^\w\s-]", "", article.title)
            safe_title = re.sub(r"[-\s]+", "-", safe_title)
            filename = (safe_title[:50].strip("-") or "article") + ".md"

        if not filename.endswith(".md"):
            filename += ".md"
        with open(filename, "x", encoding="utf-8") as output:
            output.write(self.to_markdown(article))
        return filename
