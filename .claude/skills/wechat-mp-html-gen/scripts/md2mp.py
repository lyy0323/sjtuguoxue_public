#!/usr/bin/env python3
"""
md2mp.py — Convert content to WeChat MP compatible HTML with inline styles.

Supports multiple input formats:
  - Markdown (.md)
  - Plain text (auto-detected or --format text)
  - JSON structured content (--format json)
  - Raw HTML needing inline-style injection (--format html)

Pure Python, no external dependencies.
"""

import sys
import re
import json
import argparse
import string
import html as html_mod
from datetime import datetime
from pathlib import Path

THEMES = {
    "guoxue": {
        "body": "margin:0;padding:0;font-family:-apple-system,BlinkMacSystemFont,'Helvetica Neue','PingFang SC','Microsoft YaHei',sans-serif;font-size:16px;color:#333333;line-height:1.8;",
        "h1": "font-size:22px;font-weight:bold;color:#021eaa;text-align:left;margin:24px 0 16px;line-height:1.4;",
        "h2": "text-align:left;margin:28px 0 12px;line-height:1.4;",
        "h2_span": "font-size:20px;background-color:#021eaa;color:#ffffff;font-weight:bold;padding:2px 8px;border-radius:2px;display:inline-block;",
        "h3": "font-size:18px;font-weight:bold;color:#021eaa;text-align:left;margin:16px 0 10px;line-height:1.5;",
        "h4": "font-size:16px;font-weight:bold;color:#333333;text-align:left;margin:14px 0 8px;line-height:1.5;",
        "p": "margin:10px 0;text-align:justify;line-height:1.8;font-size:16px;color:#333333;",
        "blockquote_tag": "section",
        "blockquote": "margin:12px 0;",
        "blockquote_p": "margin:6px 0;text-align:justify;line-height:1.75;font-size:14px;color:#666666;",
        "note": "margin:6px 0;text-align:justify;line-height:1.75;font-size:14px;color:#666666;",
        "code_inline": "background:#f4f4f4;color:#021eaa;padding:2px 6px;border-radius:3px;font-size:14px;font-family:'Menlo','Monaco','Courier New',monospace;",
        "code_block": "background:#f6f8fa;padding:14px;border-radius:4px;font-size:13px;line-height:1.6;overflow-x:auto;font-family:'Menlo','Monaco','Courier New',monospace;color:#333333;margin:15px 0;white-space:pre-wrap;word-break:break-all;",
        "ul": "margin:10px 0;padding-left:24px;",
        "ol": "margin:10px 0;padding-left:24px;",
        "li": "margin:5px 0;line-height:1.75;text-align:justify;",
        "a": "color:#021eaa;text-decoration:none;border-bottom:1px solid #021eaa;",
        "img": "max-width:100%;margin:16px auto;display:block;",
        "table": "width:100%;border-collapse:collapse;margin:15px 0;font-size:14px;",
        "th": "background:#f7f7f7;padding:10px 12px;border:1px solid #dddddd;text-align:left;font-weight:bold;color:#021eaa;",
        "td": "padding:10px 12px;border:1px solid #dddddd;",
        "hr": "border:none;border-top:1px solid rgba(0,0,0,0.1);margin:20px 0;",
        "strong": "color:#021eaa;font-weight:bold;",
        "em": "font-style:italic;color:#555555;",
        "highlight": "background-color:rgba(255,246,122,0.8);",
        "section": "padding:16px;max-width:100%;box-sizing:border-box;font-family:-apple-system,BlinkMacSystemFont,'Helvetica Neue','PingFang SC','Microsoft YaHei',sans-serif;font-size:16px;color:#333333;line-height:1.8;",
        "caption": "font-size:12px;color:#888888;text-align:center;margin:0 0 16px;line-height:1.6;",
        "footnote": "font-size:13px;color:#888888;margin:12px 0 0;line-height:1.6;text-align:left;",
    },
}

DEFAULT_THEME = "guoxue"
DEFAULT_ACCENT = "#021eaa"
MAX_BLOCKQUOTE_CHARS = 200


