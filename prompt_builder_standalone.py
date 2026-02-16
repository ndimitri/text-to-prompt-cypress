#!/usr/bin/env python3
"""
Prompt Builder - Version Standalone (Tout-en-Un)
================================================

Script complet qui génère des prompts parfaits pour Claude AI
pour créer des tests Cypress sans hallucinations.

USAGE:
    python prompt_builder_standalone.py --demo
    python prompt_builder_standalone.py --pipeline-dir output/ --page-id ma_page --output prompt.txt

Auteur: Prompt Builder Team
Version: 1.0.0
"""

import json
import argparse
import sys
from pathlib import Path
from typing import List, Dict, Optional, Set, Any
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict
from datetime import datetime


# ============================================================================
# SECTION 1 : DATA STRUCTURES
# ============================================================================

class SelectorType(Enum):
    ID = "id"
    CLASS = "class"
    DATA_TESTID = "data-testid"
    DATA_CY = "data-cy"
    ARIA_LABEL = "aria-label"
    ROLE = "role"
    TAG = "tag"
    TEXT_CONTENT = "text"
    CUSTOM = "custom"


class InteractionType(Enum):
    CLICK = "click"
    TYPE = "type"
    HOVER = "hover"
    SELECT = "select"
    CHECK = "check"
    UNCHECK = "uncheck"
    FOCUS = "focus"
    BLUR = "blur"
    SCROLL = "scroll"


class FlowType(Enum):
    AUTHENTICATION = "authentication"
    FORM_SUBMISSION = "form_submission"
    NAVIGATION = "navigation"
    SEARCH = "search"
    CHECKOUT = "checkout"
    CRUD = "crud"
    MULTI_STEP = "multi_step"
    CONDITIONAL = "conditional"


@dataclass
class DOMElement:
    tag: str
    selectors: Dict[str, str]
    text_content: Optional[str] = None
    attributes: Dict[str, str] = field(default_factory=dict)
    role: Optional[str] = None
    interactive: bool = False
    visible: bool = True
    parent_path: Optional[str] = None
    children_count: int = 0
    
    def get_best_selector(self):
        priority = ["data-cy", "data-testid", "id", "aria-label", "role", "class"]
        for sel_type in priority:
            if sel_type in self.selectors:
                return (sel_type, self.selectors[sel_type])
        return ("tag", self.tag)


@dataclass
class DynamicState:
    state_id: str
    trigger: str
    dom_changes: List[str]
    new_elements: List[DOMElement]
    removed_elements: List[str]
    visible_changes: Dict[str, bool]
    url_change: Optional[str] = None
    network_requests: List[str] = field(default_factory=list)
    timing_ms: Optional[int] = None


@dataclass
class SafeInteraction:
    interaction_id: str
    element_selector: str
    selector_type: str
    interaction_type: InteractionType
    expected_outcome: str
    preconditions: List[str] = field(default_factory=list)
    value: Optional[str] = None
    verified: bool = True
    risk_level: str = "low"


@dataclass
class DetectedFlow:
    flow_id: str
    flow_type: FlowType
    name: str
    description: str
    steps: List[SafeInteraction]
    entry_point: str
    exit_criteria: str
    expected_states: List[str]
    business_value: Optional[str] = None


@dataclass
class PageMetadata:
    url: str
    page_title: Optional[str] = None
    page_purpose: Optional[str] = None
    user_role: Optional[str] = None
    business_context: Optional[str] = None
    framework: Optional[str] = None
    authentication_required: bool = False
    dynamic_content: bool = False


@dataclass
class PromptBuilderInput:
    metadata: PageMetadata
    dom_elements: List[DOMElement]
    dynamic_states: List[DynamicState]
    safe_interactions: List[SafeInteraction]
    detected_flows: List[DetectedFlow]
    
    def validate(self):
        errors = []
        if not self.metadata.url:
            errors.append("URL is required")
        if not self.dom_elements:
            errors.append("DOM elements list is empty")
        return (len(errors) == 0, errors)


