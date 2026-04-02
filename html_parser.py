"""
HTML parsing and pruning for efficient LLM analysis.
Extracts interactive elements and builds a structured page representation.
"""
import re
import json
from typing import Dict, List, Optional, Set
from html.parser import HTMLParser
from bs4 import BeautifulSoup
from models import InteractiveElement, PageIR, Selector
from config import HTML_PRUNE_ELEMENTS, PRESERVE_ATTRS


class HTMLPruner:
    """Prunes HTML to remove non-essential elements while preserving structure."""

    @staticmethod
    def prune_html(html: str) -> str:
        """Remove scripts, styles, SVGs, and other non-essential elements."""
        soup = BeautifulSoup(html, "lxml")

        # Remove script and style elements
        for element in HTML_PRUNE_ELEMENTS:
            for tag in soup.find_all(element):
                tag.decompose()

        # Remove empty text nodes (NavigableString doesn't have decompose, use extract)
        for tag in soup.find_all(string=lambda text: isinstance(text, str) and not text.strip()):
            if tag.parent and tag.parent.name not in ["pre", "code"]:
                tag.extract()

        # Remove comments
        for comment in soup.find_all(string=lambda text: isinstance(text, str) and text.startswith("<!--")):
            comment.extract()

        return str(soup)

    @staticmethod
    def simplify_attributes(element, preserve_attrs: Set[str] = None) -> Dict[str, str]:
        """Keep only essential attributes."""
        if preserve_attrs is None:
            preserve_attrs = PRESERVE_ATTRS

        simplified = {}
        if hasattr(element, "attrs"):
            for attr, value in element.attrs.items():
                if attr in preserve_attrs:
                    if isinstance(value, list):
                        simplified[attr] = " ".join(value)
                    else:
                        simplified[attr] = str(value)

        return simplified


class InteractiveElementExtractor:
    """Extracts interactive elements from HTML."""

    INTERACTIVE_TAGS = {"button", "a", "input", "select", "textarea", "form"}

    def __init__(self):
        self.elements: List[InteractiveElement] = []
        self.element_counter = 0

    def extract_elements(self, html: str) -> List[InteractiveElement]:
        """Extract all interactive elements from HTML."""
        soup = BeautifulSoup(html, "lxml")
        self.elements = []
        self.element_counter = 0

        # Find all interactive elements
        for tag_name in self.INTERACTIVE_TAGS:
            for element in soup.find_all(tag_name):
                interactive = self._parse_element(element)
                if interactive:
                    self.elements.append(interactive)

        return self.elements

    def _parse_element(self, element) -> Optional[InteractiveElement]:
        """Parse a single element into an InteractiveElement."""
        tag = element.name
        self.element_counter += 1
        element_id = f"elem_{self.element_counter}"

        # Build CSS selector
        selector = self._build_selector(element)

        # Extract common attributes
        attrs = HTMLPruner.simplify_attributes(element)
        text = self._extract_text(element)
        placeholder = attrs.get("placeholder")
        value = attrs.get("value")
        aria_label = attrs.get("aria-label")
        elem_type = attrs.get("type")

        # Check if element is visible (simplified check)
        visible = self._is_visible(element)

        # Extract options for select elements
        options = []
        if tag == "select":
            for option in element.find_all("option"):
                option_text = option.get_text(strip=True)
                if option_text:
                    options.append(option_text)

        return InteractiveElement(
            element_id=element_id,
            tag=tag,
            selector=selector,
            text=text if text else None,
            placeholder=placeholder,
            value=value,
            aria_label=aria_label,
            type=elem_type,
            options=options if options else None,
            visible=visible,
        )

    def _build_selector(self, element) -> Selector:
        """Build a CSS selector for the element."""
        # Prefer ID
        elem_id = element.get("id")
        if elem_id:
            return Selector(type="css", value=f"#{elem_id}")

        # Prefer data-testid
        data_testid = element.get("data-testid")
        if data_testid:
            return Selector(type="css", value=f"[data-testid='{data_testid}']")

        # Use name if available
        name = element.get("name")
        if name:
            tag = element.name
            return Selector(type="css", value=f"{tag}[name='{name}']")

        # Use class if available
        classes = element.get("class", [])
        if classes:
            class_str = ".".join(classes) if isinstance(classes, list) else classes
            tag = element.name
            return Selector(type="css", value=f"{tag}.{class_str}")

        # Fallback: use tag with position
        tag = element.name
        parent = element.parent
        if parent:
            index = list(parent.children).index(element)
            return Selector(type="css", value=f"{tag}:nth-child({index + 1})")

        return Selector(type="css", value=tag)

    def _extract_text(self, element) -> Optional[str]:
        """Extract visible text from the element."""
        text = element.get_text(strip=True)
        if text and len(text) < 200:  # Avoid very long texts
            return text[:200]
        return None

    def _is_visible(self, element) -> bool:
        """Check if element is likely visible (simplified)."""
        # Check for display:none in style
        style = element.get("style", "")
        if "display:none" in style.replace(" ", ""):
            return False

        # Check for hidden attribute
        if element.get("hidden") is not None:
            return False

        # Check for aria-hidden
        if element.get("aria-hidden") == "true":
            return False

        return True