def render_quote_block(theme, inner_html, plain_text):
    """Render a quote/note block, avoiding >200-char <blockquote> (WeChat citation violation)."""
    tag = theme.get("blockquote_tag", "blockquote")
    style = theme.get("blockquote", "")
    clean_len = len(re.sub(r"\s+", "", plain_text))
    if tag == "blockquote" and clean_len > MAX_BLOCKQUOTE_CHARS:
        print(
            f"Warning: blockquote length ({clean_len} chars) exceeds {MAX_BLOCKQUOTE_CHARS}; "
            "converted to <section> to avoid WeChat citation violation.",
            file=sys.stderr,
        )
        tag = "section"
    return f'<{tag} style="{style}">\n{inner_html}\n</{tag}>' if "\n" in inner_html else f'<{tag} style="{style}">{inner_html}</{tag}>'


def resolve_theme(theme_name=DEFAULT_THEME, accent=None):
    """Return the guoxue theme style dict, optionally replacing its accent color."""
    base_name = theme_name if theme_name in THEMES else DEFAULT_THEME
    theme = dict(THEMES[base_name])
    if accent:
        pattern = re.compile(re.escape(DEFAULT_ACCENT), re.I)
        theme = {k: pattern.sub(accent, v) for k, v in theme.items()}
    return theme


def render_list(theme, items, ordered=False):
    """Use paragraph bullets to avoid clipboard list restructuring in WeChat."""
    style = ("margin:10px 0;padding-left:12px;text-indent:-12px;"
             "line-height:1.75;text-align:left;font-size:16px;color:#333333;")
    return "\n".join(
        f'<p style="{style}">{str(i) + ". " if ordered else "• "}{item}</p>'
        for i, item in enumerate(items, 1)
    )


def detect_format(text):
    """Auto-detect input format."""
    stripped = text.strip()
    # JSON structured content
    if stripped.startswith("{") or stripped.startswith("["):
        try:
            json.loads(stripped)
            return "json"
        except json.JSONDecodeError:
            pass
    # HTML content
    if re.search(r"<(div|p|h[1-6]|section|table|ul|ol)\b", stripped, re.I):
        return "html"
    # Markdown indicators
    md_signals = [
        r"^#{1,6}\s",       # headings
        r"^\s*[-*+]\s+",    # unordered list
        r"^\s*\d+\.\s+",    # ordered list
        r"^```",             # code fence
        r"\*\*.+?\*\*",     # bold
        r"\[.+?\]\(.+?\)",  # links
        r"^\|.+\|",         # tables
        r"^>\s",            # blockquote
    ]
    lines = stripped.split("\n")[:20]  # check first 20 lines
    md_score = sum(1 for line in lines for pat in md_signals if re.search(pat, line))
    if md_score >= 2:
        return "markdown"
    return "text"