# ============================================================================
# SECTION 2 : ADAPTATEURS
# ============================================================================

def adapt_metadata(data: Dict) -> PageMetadata:
    return PageMetadata(
        url=data.get('url', ''),
        page_title=data.get('title'),
        page_purpose=data.get('purpose'),
        user_role=data.get('user_role'),
        business_context=data.get('business_context'),
        framework=data.get('framework'),
        authentication_required=data.get('auth_required', False),
        dynamic_content=data.get('dynamic_content', False),
    )


def adapt_dom(data: Dict) -> List[DOMElement]:
    elements = []
    for elem_data in data.get('elements', []):
        selectors = {}
        for key in ['id', 'class', 'data-testid', 'data-cy', 'aria-label', 'role']:
            if key in elem_data and elem_data[key]:
                selectors[key] = elem_data[key]
        
        element = DOMElement(
            tag=elem_data.get('tag', 'div'),
            selectors=selectors,
            text_content=elem_data.get('text'),
            attributes=elem_data.get('attributes', {}),
            role=elem_data.get('role'),
            interactive=elem_data.get('interactive', False),
            visible=elem_data.get('visible', True),
            parent_path=elem_data.get('parent_path'),
            children_count=elem_data.get('children_count', 0),
        )
        elements.append(element)
    return elements


def adapt_states(data: Dict) -> List[DynamicState]:
    states = []
    for state_data in data.get('states', []):
        state = DynamicState(
            state_id=state_data.get('id', ''),
            trigger=state_data.get('trigger', ''),
            dom_changes=state_data.get('changes', []),
            new_elements=[],
            removed_elements=state_data.get('removed_elements', []),
            visible_changes=state_data.get('visibility_changes', {}),
            url_change=state_data.get('url_change'),
            network_requests=state_data.get('network', []),
            timing_ms=state_data.get('timing_ms'),
        )
        states.append(state)
    return states


def adapt_interactions(data: Dict) -> List[SafeInteraction]:
    interactions = []
    action_mapping = {
        'type': InteractionType.TYPE, 'click': InteractionType.CLICK,
        'hover': InteractionType.HOVER, 'select': InteractionType.SELECT,
        'check': InteractionType.CHECK, 'uncheck': InteractionType.UNCHECK,
    }
    
    for int_data in data.get('interactions', []):
        action = action_mapping.get(int_data.get('action', 'click').lower(), InteractionType.CLICK)
        interaction = SafeInteraction(
            interaction_id=int_data.get('id', ''),
            element_selector=int_data.get('selector', ''),
            selector_type=int_data.get('selector_type', 'custom'),
            interaction_type=action,
            expected_outcome=int_data.get('expected', ''),
            preconditions=int_data.get('preconditions', []),
            value=int_data.get('value'),
            verified=int_data.get('verified', True),
            risk_level=int_data.get('risk', 'low'),
        )
        interactions.append(interaction)
    return interactions


def adapt_flows(data: Dict, interactions: List[SafeInteraction]) -> List[DetectedFlow]:
    flows = []
    interaction_map = {i.interaction_id: i for i in interactions}
    flow_type_mapping = {
        'authentication': FlowType.AUTHENTICATION,
        'form_submission': FlowType.FORM_SUBMISSION,
        'navigation': FlowType.NAVIGATION,
    }
    
    for flow_data in data.get('flows', []):
        flow_type = flow_type_mapping.get(flow_data.get('type', 'navigation').lower(), FlowType.NAVIGATION)
        step_ids = flow_data.get('step_ids', [])
        steps = [interaction_map[sid] for sid in step_ids if sid in interaction_map]
        
        flow = DetectedFlow(
            flow_id=flow_data.get('id', ''),
            flow_type=flow_type,
            name=flow_data.get('name', ''),
            description=flow_data.get('description', ''),
            steps=steps,
            entry_point=flow_data.get('entry', ''),
            exit_criteria=flow_data.get('exit', ''),
            expected_states=flow_data.get('expected_states', []),
            business_value=flow_data.get('business_value'),
        )
        flows.append(flow)
    return flows


