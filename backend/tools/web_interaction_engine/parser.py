"""
DOM Parser
===========
Ingests raw, massive HTML DOMs from Playwright and reduces them into a tight, 
structured payload (`ParsedPage`) containing only actionable nodes.
"""
import logging
from bs4 import BeautifulSoup

from tools.web_interaction_engine.schemas import ParsedPage, FormSchema, FormField

logger = logging.getLogger(__name__)

def parse_html(html: str, url: str) -> ParsedPage:
    """
    Extract title, main buttons, links, and forms into a structured Pydantic object.
    Destroys irrelevant visual noise (svg, styles, scripts) to preserve LLM token context.
    """
    soup = BeautifulSoup(html, "html.parser")
    
    # Clean noise
    for element in soup(["script", "style", "svg", "img", "iframe", "noscript", "meta"]):
        element.decompose()
        
    page_title = soup.title.string.strip() if soup.title and soup.title.string else ""
    
    # ── 1. Scrape Primary Action Buttons ──
    buttons = []
    for btn in soup.find_all(["button", "a"], class_=True):
        text = btn.get_text(strip=True)
        if text and len(text) < 30:
            # Heuristic: Important buttons usually have distinct classes 
            # or aria labels, but for now we just capture text
            if btn.name == "button" or (btn.name == "a" and btn.get('role') == 'button'):
                buttons.append(text)
    
    # Deduplicate and limit
    buttons = list(set(buttons))[:15]
    
    # ── 2. Scrape Navigation Links ──
    links = []
    for a in soup.find_all("a", href=True):
        text = a.get_text(strip=True)
        # Avoid enormous links or empty links
        if text and 3 < len(text) < 60:
            links.append(f"{text} -> {a['href'][:50]}")
    links = list(set(links))[:20]
    
    # ── 3. Deep Form Parsing ──
    forms = []
    for form_idx, form_tag in enumerate(soup.find_all("form")):
        fields = []
        # Find inputs
        for input_tag in form_tag.find_all(["input", "select", "textarea"]):
            # Skip hidden tracking tokens
            i_type = input_tag.get("type", "text")
            if i_type in ["hidden", "submit", "button"]:
                continue
                
            name = input_tag.get("name", input_tag.get("id", "unknown"))
            is_required = bool(input_tag.get("required"))
            
            # Attempt to find the associated label
            label = ""
            if input_tag.get("id"):
                label_tag = soup.find("label", {"for": input_tag.get("id")})
                if label_tag:
                    label = label_tag.get_text(strip=True)
            if not label:
                label = input_tag.get("placeholder", "")
                
            options = []
            if input_tag.name == "select":
                for opt in input_tag.find_all("option"):
                    opt_text = opt.get_text(strip=True)
                    if opt_text:
                        options.append(opt_text)
                        
            fields.append(FormField(
                name=name,
                field_type=i_type,
                label=label,
                is_required=is_required,
                options=options[:10]  # Cap massive dropdowns (e.g. lists of all countries)
            ))
            
        # Find the submit button for this specific form
        submit_btn_text = ""
        submit_btn = form_tag.find(["button", "input"], type="submit")
        if submit_btn:
            submit_btn_text = submit_btn.get("value", submit_btn.get_text(strip=True))
            
        if fields:
            forms.append(FormSchema(
                form_id=form_tag.get("id", f"form_{form_idx}"),
                submit_button=submit_btn_text,
                fields=fields
            ))
            
    # Compile text for semantic context
    raw_text = soup.get_text(separator=" ", strip=True)
    if len(raw_text) > 4000:
        raw_text = raw_text[:4000]

    logger.info("Parsed URL %s: found %d forms, %d buttons, %d links", url, len(forms), len(buttons), len(links))
    
    return ParsedPage(
        url=url,
        page_title=page_title,
        primary_actions=buttons,
        navigation_links=links,
        forms=forms,
        raw_text=raw_text
    )