class MarkdownToMPConverter:
    def __init__(self, theme_name=DEFAULT_THEME, accent=None):
        self.theme = resolve_theme(theme_name, accent)
        self.in_code_block = False
        self.code_block_content = []
        self.code_block_lang = ""
        self.in_table = False
        self.table_rows = []
        self.table_header_done = False
        self.in_list = False
        self.list_type = None
        self.list_items = []
        self.in_blockquote = False
        self.blockquote_lines = []

    def s(self, tag):
        return self.theme.get(tag, "")

    def convert(self, md_text):
        lines = md_text.split("\n")
        output = []
        i = 0

        while i < len(lines):
            line = lines[i]

            # Code block
            if line.strip().startswith("```"):
                if self.in_code_block:
                    output.append(self._flush_code_block())
                    self.in_code_block = False
                else:
                    self._flush_pending(output)
                    self.in_code_block = True
                    self.code_block_lang = line.strip()[3:].strip()
                    self.code_block_content = []
                i += 1
                continue

            if self.in_code_block:
                self.code_block_content.append(line)
                i += 1
                continue

            # Table
            if "|" in line and line.strip().startswith("|"):
                if not self.in_table:
                    self._flush_pending(output)
                    self.in_table = True
                    self.table_rows = []
                    self.table_header_done = False
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if all(re.match(r"^[-:]+$", c) for c in cells):
                    self.table_header_done = True
                else:
                    self.table_rows.append(cells)
                i += 1
                continue
            elif self.in_table:
                output.append(self._flush_table())
                self.in_table = False

            # Blockquote
            if line.strip().startswith(">"):
                if not self.in_blockquote:
                    self._flush_pending(output)
                    self.in_blockquote = True
                    self.blockquote_lines = []
                content = re.sub(r"^>\s?", "", line.strip())
                self.blockquote_lines.append(content)
                i += 1
                continue
            elif self.in_blockquote:
                output.append(self._flush_blockquote())
                self.in_blockquote = False

            # Unordered list
            if re.match(r"^\s*[-*+]\s+", line):
                if not self.in_list or self.list_type != "ul":
                    self._flush_pending(output)
                    self.in_list = True
                    self.list_type = "ul"
                    self.list_items = []
                content = re.sub(r"^\s*[-*+]\s+", "", line)
                self.list_items.append(content)
                i += 1
                continue

            # Ordered list
            if re.match(r"^\s*\d+\.\s+", line):
                if not self.in_list or self.list_type != "ol":
                    self._flush_pending(output)
                    self.in_list = True
                    self.list_type = "ol"
                    self.list_items = []
                content = re.sub(r"^\s*\d+\.\s+", "", line)
                self.list_items.append(content)
                i += 1
                continue

            if self.in_list:
                output.append(self._flush_list())
                self.in_list = False

            # Heading
            m = re.match(r"^(#{1,6})\s+(.*)", line)
            if m:
                self._flush_pending(output)
                level = len(m.group(1))
                text = self._inline(m.group(2))
                tag = f"h{level}"
                if tag == "h2" and self.s("h2_span"):
                    output.append(f'<h2 style="{self.s("h2")}"><span style="{self.s("h2_span")}">{text}</span></h2>')
                else:
                    output.append(f'<{tag} style="{self.s(tag)}">{text}</{tag}>')
                i += 1
                continue

            # HR
            if re.match(r"^\s*([-*_]){3,}\s*$", line):
                self._flush_pending(output)
                output.append(f'<hr style="{self.s("hr")}">')
                i += 1
                continue

            # Image (standalone)
            m = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)", line.strip())
            if m:
                self._flush_pending(output)
                alt = html_mod.escape(m.group(1))
                src = html_mod.escape(m.group(2))
                output.append(f'<img src="{src}" alt="{alt}" style="{self.s("img")}">')
                i += 1
                continue

            # Empty line
            if line.strip() == "":
                self._flush_pending(output)
                i += 1
                continue

            # Paragraph
            text = self._inline(line.strip())
            output.append(f'<p style="{self.s("p")}">{text}</p>')
            i += 1

        self._flush_pending(output)
        body = "\n".join(output)
        return f'<section style="{self.s("section")}" data-tool="wechat-mp-html-gen">\n{body}\n</section>'

    def _flush_pending(self, output):
        if self.in_code_block:
            output.append(self._flush_code_block())
            self.in_code_block = False
        if self.in_table:
            output.append(self._flush_table())
            self.in_table = False
        if self.in_blockquote:
            output.append(self._flush_blockquote())
            self.in_blockquote = False
        if self.in_list:
            output.append(self._flush_list())
            self.in_list = False

    def _flush_code_block(self):
        code = html_mod.escape("\n".join(self.code_block_content))
        self.code_block_content = []
        return f'<pre style="{self.s("code_block")}"><code>{code}</code></pre>'

    def _flush_table(self):
        if not self.table_rows:
            return ""
        lines = [f'<table style="{self.s("table")}">']
        for idx, row in enumerate(self.table_rows):
            lines.append("<tr>")
            tag = "th" if idx == 0 and self.table_header_done else "td"
            style = self.s(tag)
            for cell in row:
                lines.append(f'<{tag} style="{style}">{self._inline(cell)}</{tag}>')
            lines.append("</tr>")
        lines.append("</table>")
        self.table_rows = []
        return "\n".join(lines)

    def _flush_blockquote(self):
        lines = [l for l in self.blockquote_lines if l.strip()]
        plain_text = "".join(re.sub(r"<[^>]+>", "", l) for l in lines)
        bq_p_style = self.s("blockquote_p")
        if bq_p_style:
            inner = "\n".join(
                f'<p style="{bq_p_style}">{self._inline(l)}</p>'
                for l in lines
            )
        else:
            inner = "<br>".join(self._inline(l) for l in self.blockquote_lines)
        self.blockquote_lines = []
        return render_quote_block(self.theme, inner, plain_text)

    def _flush_list(self):
        items = render_list(self.theme, [self._inline(item) for item in self.list_items],
                            ordered=self.list_type == "ol")
        self.list_items = []
        self.list_type = None
        return items

    def _inline(self, text):
        # Protect literal escapes and inline code before interpreting emphasis.
        # Tokens cannot collide with the input; restore only after formatting.
        prefix = "MP_LITERAL_"
        while prefix in text:
            prefix += "_"
        literals = []

        def protect(value):
            token = f"{prefix}{len(literals)}_END"
            literals.append(value)
            return token

        def literal(match):
            if match.group(1) is not None:
                return protect(html_mod.escape(match.group(1)))
            return protect(f'<code style="{self.s("code_inline")}">{html_mod.escape(match.group(2))}</code>')

        text = re.sub(r"\\([" + re.escape(string.punctuation) + r"])|`([^`]+)`", literal, text)
        # Images
        text = re.sub(
            r"!\[([^\]]*)\]\(([^)]+)\)",
            lambda m: f'<img src="{html_mod.escape(m.group(2))}" alt="{html_mod.escape(m.group(1))}" style="{self.s("img")}">',
            text,
        )
        # Links
        text = re.sub(
            r"\[([^\]]+)\]\(([^)]+)\)",
            lambda m: f'<a href="{html_mod.escape(m.group(2))}" style="{self.s("a")}">{m.group(1)}</a>',
            text,
        )
        # Bold + italic
        text = re.sub(
            r"\*\*\*(.+?)\*\*\*([：:]?)",
            lambda m: f'<span style="{self.s("strong")}display:inline;"><em style="{self.s("em")}">{m.group(1)}</em>{m.group(2)}</span>',
            text,
        )
        # Bold
        text = re.sub(
            r"\*\*(.+?)\*\*([：:]?)",
            lambda m: f'<span style="{self.s("strong")}display:inline;">{m.group(1)}{m.group(2)}</span>',
            text,
        )
        # Italic
        text = re.sub(
            r"\*(.+?)\*",
            lambda m: f'<em style="{self.s("em")}">{m.group(1)}</em>',
            text,
        )
        # Strikethrough
        text = re.sub(r"~~(.+?)~~", r"<s>\1</s>", text)
        # Restore protected escapes/code without interpreting them as markup.
        for index, value in enumerate(literals):
            text = text.replace(f"{prefix}{index}_END", value)
        return text


