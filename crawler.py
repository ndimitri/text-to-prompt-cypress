#!/usr/bin/env python3
"""
Playwright Web Crawler for Cypress Test Generation
===================================================

Crawls a web page and extracts structured data compatible with PromptBuilderInput.

Usage:
    python crawler.py --url https://example.com/login --page-id login
    python crawler.py --url https://example.com/login --page-id login --output-dir output

Author: Automated Pipeline System
Version: 1.0.0
"""

import asyncio
import json
import argparse
from pathlib import Path
from typing import List, Dict, Any, Optional, Set
from playwright.async_api import async_playwright, Page, ElementHandle
from datetime import datetime
import hashlib


class WebCrawler:
    """Main crawler class using Playwright"""
    
    def __init__(self, url: str, page_id: str, output_dir: str = "output"):
        self.url = url
        self.page_id = page_id
        self.output_dir = Path(output_dir)
        self.page: Optional[Page] = None
        self.metadata = {}
        self.dom_elements = []
        self.interactions = []
        self.states = []
        self.flows = []
        self.network_requests = []
        
    async def crawl(self):
        """Main crawl method"""
        print(f"\n{'='*80}")
        print(f"CRAWLER - Page Analysis")
        print(f"{'='*80}\n")
        print(f"URL: {self.url}")
        print(f"Page ID: {self.page_id}\n")
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                viewport={'width': 1920, 'height': 1080}
            )
            
            # Setup network monitoring
            context.on("request", self._on_request)
            
            self.page = await context.new_page()
            
            print("1. Loading page...")
            await self.page.goto(self.url, wait_until='networkidle', timeout=30000)
            print("   ✓ Page loaded")
            
            # Wait a bit for dynamic content
            await asyncio.sleep(2)
            
            print("\n2. Scrolling to load lazy content...")
            await self._scroll_page()
            print("   ✓ Scrolling complete")
            
            print("\n3. Extracting metadata...")
            await self._extract_metadata()
            print(f"   ✓ Framework: {self.metadata.get('framework', 'Unknown')}")
            
            print("\n4. Extracting DOM elements...")
            await self._extract_dom()
            print(f"   ✓ Found {len(self.dom_elements)} elements")
            print(f"   ✓ Interactive: {sum(1 for e in self.dom_elements if e.get('interactive'))}")
            
            print("\n5. Detecting interactions...")
            await self._detect_interactions()
            print(f"   ✓ Found {len(self.interactions)} interactions")
            
            print("\n6. Simulating interactions and capturing states...")
            await self._capture_states()
            print(f"   ✓ Captured {len(self.states)} states")
            
            print("\n7. Detecting user flows...")
            await self._detect_flows()
            print(f"   ✓ Detected {len(self.flows)} flows")
            
            await browser.close()
        
        print("\n8. Saving JSON files...")
        self._save_files()
        print("   ✓ Files saved\n")
        
        print(f"{'='*80}")
        print(f"✓ CRAWLING COMPLETE")
        print(f"{'='*80}\n")
        
        self._print_summary()

    
    def _on_request(self, request):
        """Monitor network requests"""
        if request.resource_type in ['xhr', 'fetch']:
            self.network_requests.append({
                'method': request.method,
                'url': request.url,
                'type': request.resource_type
            })
    
    async def _scroll_page(self):
        """Scroll page to load lazy content"""
        await self.page.evaluate("""
            async () => {
                await new Promise((resolve) => {
                    let totalHeight = 0;
                    const distance = 100;
                    const timer = setInterval(() => {
                        window.scrollBy(0, distance);
                        totalHeight += distance;
                        if(totalHeight >= document.body.scrollHeight){
                            clearInterval(timer);
                            window.scrollTo(0, 0);
                            resolve();
                        }
                    }, 100);
                });
            }
        """)
        await asyncio.sleep(1)
    
    async def _extract_metadata(self):
        """Extract page metadata"""
        title = await self.page.title()
        
        # Detect framework
        framework = await self.page.evaluate("""
            () => {
                if (window.React || document.querySelector('[data-reactroot]')) return 'React';
                if (window.Vue || document.querySelector('[data-v-]')) return 'Vue';
                if (window.angular || document.querySelector('[ng-version]')) return 'Angular';
                if (window.Svelte) return 'Svelte';
                return 'Unknown';
            }
        """)
        
        # Check if dynamic
        has_scripts = await self.page.evaluate("() => document.scripts.length > 3")
        
        self.metadata = {
            "url": self.url,
            "title": title,
            "framework": framework,
            "auth_required": False,  # Could be enhanced with heuristics
            "dynamic_content": has_scripts or framework != 'Unknown'
        }
    
    async def _extract_dom(self):
        """Extract DOM elements"""
        # Interactive selectors
        selectors = [
            'button',
            'a[href]',
            'input',
            'textarea',
            'select',
            '[role="button"]',
            '[onclick]',
            '[type="submit"]',
            '[type="button"]'
        ]
        
        seen_elements = set()
        
        for selector in selectors:
            elements = await self.page.query_selector_all(selector)
            
            for element in elements:
                elem_data = await self._extract_element_data(element)
                
                if elem_data:
                    # Create unique hash to avoid duplicates
                    elem_hash = self._hash_element(elem_data)
                    
                    if elem_hash not in seen_elements:
                        seen_elements.add(elem_hash)
                        self.dom_elements.append(elem_data)
    
    async def _extract_element_data(self, element: ElementHandle) -> Optional[Dict]:
        """Extract data from a single element"""
        try:
            # Get tag name
            tag = await element.evaluate('el => el.tagName.toLowerCase()')
            
            # Check visibility
            is_visible = await element.is_visible()
            
            # Get attributes
            attrs = await element.evaluate("""
                el => {
                    const attrs = {};
                    for (let attr of el.attributes) {
                        attrs[attr.name] = attr.value;
                    }
                    return attrs;
                }
            """)
            
            # Get text content
            text = await element.text_content()
            text = text.strip() if text else None
            
            # Build selectors dictionary
            selectors = {}
            
            if attrs.get('id'):
                selectors['id'] = attrs['id']
            
            if attrs.get('class'):
                selectors['class'] = attrs['class'].split()[0] if attrs['class'] else None
            
            if attrs.get('data-testid'):
                selectors['data-testid'] = attrs['data-testid']
            
            if attrs.get('data-cy'):
                selectors['data-cy'] = attrs['data-cy']
            
            if attrs.get('aria-label'):
                selectors['aria-label'] = attrs['aria-label']
            
            if attrs.get('role'):
                selectors['role'] = attrs['role']
            
            # Determine if interactive
            interactive_tags = {'button', 'a', 'input', 'textarea', 'select'}
            is_interactive = (
                tag in interactive_tags or
                attrs.get('onclick') or
                attrs.get('role') == 'button' or
                attrs.get('type') in ['submit', 'button']
            )
            
            # Get role
            role = attrs.get('role')
            if not role:
                role_mapping = {
                    'button': 'button',
                    'a': 'link',
                    'input': 'textbox',
                    'textarea': 'textbox',
                    'select': 'combobox'
                }
                role = role_mapping.get(tag)
            
            # Get parent path
            parent_path = await element.evaluate("""
                el => {
                    let path = [];
                    let current = el.parentElement;
                    for (let i = 0; i < 3 && current; i++) {
                        path.push(current.tagName.toLowerCase());
                        current = current.parentElement;
                    }
                    return path.reverse().join(' > ');
                }
            """)
            
            # Count children
            children_count = await element.evaluate('el => el.children.length')
            
            # Filter out important attributes
            important_attrs = {}
            for key in ['type', 'placeholder', 'name', 'href', 'value']:
                if key in attrs:
                    important_attrs[key] = attrs[key]
            
            return {
                "tag": tag,
                "id": attrs.get('id'),
                "class": attrs.get('class'),
                "data-testid": attrs.get('data-testid'),
                "data-cy": attrs.get('data-cy'),
                "aria-label": attrs.get('aria-label'),
                "role": role,
                "text": text,
                "interactive": is_interactive,
                "visible": is_visible,
                "attributes": important_attrs,
                "parent_path": parent_path,
                "children_count": children_count
            }
            
        except Exception as e:
            return None
    
    def _hash_element(self, elem: Dict) -> str:
        """Create unique hash for element"""
        key = f"{elem['tag']}_{elem.get('id')}_{elem.get('text')}_{elem.get('data-testid')}"
        return hashlib.md5(key.encode()).hexdigest()
    
    async def _detect_interactions(self):
        """Detect possible interactions"""
        interaction_id = 1
        
        for elem in self.dom_elements:
            if not elem.get('interactive') or not elem.get('visible'):
                continue
            
            # Determine selector (best available)
            selector = self._get_best_selector(elem)
            selector_type = self._get_selector_type(elem)
            
            # Determine action type
            tag = elem['tag']
            elem_type = elem.get('attributes', {}).get('type', '')
            
            if tag == 'input':
                if elem_type in ['text', 'email', 'password', 'search', 'tel', 'url']:
                    action = 'type'
                    value = 'test@example.com' if elem_type == 'email' else 'test value'
                    expected = f"{elem_type.capitalize()} field filled"
                elif elem_type == 'checkbox':
                    action = 'check'
                    value = None
                    expected = "Checkbox checked"
                elif elem_type == 'radio':
                    action = 'check'
                    value = None
                    expected = "Radio selected"
                else:
                    continue
            
            elif tag == 'textarea':
                action = 'type'
                value = 'test message'
                expected = "Textarea filled"
            
            elif tag == 'select':
                action = 'select'
                value = 'first-option'
                expected = "Option selected"
            
            elif tag in ['button', 'a'] or elem.get('role') == 'button':
                action = 'click'
                value = None
                
                # Infer expected outcome from text or context
                text = elem.get('text', '').lower()
                if any(word in text for word in ['submit', 'login', 'sign in', 'log in']):
                    expected = "Form submission, possible navigation"
                elif any(word in text for word in ['cancel', 'close']):
                    expected = "Action cancelled, modal closed"
                elif any(word in text for word in ['save', 'update']):
                    expected = "Data saved"
                else:
                    expected = f"Action triggered on {elem.get('text', 'element')}"
            
            else:
                continue
            
            interaction = {
                "id": f"int_{interaction_id:03d}",
                "selector": selector,
                "selector_type": selector_type,
                "action": action,
                "value": value,
                "expected": expected,
                "preconditions": [],
                "verified": True,
                "risk": "low"
            }
            
            self.interactions.append(interaction)
            interaction_id += 1
    
    def _get_best_selector(self, elem: Dict) -> str:
        """Get best available selector"""
        if elem.get('data-testid'):
            return f"[data-testid='{elem['data-testid']}']"
        if elem.get('data-cy'):
            return f"[data-cy='{elem['data-cy']}']"
        if elem.get('id'):
            return f"#{elem['id']}"
        if elem.get('aria-label'):
            return f"[aria-label='{elem['aria-label']}']"
        if elem.get('role'):
            return f"[role='{elem['role']}']"
        if elem.get('class'):
            classes = elem['class'].split()
            if classes:
                return f".{classes[0]}"
        return elem['tag']
    
    def _get_selector_type(self, elem: Dict) -> str:
        """Get selector type"""
        if elem.get('data-testid'):
            return 'data-testid'
        if elem.get('data-cy'):
            return 'data-cy'
        if elem.get('id'):
            return 'id'
        if elem.get('aria-label'):
            return 'aria-label'
        if elem.get('role'):
            return 'role'
        if elem.get('class'):
            return 'class'
        return 'tag'
    
    async def _capture_states(self):
        """Capture dynamic states by simulating interactions"""
        state_id = 1
        
        # Capture initial state
        initial_url = self.page.url
        
        # Try a few safe interactions
        click_interactions = [i for i in self.interactions if i['action'] == 'click'][:3]
        
        for interaction in click_interactions:
            try:
                # Clear network log
                self.network_requests.clear()
                
                # Try to find and click element
                element = await self.page.query_selector(interaction['selector'])
                
                if element and await element.is_visible():
                    # Get URL before click
                    url_before = self.page.url
                    
                    # Click with timeout
                    await element.click(timeout=2000)
                    
                    # Wait a bit
                    await asyncio.sleep(1)
                    
                    # Get URL after
                    url_after = self.page.url
                    
                    # Check for changes
                    url_changed = url_before != url_after
                    has_network = len(self.network_requests) > 0
                    
                    if url_changed or has_network:
                        state = {
                            "id": f"state_{state_id:03d}",
                            "trigger": f"click on {interaction['selector']}",
                            "changes": [],
                            "removed_elements": [],
                            "visibility_changes": {},
                            "url_change": url_after if url_changed else None,
                            "network": [f"{r['method']} {r['url']}" for r in self.network_requests[:3]],
                            "timing_ms": 100
                        }
                        
                        if url_changed:
                            state['changes'].append(f"Navigation to {url_after}")
                        if has_network:
                            state['changes'].append(f"{len(self.network_requests)} network requests")
                        
                        self.states.append(state)
                        state_id += 1
                        
                        # Go back if URL changed
                        if url_changed:
                            await self.page.goto(initial_url, wait_until='networkidle')
                            await asyncio.sleep(1)
            
            except Exception:
                continue
    
    async def _detect_flows(self):
        """Detect user flows based on interactions"""
        flow_id = 1
        
        # Group interactions by type
        type_interactions = [i for i in self.interactions if i['action'] == 'type']
        click_interactions = [i for i in self.interactions if i['action'] == 'click']
        
        # Detect authentication flow
        email_field = next((i for i in type_interactions if 'email' in i['selector'].lower() or 'email' in i.get('value', '').lower()), None)
        password_field = next((i for i in type_interactions if 'password' in i['selector'].lower()), None)
        submit_button = next((i for i in click_interactions if any(word in i.get('expected', '').lower() for word in ['submit', 'login', 'sign in'])), None)
        
        if email_field and password_field and submit_button:
            self.flows.append({
                "id": f"flow_{flow_id:03d}",
                "type": "authentication",
                "name": "Login Flow",
                "description": "User authentication with email and password",
                "step_ids": [email_field['id'], password_field['id'], submit_button['id']],
                "entry": self.url,
                "exit": "User authenticated",
                "expected_states": [s['id'] for s in self.states if 'navigation' in s.get('changes', [''])[0].lower()][:1]
            })
            flow_id += 1
        
                # 🔥 FALLBACK FLOW (CRITICAL FIX)
        if not self.flows and self.interactions:
            self.flows.append({
                "id": f"flow_{flow_id:03d}",
                "type": "generic",
                "name": "Auto Generated Interaction Flow",
                "description": "Automatically generated flow from detected interactions",
                "step_ids": [i['id'] for i in self.interactions],
                "entry": self.url,
                "exit": "Interactions executed",
                "expected_states": []
            })
        
        # Detect form submission flow
        if len(type_interactions) >= 1 and len(click_interactions) >= 1:
            # Find submit button
            submit = next((i for i in click_interactions if 'submit' in i.get('expected', '').lower()), None)
            
            if submit and len(type_interactions) > 0:
                self.flows.append({
                    "id": f"flow_{flow_id:03d}",
                    "type": "form_submission",
                    "name": "Form Submission",
                    "description": "Fill and submit form",
                    "step_ids": [i['id'] for i in type_interactions[:3]] + [submit['id']],
                    "entry": self.url,
                    "exit": "Form submitted",
                    "expected_states": [s['id'] for s in self.states if s.get('network')][:1]
                })
                flow_id += 1
        
        # Detect navigation flow
        nav_clicks = [i for i in click_interactions if 'navigation' in i.get('expected', '').lower() or i.get('selector', '').startswith('a')]
        
        if nav_clicks:
            for nav_click in nav_clicks[:2]:
                self.flows.append({
                    "id": f"flow_{flow_id:03d}",
                    "type": "navigation",
                    "name": f"Navigation - {nav_click.get('expected', 'Link')}",
                    "description": "Navigate to another page",
                    "step_ids": [nav_click['id']],
                    "entry": self.url,
                    "exit": "New page loaded",
                    "expected_states": [s['id'] for s in self.states if s.get('url_change')][:1]
                })
                flow_id += 1
    
    def _save_files(self):
        """Save all JSON files"""
        self.output_dir.mkdir(exist_ok=True)
        
        files = {
            f"{self.page_id}_metadata.json": self.metadata,
            f"{self.page_id}_dom.json": {"elements": self.dom_elements},
            f"{self.page_id}_states.json": {"states": self.states},
            f"{self.page_id}_interactions.json": {"interactions": self.interactions},
            f"{self.page_id}_flows.json": {"flows": self.flows}
        }
        
        for filename, data in files.items():
            filepath = self.output_dir / filename
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            print(f"   ✓ {filename}")
    
    def _print_summary(self):
        """Print summary of crawled data"""
        print(f"Summary:")
        print(f"  URL: {self.url}")
        print(f"  Framework: {self.metadata.get('framework', 'Unknown')}")
        print(f"  Elements: {len(self.dom_elements)}")
        print(f"  Interactive: {sum(1 for e in self.dom_elements if e.get('interactive'))}")
        print(f"  Interactions: {len(self.interactions)}")
        print(f"  States: {len(self.states)}")
        print(f"  Flows: {len(self.flows)}")
        print(f"\nFiles saved to: {self.output_dir}/")
        print(f"  - {self.page_id}_metadata.json")
        print(f"  - {self.page_id}_dom.json")
        print(f"  - {self.page_id}_states.json")
        print(f"  - {self.page_id}_interactions.json")
        print(f"  - {self.page_id}_flows.json")


async def main():
    parser = argparse.ArgumentParser(
        description="Playwright Web Crawler for Cypress Test Generation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python crawler.py --url https://example.com/login --page-id login
  python crawler.py --url https://example.com/signup --page-id signup --output-dir data
        """
    )
    
    parser.add_argument('--url', type=str, required=True, help='URL to crawl')
    parser.add_argument('--page-id', type=str, required=True, help='Page identifier')
    parser.add_argument('--output-dir', type=str, default='output', help='Output directory for JSON files')
    
    args = parser.parse_args()
    
    crawler = WebCrawler(args.url, args.page_id, args.output_dir)
    await crawler.crawl()


if __name__ == '__main__':
    asyncio.run(main())