# ============================================================================
# SECTION 3 : GÉNÉRATION DE PROMPT
# ============================================================================

def generate_prompt(input_data: PromptBuilderInput) -> str:
    """Génère le prompt complet"""
    
    lines = [
        "=" * 80,
        "CYPRESS TEST GENERATION PROMPT",
        "Generated by Prompt Builder v1.0",
        "=" * 80,
        "",
        "=" * 80,
        "SECTION 1: PAGE URL & METADATA",
        "=" * 80,
        "",
        f"URL: {input_data.metadata.url}",
        "",
    ]
    
    if input_data.metadata.page_title:
        lines.append(f"Page Title: {input_data.metadata.page_title}")
    if input_data.metadata.page_purpose:
        lines.append(f"Page Purpose: {input_data.metadata.page_purpose}")
    
    lines.extend([
        "",
        "CONTEXT:",
        "This page has been analyzed by an automated crawler.",
        "All data below is REAL and was extracted from the actual page.",
        "You must ONLY use the selectors, interactions, and flows provided.",
        "",
        "=" * 80,
        "SECTION 2: DOM STRUCTURE & VALID SELECTORS",
        "=" * 80,
        "",
        f"Total Elements: {len(input_data.dom_elements)}",
        f"Interactive Elements: {sum(1 for e in input_data.dom_elements if e.interactive)}",
        "",
        "VALID SELECTORS (USE ONLY THESE):",
        ""
    ])
    
    # IDs
    ids = [f"#{e.selectors['id']}" for e in input_data.dom_elements if 'id' in e.selectors]
    if ids:
        lines.append("By ID:")
        for id_sel in sorted(ids):
            lines.append(f"  - {id_sel}")
        lines.append("")
    
    # data-testid
    testids = [f"[data-testid='{e.selectors['data-testid']}']" for e in input_data.dom_elements if 'data-testid' in e.selectors]
    if testids:
        lines.append("By data-testid:")
        for tid in sorted(testids):
            lines.append(f"  - {tid}")
        lines.append("")
    
    # Section 3: States
    lines.extend([
        "=" * 80,
        "SECTION 3: DYNAMIC STATES",
        "=" * 80,
        "",
        f"Total States: {len(input_data.dynamic_states)}",
        "",
    ])
    
    for state in input_data.dynamic_states:
        lines.append(f"State ID: {state.state_id}")
        lines.append(f"  Trigger: {state.trigger}")
        if state.dom_changes:
            lines.append("  Changes: " + ", ".join(state.dom_changes))
        if state.url_change:
            lines.append(f"  URL Change: {state.url_change}")
        lines.append("")
    
    # Section 4: Interactions
    lines.extend([
        "=" * 80,
        "SECTION 4: SAFE INTERACTIONS",
        "=" * 80,
        "",
        f"Total Interactions: {len(input_data.safe_interactions)}",
        "",
        "ALLOWED INTERACTIONS (DO NOT CREATE OTHERS):",
        "",
    ])
    
    for interaction in input_data.safe_interactions:
        lines.append(f"ID: {interaction.interaction_id}")
        lines.append(f"  Selector: {interaction.element_selector}")
        lines.append(f"  Action: {interaction.interaction_type.value}")
        if interaction.value:
            lines.append(f"  Value: {interaction.value}")
        lines.append(f"  Expected: {interaction.expected_outcome}")
        lines.append("")
    
    # Section 5: Flows
    lines.extend([
        "=" * 80,
        "SECTION 5: DETECTED FLOWS",
        "=" * 80,
        "",
        f"Total Flows: {len(input_data.detected_flows)}",
        "",
    ])
    
    for flow in input_data.detected_flows:
        lines.append(f"Flow: {flow.name}")
        lines.append(f"  Type: {flow.flow_type.value}")
        lines.append(f"  Description: {flow.description}")
        lines.append(f"  Steps: {len(flow.steps)}")
        for i, step in enumerate(flow.steps, 1):
            lines.append(f"    {i}. {step.interaction_type.value}: {step.element_selector}")
        lines.append("")
    
    # Section 6: Constraints
    lines.extend([
        "=" * 80,
        "SECTION 6: CONSTRAINTS",
        "=" * 80,
        "",
        "CRITICAL RULES:",
        "1. Use ONLY selectors from Section 2",
        "2. Use ONLY interactions from Section 4",
        "3. Follow flows from Section 5 exactly",
        "4. DO NOT create new selectors",
        "5. DO NOT invent interactions",
        "",
    ])
    
    # Section 7: Instructions
    lines.extend([
        "=" * 80,
        "SECTION 7: INSTRUCTIONS",
        "=" * 80,
        "",
        "Generate a complete Cypress test suite:",
        "- One test per flow",
        "- Use proper Cypress syntax",
        "- Add assertions for expected outcomes",
        "- Follow the exact sequences",
        "",
    ])
    
    # Section 8: Output Format
    lines.extend([
        "=" * 80,
        "SECTION 8: OUTPUT FORMAT",
        "=" * 80,
        "",
        "Provide as a single JavaScript file:",
        "",
        "```javascript",
        "describe('Test Suite', () => {",
        "  beforeEach(() => {",
        f"    cy.visit('{input_data.metadata.url}');",
        "  });",
        "  // ... tests",
        "});",
        "```",
        "",
        "=" * 80,
        "END OF PROMPT",
        "=" * 80,
    ])
    
    return "\n".join(lines)