class PlainTextToMPConverter:
    """Convert plain text to MP HTML — treats each paragraph (double newline) as <p>."""

    def __init__(self, theme_name=DEFAULT_THEME, accent=None):
        self.theme = resolve_theme(theme_name, accent)

    def s(self, tag):
        return self.theme.get(tag, "")

    def convert(self, text):
        paragraphs = re.split(r"\n{2,}", text.strip())
        output = []
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            # If it looks like a title (short, no punctuation at end)
            if len(para) < 50 and not para[-1] in "。，、；：！？.!?,;:":
                if self.s("h2_span"):
                    output.append(f'<h2 style="{self.s("h2")}"><span style="{self.s("h2_span")}">{html_mod.escape(para)}</span></h2>')
                else:
                    output.append(f'<h2 style="{self.s("h2")}">{html_mod.escape(para)}</h2>')
            else:
                escaped = html_mod.escape(para).replace("\n", "<br>")
                output.append(f'<p style="{self.s("p")}">{escaped}</p>')
        body = "\n".join(output)
        return f'<section style="{self.s("section")}" data-tool="wechat-mp-html-gen">\n{body}\n</section>'


class JSONToMPConverter:
    """
    Convert structured JSON to MP HTML.

    Expected JSON format:
    {
      "title": "Article Title",
      "sections": [
        {"type": "heading", "level": 2, "text": "Section Title"},
        {"type": "paragraph", "text": "Body text..."},
        {"type": "quote", "text": "A quote..."},
        {"type": "list", "ordered": false, "items": ["item1", "item2"]},
        {"type": "image", "src": "url", "alt": "desc", "caption": "optional"},
        {"type": "table", "headers": ["A","B"], "rows": [["1","2"],["3","4"]]},
        {"type": "divider"},
        {"type": "html", "content": "<p>raw html</p>"}
      ]
    }
    """

    def __init__(self, theme_name=DEFAULT_THEME, accent=None):
        self.theme = resolve_theme(theme_name, accent)

    def s(self, tag):
        return self.theme.get(tag, "")

    def convert(self, text):
        data = json.loads(text)
        output = []

        if "title" in data:
            output.append(f'<h1 style="{self.s("h1")}">{html_mod.escape(data["title"])}</h1>')

        for sec in data.get("sections", []):
            t = sec.get("type", "paragraph")

            if t == "heading":
                level = sec.get("level", 2)
                tag = f"h{min(max(level, 1), 6)}"
                escaped_text = html_mod.escape(sec["text"])
                if tag == "h2" and self.s("h2_span"):
                    output.append(f'<h2 style="{self.s("h2")}"><span style="{self.s("h2_span")}">{escaped_text}</span></h2>')
                else:
                    output.append(f'<{tag} style="{self.s(tag)}">{escaped_text}</{tag}>')

            elif t == "paragraph":
                text_content = html_mod.escape(sec["text"]).replace("\n", "<br>")
                output.append(f'<p style="{self.s("p")}">{text_content}</p>')

            elif t == "quote":
                bq_p_style = self.s("blockquote_p")
                if bq_p_style:
                    lines = [line for line in (sec["items"] if "items" in sec else sec.get("text", "").split("\n")) if line.strip()]
                    inner = "\n".join(
                        f'<p style="{bq_p_style}">{html_mod.escape(line)}</p>'
                        for line in lines
                    )
                    plain_text = "".join(lines)
                else:
                    raw_text = sec.get("text", "")
                    inner = html_mod.escape(raw_text).replace("\n", "<br>")
                    plain_text = raw_text
                output.append(render_quote_block(self.theme, inner, plain_text))

            elif t == "list":
                output.append(render_list(
                    self.theme, [html_mod.escape(item) for item in sec.get("items", [])],
                    ordered=sec.get("ordered", False)))

            elif t == "image":
                src = html_mod.escape(sec.get("src", ""))
                alt = html_mod.escape(sec.get("alt", ""))
                output.append(f'<img src="{src}" alt="{alt}" style="{self.s("img")}">')
                if "caption" in sec:
                    output.append(f'<p style="{self.s("caption")}">{html_mod.escape(sec["caption"])}</p>')

            elif t == "table":
                lines = [f'<table style="{self.s("table")}">']
                if "headers" in sec:
                    lines.append("<tr>")
                    for h in sec["headers"]:
                        lines.append(f'<th style="{self.s("th")}">{html_mod.escape(h)}</th>')
                    lines.append("</tr>")
                for row in sec.get("rows", []):
                    lines.append("<tr>")
                    for cell in row:
                        lines.append(f'<td style="{self.s("td")}">{html_mod.escape(str(cell))}</td>')
                    lines.append("</tr>")
                lines.append("</table>")
                output.append("\n".join(lines))

            elif t == "divider":
                output.append(f'<hr style="{self.s("hr")}">')

            elif t == "html":
                output.append(sec.get("content", ""))

        body = "\n".join(output)
        return f'<section style="{self.s("section")}" data-tool="wechat-mp-html-gen">\n{body}\n</section>'