class PageAnalyzer:
    """Analyzes page structure and builds intermediate representation."""

    def analyze(self, html: str, url: str) -> PageIR:
        """Analyze HTML and return structured page representation."""
        # Prune HTML first
        pruned_html = HTMLPruner.prune_html(html)

        # Extract elements
        extractor = InteractiveElementExtractor()
        elements = extractor.extract_elements(pruned_html)

        # Parse with BeautifulSoup for additional info
        soup = BeautifulSoup(pruned_html, "lxml")

        # Extract title
        title_tag = soup.find("title")
        title = title_tag.get_text(strip=True) if title_tag else None

        # Extract main text content
        text_content = self._extract_main_text(soup)

        # Categorize elements
        buttons = [e for e in elements if e.tag == "button"]
        inputs = [e for e in elements if e.tag == "input"]
        selects = [e for e in elements if e.tag == "select"]
        links = [e for e in elements if e.tag == "a"]

        # Extract forms
        forms = self._extract_forms(soup)

        return PageIR(
            url=url,
            title=title,
            interactive_elements=elements,
            text_content=text_content,
            buttons=buttons,
            inputs=inputs,
            selects=selects,
            links=links,
            forms=forms,
        )

    def _extract_main_text(self, soup) -> str:
        """Extract main text content from the page."""
        # Remove script and style
        for tag in soup(["script", "style"]):
            tag.decompose()

        text = soup.get_text(separator=" ", strip=True)

        # Clean up whitespace
        text = re.sub(r'\s+', ' ', text)

        # Truncate if too long
        if len(text) > 5000:
            text = text[:5000] + "..."

        return text

    def _extract_forms(self, soup) -> List[Dict]:
        """Extract form information."""
        forms = []

        for form in soup.find_all("form"):
            form_info = {
                "id": form.get("id"),
                "name": form.get("name"),
                "action": form.get("action"),
                "method": form.get("method", "GET").upper(),
                "fields": [],
            }

            # Extract form fields
            for input_tag in form.find_all(["input", "select", "textarea"]):
                field = {
                    "name": input_tag.get("name"),
                    "type": input_tag.get("type"),
                    "required": input_tag.get("required") is not None,
                }
                form_info["fields"].append(field)

            forms.append(form_info)

        return forms


def format_elements_for_prompt(elements: List[InteractiveElement]) -> str:
    """Format interactive elements compactly for LLM consumption.
    Uses a dense format to fit more elements in the context window while
    keeping all info the LLM needs to generate correct selectors.
    """
    if not elements:
        return "No interactive elements found on this page."

    lines = []
    for i, elem in enumerate(elements, 1):
        # Build a compact one-line description
        parts = [f"[{i}]"]
        parts.append(elem.tag.upper())

        # Type info for inputs
        if elem.type:
            parts.append(f"type={elem.type}")

        # The selector (most critical piece)
        parts.append(f'sel="{elem.selector.value}"')

        # Identifying info
        if elem.text:
            parts.append(f'text="{elem.text[:80]}"')
        if elem.placeholder:
            parts.append(f'placeholder="{elem.placeholder}"')
        if elem.aria_label:
            parts.append(f'aria="{elem.aria_label}"')
        if elem.value:
            parts.append(f'value="{elem.value[:50]}"')
        if elem.options:
            opts = ", ".join(elem.options[:8])
            parts.append(f'options=[{opts}]')
        if not elem.visible:
            parts.append("HIDDEN")

        lines.append(" | ".join(parts))

    return "\n".join(lines)