# ============================================================================
# SECTION 4 : DONNÉES DE DÉMO
# ============================================================================

def create_demo_data() -> PromptBuilderInput:
    """Crée des données de test pour la démo"""
    
    metadata = PageMetadata(
        url="https://example.com/login",
        page_title="Login Page",
        page_purpose="User authentication",
        framework="React",
        dynamic_content=True,
    )
    
    dom_elements = [
        DOMElement(
            tag="input",
            selectors={"id": "email", "data-testid": "email-field", "aria-label": "Email"},
            interactive=True,
            role="textbox",
        ),
        DOMElement(
            tag="input",
            selectors={"id": "password", "data-testid": "password-field"},
            interactive=True,
            role="textbox",
        ),
        DOMElement(
            tag="button",
            selectors={"id": "submit", "data-testid": "submit-button"},
            text_content="Sign In",
            interactive=True,
        ),
    ]
    
    dynamic_states = [
        DynamicState(
            state_id="state_001",
            trigger="successful login",
            dom_changes=["Redirect to dashboard"],
            new_elements=[],
            removed_elements=[],
            visible_changes={},
            url_change="https://example.com/dashboard",
            network_requests=["POST /api/login"],
        ),
    ]
    
    safe_interactions = [
        SafeInteraction(
            interaction_id="int_001",
            element_selector="[data-testid='email-field']",
            selector_type="data-testid",
            interaction_type=InteractionType.TYPE,
            expected_outcome="Email filled",
            value="user@example.com",
        ),
        SafeInteraction(
            interaction_id="int_002",
            element_selector="[data-testid='password-field']",
            selector_type="data-testid",
            interaction_type=InteractionType.TYPE,
            expected_outcome="Password filled",
            value="password123",
        ),
        SafeInteraction(
            interaction_id="int_003",
            element_selector="[data-testid='submit-button']",
            selector_type="data-testid",
            interaction_type=InteractionType.CLICK,
            expected_outcome="Login successful",
        ),
    ]
    
    detected_flows = [
        DetectedFlow(
            flow_id="flow_001",
            flow_type=FlowType.AUTHENTICATION,
            name="Successful Login",
            description="User logs in with valid credentials",
            steps=safe_interactions,
            entry_point="https://example.com/login",
            exit_criteria="User on dashboard",
            expected_states=["state_001"],
        ),
    ]
    
    return PromptBuilderInput(
        metadata=metadata,
        dom_elements=dom_elements,
        dynamic_states=dynamic_states,
        safe_interactions=safe_interactions,
        detected_flows=detected_flows,
    )


