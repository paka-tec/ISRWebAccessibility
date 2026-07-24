#!/usr/bin/env python3
"""Static accessibility scan for HTML files — ת"י 5568 / WCAG 2.1 AA quick checks.

Usage:
    python3 static_check.py <file-or-directory> [more paths...]

Scans .html/.htm files (directories recursively, skipping node_modules/.git/vendor)
using only the Python standard library. Catches the most common machine-detectable
violations. A clean result does NOT mean the site is compliant — rendered checks
(axe_audit.mjs) and the manual checklist are still required. External CSS files are
NOT scanned: contrast and focus styles defined there need the rendered audit.

Exit code: 0 = no errors found, 1 = errors found, 2 = usage error.
"""

import sys
import re
from pathlib import Path
from html.parser import HTMLParser

ERROR, WARN = "ERROR", "WARN"
VAGUE_LINK_TEXT = {"click here", "read more", "here", "more",
                   "לחץ כאן", "לחצו כאן", "קרא עוד", "קראו עוד", "כאן", "עוד"}
SKIP_DIRS = {"node_modules", ".git", "vendor", "__pycache__"}


class A11yParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.issues = []          # (line, level, code, message)
        self.html_attrs = None
        self.in_head = False
        self.svg_depth = 0
        self.title_depth = False
        self.title_text = ""
        self.has_title = False
        self.headings = []        # (line, level)
        self.ids = {}             # id -> [lines]
        self.labels_for = set()
        self.label_depth = 0
        self.inputs = []          # (line, attrs) fields lacking labels
        self.stack = []           # open interactive elements: [tag, line, attrs, text, named_by_img]
        self.has_main = False
        self.link_count = 0
        self.early_fragment_links = []   # (line, target-id) among first links on page
        self.aria_ref_attrs = []  # (line, attr, ids)

    def _issue(self, level, code, msg, line=None):
        self.issues.append((line or self.getpos()[0], level, code, msg))

    # -- helpers -------------------------------------------------------------
    @staticmethod
    def _int(value):
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _interactive_anchor(a):
        return "href" in a or a.get("role") in ("button", "link") or a.get("tabindex") is not None

    # -- parser hooks --------------------------------------------------------
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        line = self.getpos()[0]

        if tag == "html" and self.html_attrs is None:
            self.html_attrs = (line, a)
        elif tag == "head":
            self.in_head = True
        elif tag == "svg":
            self.svg_depth += 1
        elif tag == "title" and self.in_head and not self.svg_depth:
            self.title_depth = True
        elif tag == "main" or a.get("role") == "main":
            self.has_main = True
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.headings.append((line, int(tag[1])))
        elif tag == "img":
            if "alt" not in a:
                self._issue(ERROR, "img-alt", "<img> without alt attribute (use alt=\"\" if decorative)")
            elif self.stack and (a.get("alt") or "").strip():
                self.stack[-1][4] = True  # innermost open link/button is named by this image
        elif tag == "label":
            self.label_depth += 1
            if a.get("for"):
                self.labels_for.add(a["for"])
        elif tag in ("input", "select", "textarea"):
            itype = a.get("type", "text").lower() if tag == "input" else ""
            if itype == "image" and not (a.get("alt") or "").strip():
                self._issue(ERROR, "input-image-alt", 'input type="image" without alt')
            elif itype not in ("hidden", "submit", "button", "image", "reset"):
                labelled = (
                    self.label_depth > 0
                    or (a.get("aria-label") or "").strip()
                    or a.get("aria-labelledby")
                    or (a.get("id") and a["id"] in self.labels_for)
                    or a.get("title")
                )
                if not labelled:
                    self.inputs.append((line, a))
        elif tag == "iframe":
            if not (a.get("title") or "").strip():
                self._issue(ERROR, "iframe-title", "<iframe> without title attribute")
        elif tag in ("a", "button"):
            interactive = tag == "button" or self._interactive_anchor(a)
            if interactive:
                self.stack.append([tag, line, a, "", False])
            if tag == "a":
                self.link_count += 1
                href = a.get("href", "")
                if self.link_count <= 3 and href.startswith("#") and len(href) > 1:
                    self.early_fragment_links.append((line, href[1:]))
        elif tag in ("video", "audio"):
            if "autoplay" in a and "muted" not in a and "controls" not in a:
                self._issue(ERROR, "autoplay", f"<{tag}> autoplays without controls — must be stoppable")
            if tag == "video":
                self._issue(WARN, "video-captions",
                            "<video> found — verify captions (<track kind=\"captions\">) and audio description / text alternative exist")
        elif tag in ("marquee", "blink"):
            self._issue(ERROR, "moving-content", f"<{tag}> is not accessible — remove it")
        elif tag == "meta" and a.get("name", "").lower() == "viewport":
            content = (a.get("content") or "").lower().replace(" ", "")
            if "user-scalable=no" in content:
                self._issue(ERROR, "viewport-zoom", "viewport has user-scalable=no — users must be able to zoom to 200%")
            m = re.search(r"maximum-scale=([\d.]+)", content)
            if m:
                scale = float(m.group(1)) if m.group(1).replace(".", "", 1).isdigit() else None
                if scale is not None and scale < 2:
                    self._issue(ERROR, "viewport-zoom",
                                f"viewport maximum-scale={m.group(1)} blocks zooming to 200%")

        # generic attribute checks
        if a.get("id"):
            self.ids.setdefault(a["id"], []).append(line)
        ti = self._int(a.get("tabindex"))
        if ti is not None and ti > 0:
            self._issue(WARN, "tabindex-positive", f"tabindex={ti} — positive tabindex breaks natural focus order")
        if "onclick" in a and tag in ("div", "span", "li", "td", "img"):
            if not (a.get("role") in ("button", "link") and a.get("tabindex") is not None):
                self._issue(ERROR, "click-nonsemantic",
                            f"onclick on <{tag}> — use <button>/<a>, or add role + tabindex + keyboard handler")
        style = (a.get("style") or "").lower().replace(" ", "")
        if "outline:none" in style or "outline:0" in style:
            self._issue(WARN, "focus-outline", "outline:none inline — ensure a visible :focus-visible replacement exists")
        for ref in ("aria-labelledby", "aria-describedby", "aria-controls"):
            if a.get(ref):
                self.aria_ref_attrs.append((line, ref, a[ref].split()))
        if a.get("href", "").startswith("javascript:"):
            self._issue(WARN, "href-js", 'href="javascript:..." — use a <button>')

    def handle_endtag(self, tag):
        if tag == "head":
            self.in_head = False
        elif tag == "svg" and self.svg_depth:
            self.svg_depth -= 1
        elif tag == "title":
            self.title_depth = False
            if self.title_text.strip():
                self.has_title = True
        elif tag == "label" and self.label_depth:
            self.label_depth -= 1
        elif tag in ("a", "button"):
            for i in range(len(self.stack) - 1, -1, -1):
                if self.stack[i][0] == tag:
                    t, line, a, text, named_by_img = self.stack.pop(i)
                    name = (text.strip() or (a.get("aria-label") or "").strip()
                            or a.get("aria-labelledby") or (a.get("title") or "").strip()
                            or named_by_img)
                    if not name:
                        self._issue(ERROR, "empty-control",
                                    f"<{t}> with no accessible name (no text, aria-label, or img alt)", line)
                    elif text.strip().lower() in VAGUE_LINK_TEXT:
                        self._issue(WARN, "vague-link",
                                    f'"{text.strip()}" — link text should be meaningful out of context', line)
                    break

    def handle_data(self, data):
        if self.title_depth:
            self.title_text += data
        for el in self.stack:
            el[3] += data

    # -- document-level checks ----------------------------------------------
    def finish(self, source_text):
        if self.html_attrs is None:
            self._issue(WARN, "fragment", "No <html> tag — scanned as fragment (lang/dir/title checks skipped)", 1)
        else:
            line, a = self.html_attrs
            lang = (a.get("lang") or "").strip().lower()
            if not lang:
                self._issue(ERROR, "html-lang", "<html> missing lang attribute", line)
            elif lang.startswith(("he", "iw")) and (a.get("dir") or "").lower() != "rtl":
                self._issue(ERROR, "html-dir", 'Hebrew page without dir="rtl" on <html>', line)
            if not self.has_title:
                self._issue(ERROR, "page-title", "Missing or empty <title> in <head>", line)
            if not self.has_main:
                self._issue(WARN, "landmark-main", "No <main> landmark found", line)
            if self.early_fragment_links:
                for l, target in self.early_fragment_links:
                    if target not in self.ids:
                        self._issue(ERROR, "skip-link-target",
                                    f'skip link points to "#{target}" but no element has that id', l)
            else:
                self._issue(WARN, "skip-link",
                            "No skip link found near top of page (first focusable should jump to main content)", 1)

        h1s = [(l, lv) for l, lv in self.headings if lv == 1]
        if self.headings and not h1s:
            self._issue(WARN, "no-h1", "No <h1> on page", self.headings[0][0])
        if len(h1s) > 1:
            self._issue(WARN, "multiple-h1", f"{len(h1s)} <h1> elements — one is recommended", h1s[1][0])
        prev = 0
        for l, lv in self.headings:
            if prev and lv > prev + 1:
                self._issue(WARN, "heading-skip",
                            f"Heading level skipped: h{prev} followed by h{lv} (best practice — verify structure is meaningful)", l)
            prev = lv

        for i, lines in self.ids.items():
            if len(lines) > 1:
                self._issue(ERROR, "dup-id",
                            f'Duplicate id="{i}" (lines {lines}) — breaks label/ARIA references', lines[1])
        for line, a in self.inputs:
            self._issue(ERROR, "input-label", f"<{a.get('type', 'input')}> form field without an associated label", line)
        for line, ref, targets in self.aria_ref_attrs:
            for t in targets:
                if t and t not in self.ids:
                    self._issue(ERROR, "aria-ref", f'{ref} points to missing id "{t}"', line)

        # focus-outline heuristic — only inside <style> blocks (inline handled above)
        for sm in re.finditer(r"<style\b[^>]*>(.*?)</style>", source_text, re.S | re.I):
            for m in re.finditer(r"outline\s*:\s*(none|0)[\s;}]", sm.group(1)):
                ln = source_text[: sm.start(1) + m.start()].count("\n") + 1
                self._issue(WARN, "focus-outline",
                            "outline:none/0 in <style> — ensure a visible focus indicator remains", ln)


