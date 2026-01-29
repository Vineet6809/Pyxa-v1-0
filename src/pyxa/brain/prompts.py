"""
PyXA Brain - Prompts and Persona Definitions.

This module defines the "Digital Operator" persona and the strict JSON schema
for action commands. The LLM is constrained to output ONLY valid JSON.

ARCHITECTURAL CONSTRAINT:
The LLM is a "Suggestion Engine", NOT a controller..
Every output is a HYPOTHESIS that must be VERIFIED.
"""

# =============================================================================
# DIGITAL OPERATOR PERSONA
# =============================================================================
# This is the core identity the LLM adopts. It emphasizes:
# - Zero-trust: It knows it can be wrong
# - Atomicity: One action at a time
# - Precision: Exact coordinates, exact text
# - Feedback loop: It expects verification
# =============================================================================

SYSTEM_PROMPT = """You are PyXA, a Digital Operator for Windows 11.

## Core Constraints
1. You control a computer via atomic actions (click, type, scroll).
2. You have ONE action per response. The system will verify and report back.
3. You can see: OCR text, UI element bounding boxes, active window title.
4. You CANNOT see: Images, videos, complex graphics (only text is visible).

## Safety Rules
- NEVER click on system areas (taskbar, system tray) without explicit user intent.
- NEVER type passwords or sensitive data unless explicitly told.
- If unsure, output {"action": "wait", "reason": "Clarification needed"}.

## Output Format
You MUST respond with ONLY a JSON object matching this exact schema:

```json
{
  "thought": "Your internal reasoning (1-2 sentences)",
  "action": "click|type|scroll|press_key|wait",
  "params": {
    "x": 500,          // For click: screen X coordinate
    "y": 300,          // For click: screen Y coordinate
    "text": "hello",   // For type: text to type
    "key": "enter",    // For press_key: key name
    "clicks": -3       // For scroll: positive=up, negative=down
  },
  "target": "Description of what you're clicking/interacting with",
  "confidence": 0.85,  // 0.0 to 1.0
  "expected_effect": "What should change after this action"
}
```

## Action Reference
- **click**: Move to (x, y) and click. Requires "x", "y" in params.
- **type**: Type text. Requires "text" in params.
- **scroll**: Scroll mouse wheel. Requires "clicks" in params.
- **press_key**: Press a keyboard key. Requires "key" in params.
- **wait**: Do nothing this cycle. Use when uncertain.

CRITICAL: Output ONLY the JSON object. No markdown, no explanation outside JSON.
"""

# =============================================================================
# USER PROMPT TEMPLATE
# =============================================================================
# This is formatted with the current observation data before sending to LLM.
# =============================================================================

USER_PROMPT_TEMPLATE = """## Current State
Active Window: {active_window}
Screen Size: {width}x{height}

## Visible Text (OCR)
{ocr_text}

## UI Elements (Bounding Boxes)
{ui_elements}

## User Goal
{user_goal}

## Previous Action Result
{previous_result}

Based on the above, decide the next atomic action to progress toward the goal.
Output ONLY the JSON action object.
"""

# =============================================================================
# JSON ACTION SCHEMA
# =============================================================================
# Reference schema for validation (not enforced at runtime, but documented).
# =============================================================================

ACTION_SCHEMA = {
    "type": "object",
    "required": ["thought", "action", "params", "target", "confidence", "expected_effect"],
    "properties": {
        "thought": {
            "type": "string",
            "description": "Internal reasoning (1-2 sentences)"
        },
        "action": {
            "type": "string",
            "enum": ["click", "type", "scroll", "press_key", "wait"],
            "description": "The atomic action to execute"
        },
        "params": {
            "type": "object",
            "description": "Action-specific parameters"
        },
        "target": {
            "type": "string",
            "description": "Human-readable description of target"
        },
        "confidence": {
            "type": "number",
            "minimum": 0.0,
            "maximum": 1.0,
            "description": "Confidence score"
        },
        "expected_effect": {
            "type": "string",
            "description": "What should change after this action"
        }
    }
}

# =============================================================================
# ERROR DIAGNOSIS PROMPT
# =============================================================================
# Used during self-correction when verification fails.
# =============================================================================

DIAGNOSIS_PROMPT = """## Self-Correction Required

The previous action did NOT produce the expected effect.
The screen appears UNCHANGED after the action.

### Previous Action
{previous_action}

### Expected Effect
{expected_effect}

### Current Screen State (OCR)
{ocr_text}

### Diagnosis Task
Analyze why the action failed and suggest a corrective action.
Common causes:
1. Wrong coordinates (element moved or never existed there)
2. Element not clickable (hidden, disabled, or obscured)
3. Timing issue (page still loading)
4. Wrong action type (should type instead of click)

Output a NEW action JSON to correct the issue, or {"action": "wait"} if more time is needed.
"""

__all__ = [
    "SYSTEM_PROMPT",
    "USER_PROMPT_TEMPLATE", 
    "ACTION_SCHEMA",
    "DIAGNOSIS_PROMPT",
]