# ============================================================================
# SECTION 5 : MAIN
# ============================================================================

def load_pipeline_data(pipeline_dir: Path, page_id: str) -> Dict:
    """Charge les données du pipeline"""
    data = {}
    files = {
        'metadata': f'{page_id}_metadata.json',
        'dom': f'{page_id}_dom.json',
        'states': f'{page_id}_states.json',
        'interactions': f'{page_id}_interactions.json',
        'flows': f'{page_id}_flows.json',
    }
    
    for key, filename in files.items():
        filepath = pipeline_dir / filename
        if filepath.exists():
            with open(filepath, 'r', encoding='utf-8') as f:
                data[key] = json.load(f)
            print(f"✓ Chargé: {filename}")
        else:
            print(f"⚠️  Manquant: {filename}")
            data[key] = {}
    
    return data


def main():
    parser = argparse.ArgumentParser(description="Générateur de prompts pour Claude AI")
    parser.add_argument('--demo', action='store_true', help='Mode démo avec données de test')
    parser.add_argument('--pipeline-dir', type=Path, help='Répertoire des données pipeline')
    parser.add_argument('--page-id', type=str, help='ID de la page')
    parser.add_argument('--output', type=Path, default=Path('prompt.txt'), help='Fichier de sortie')
    
    args = parser.parse_args()
    
    print("\n" + "="*80)
    print("PROMPT BUILDER - Générateur de Prompts")
    print("="*80 + "\n")
    
    if args.demo:
        print("Mode DÉMO - Utilisation de données de test\n")
        input_data = create_demo_data()
    else:
        if not args.pipeline_dir or not args.page_id:
            parser.print_help()
            print("\n❌ Erreur: --pipeline-dir et --page-id requis (ou utilisez --demo)")
            sys.exit(1)
        
        print("1. Chargement des données...\n")
        data = load_pipeline_data(args.pipeline_dir, args.page_id)
        
        print("\n2. Adaptation des données...\n")
        metadata = adapt_metadata(data.get('metadata', {}))
        dom_elements = adapt_dom(data.get('dom', {}))
        dynamic_states = adapt_states(data.get('states', {}))
        safe_interactions = adapt_interactions(data.get('interactions', {}))
        detected_flows = adapt_flows(data.get('flows', {}), safe_interactions)
        
        input_data = PromptBuilderInput(
            metadata=metadata,
            dom_elements=dom_elements,
            dynamic_states=dynamic_states,
            safe_interactions=safe_interactions,
            detected_flows=detected_flows,
        )
    
    print("3. Validation...\n")
    valid, errors = input_data.validate()
    if not valid:
        print("❌ Validation échouée:")
        for error in errors:
            print(f"   - {error}")
        sys.exit(1)
    print("✓ Validation réussie")
    
    print("\n4. Génération du prompt...\n")
    prompt = generate_prompt(input_data)
    
    print(f"✓ Prompt généré ({len(prompt.split(chr(10)))} lignes)")
    print(f"✓ Éléments DOM: {len(input_data.dom_elements)}")
    print(f"✓ Interactions: {len(input_data.safe_interactions)}")
    print(f"✓ Flows: {len(input_data.detected_flows)}")
    
    print(f"\n5. Sauvegarde dans {args.output}...\n")
    with open(args.output, 'w', encoding='utf-8') as f:
        f.write(prompt)
    
    print("="*80)
    print("✓ SUCCÈS - Prompt généré et sauvegardé")
    print("="*80)
    print(f"\nFichier: {args.output}")
    print("\nProchaine étape:")
    print("  1. Ouvrir le fichier")
    print("  2. Copier le contenu")
    print("  3. Envoyer à Claude (claude.ai ou API)")
    print("  4. Claude générera les tests Cypress\n")


if __name__ == '__main__':
    main()