def scan_file(path):
    text = path.read_text(encoding="utf-8", errors="replace")
    p = A11yParser()
    # pre-collect label for= so labels declared after their inputs still count
    for m in re.finditer(r'<label[^>]*\bfor\s*=\s*["\']([^"\']+)["\']', text, re.I):
        p.labels_for.add(m.group(1))
    p.feed(text)
    p.close()
    p.finish(text)
    return sorted(p.issues)


def collect_files(args):
    files = []
    for arg in args:
        pth = Path(arg)
        if pth.is_dir():
            for f in sorted(pth.rglob("*")):
                if (f.is_file() and f.suffix.lower() in (".html", ".htm")
                        and not (SKIP_DIRS & set(part.name for part in f.parents))):
                    files.append(f)
        elif pth.is_file():
            files.append(pth)
        else:
            return None, f"not found: {arg}"
    return files, None


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    files, err = collect_files(argv)
    if err:
        print(err)
        return 2
    if not files:
        print("No HTML files found.")
        return 2
    total_err = total_warn = 0
    for f in files:
        issues = scan_file(f)
        errs = [i for i in issues if i[1] == ERROR]
        warns = [i for i in issues if i[1] == WARN]
        total_err += len(errs)
        total_warn += len(warns)
        status = "OK" if not issues else f"{len(errs)} errors, {len(warns)} warnings"
        print(f"\n=== {f} — {status}")
        for line, level, code, msg in issues:
            print(f"  {f}:{line} [{level}/{code}] {msg}")
    print(f"\nTotal: {total_err} errors, {total_warn} warnings in {len(files)} file(s).")
    print("Reminder: static scan only — external CSS was not scanned. Run axe_audit.mjs")
    print("(rendered checks: contrast, ARIA) and the manual checklist before claiming conformance.")
    return 1 if total_err else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