class HTMLStyleInjector:
    """Inject inline styles into existing HTML tags based on theme."""

    STYLE_MAP = {
        "p": "p", "h1": "h1", "h2": "h2", "h3": "h3", "h4": "h4",
        "h5": "h4", "h6": "h4", "blockquote": "blockquote",
        "ul": "ul", "ol": "ol", "li": "li", "table": "table",
        "th": "th", "td": "td", "a": "a", "img": "img",
        "strong": "strong", "b": "strong", "em": "em", "i": "em",
        "pre": "code_block", "code": "code_inline", "hr": "hr",
    }

    def __init__(self, theme_name=DEFAULT_THEME, accent=None):
        self.theme = resolve_theme(theme_name, accent)

    def s(self, tag):
        theme_key = self.STYLE_MAP.get(tag, "")
        return self.theme.get(theme_key, "")

    def convert(self, html_text):
        # For each known tag, inject style if not already present
        def inject_style(match):
            full = match.group(0)
            tag = match.group(1).lower()
            style = self.s(tag)
            if not style:
                return full
            if 'style="' in full or "style='" in full:
                return full  # don't override existing styles
            return full[:-1] + f' style="{style}">'

        result = re.sub(r"<(p|h[1-6]|blockquote|ul|ol|li|table|th|td|a|img|strong|b|em|i|pre|code|hr)(\s[^>]*)?>", inject_style, html_text, flags=re.I)

        for m in re.finditer(r"<blockquote\b[^>]*>(.*?)</blockquote>", result, flags=re.I | re.S):
            clean_len = len(re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", m.group(1))))
            if clean_len > MAX_BLOCKQUOTE_CHARS:
                print(
                    f"Warning: <blockquote> length ({clean_len} chars) exceeds {MAX_BLOCKQUOTE_CHARS}; "
                    "WeChat MP may flag it as a citation violation. Split it or replace with <section>/<p>.",
                    file=sys.stderr,
                )

        section_style = self.theme.get("section", "")
        if not result.strip().startswith("<section"):
            result = f'<section style="{section_style}" data-tool="wechat-mp-html-gen">\n{result}\n</section>'
        return result


def get_theme_styles_json(theme_name=DEFAULT_THEME, accent=None):
    """Export theme as JSON — useful when composing HTML directly."""
    theme = resolve_theme(theme_name, accent)
    return json.dumps(theme, indent=2, ensure_ascii=False)


def main():
    parser = argparse.ArgumentParser(description="Convert content to WeChat MP HTML (guoxue + accent)")
    parser.add_argument("--input", "-i", help="Input file (reads stdin if omitted)")
    parser.add_argument("--output", "-o", help="Output HTML file")
    parser.add_argument("--theme", "-t", default=DEFAULT_THEME, help="Theme name (default: guoxue)")
    parser.add_argument("--accent", help=f"Override theme accent color (default: {DEFAULT_ACCENT}, e.g. '#8b2635')")
    parser.add_argument("--format", "-f", choices=["markdown", "text", "json", "html", "auto"],
                        default="auto", help="Input format (default: auto-detect)")
    parser.add_argument("--export-theme", nargs="?", const=DEFAULT_THEME, metavar="THEME",
                        help="Export theme styles as JSON (for manual HTML composition)")
    args = parser.parse_args()

    if args.export_theme:
        print(get_theme_styles_json(args.export_theme, accent=args.accent))
        sys.exit(0)

    if args.theme not in THEMES:
        print(f"Warning: theme '{args.theme}' not found, using '{DEFAULT_THEME}'", file=sys.stderr)
        args.theme = DEFAULT_THEME

    if args.input:
        content = Path(args.input).read_text(encoding="utf-8")
    else:
        content = sys.stdin.read()

    fmt = args.format
    if fmt == "auto":
        fmt = detect_format(content)

    if fmt == "markdown":
        converter = MarkdownToMPConverter(args.theme, accent=args.accent)
    elif fmt == "text":
        converter = PlainTextToMPConverter(args.theme, accent=args.accent)
    elif fmt == "json":
        converter = JSONToMPConverter(args.theme, accent=args.accent)
    elif fmt == "html":
        converter = HTMLStyleInjector(args.theme, accent=args.accent)
    else:
        converter = MarkdownToMPConverter(args.theme, accent=args.accent)

    html_output = converter.convert(content)

    if args.output:
        Path(args.output).write_text(html_output, encoding="utf-8")
        print(json.dumps({"success": True, "output": args.output, "theme": args.theme, "accent": args.accent or DEFAULT_ACCENT, "format": fmt}))
    else:
        print(html_output)


if __name__ == "__main__":
    main()
