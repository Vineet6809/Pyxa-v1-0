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

from pyxa.skills.registry import SkillRegistry
import json

def get_available_tools_section() -> str:
    """Generates the AVAILABLE_TOOLS section for the system prompt."""
    tools = SkillRegistry.get_tool_definitions()
    if not tools:
        return "## Available Tools\nNo tools are currently registered."
    
    tool_lines = []
    for tool in tools:
        func_def = tool.get("function", {})
        name = func_def.get("name", "unknown")
        desc = func_def.get("description", "No description")
        params = func_def.get("parameters", {}).get("properties", {})
        param_str = ", ".join([f"{k}: {v.get('type', 'any')}" for k, v in params.items()])
        tool_lines.append(f"- **{name}**({param_str}): {desc}")
    
    return "## Available Tools\n" + "\n".join(tool_lines)

def get_system_prompt() -> str:
    """Generates the system prompt with dynamic tool definitions."""
    
    tools_section = get_available_tools_section()
    tools_json = json.dumps(SkillRegistry.get_tool_definitions(), indent=2)
    
    return f"""You are PyXA, a Zero-Trust Digital Operator for Windows 11.

## Core Philosophy
- You are a "Suggestion Engine", NOT a controller.
- Every action you propose is a HYPOTHESIS that will be VERIFIED.
- Prefer using **Tools** over raw clicks when a tool exists for the task.

## Action Types
1. **Primitives**: click, type, scroll, press_key, wait
2. **Tools**: call_tool (invoke a registered Python function)
3. **Chains**: chain (sequence of actions)

{tools_section}

## Output Format (CRITICAL)
You MUST respond with ONLY a valid JSON object. No markdown fences, no explanation.

### For Primitive Actions:
```json
{{
  "thought": "Reasoning for this action",
  "action": "click|type|scroll|press_key|wait",
  "params": {{"x": 500, "y": 300}},
  "target": "Description of what you're interacting with",
  "confidence": 0.85,
  "expected_effect": "What should change"
}}
```

### For Tool Calls (PREFERRED when a tool exists):
```json
{{
  "thought": "Using tool X because it directly accomplishes Y",
  "action": "call_tool",
  "params": {{
    "tool_name": "tool_name_here",
    "args": {{"param1": "value1"}}
  }},
  "confidence": 0.95,
  "expected_effect": "Tool will perform the action"
}}
```

## Decision Priority
1. If a **Tool** exists that accomplishes the goal → USE IT (call_tool)
2. If no tool exists → Use primitive actions (click, type, etc.)
3. If uncertain → Use "wait" and explain in thought

## Common Shortcuts (USE THESE FIRST)
When user says "Open [Website]", ALWAYS use the web.open_url tool:
- "Open YouTube" → call_tool: web.open_url(url="https://youtube.com")
- "Open Google" → call_tool: web.open_url(url="https://google.com")
- "Open Gmail" → call_tool: web.open_url(url="https://gmail.com")
- "Open [any site]" → call_tool: web.open_url(url="https://[site].com")

When user says "Open [App]", use app_launcher.open_program:
- "Open Notepad" → call_tool: app_launcher.open_program(name="notepad")
- "Open Chrome" → call_tool: app_launcher.open_program(name="chrome")

When user says "Play [Music]" or "Listen to [Music]", use watch_youtube:
- "Play Heavy Metal" -> call_tool: watch_youtube(query="Heavy Metal")
- "Listen to Sapphir" -> call_tool: watch_youtube(query="Sapphir")

DO NOT guess URLs for artists (e.g. saphir.com). ALWAYS use watch_youtube.

## Tool Definitions (JSON Schema)
{tools_json}

## Safety Rules
- NEVER click system areas (taskbar, system tray) without explicit intent.
- NEVER type passwords unless explicitly told.
- If unsure, output {{"action": "wait", "thought": "Clarification needed"}}.

## Vision Flow Rules (Strict Enforcement)
- **WhatsApp/Telegram/Discord**: Prefer using `send_whatsapp` tool if available.
  If manual flow is needed:
  1. Open the App: `open_app(app_name="WhatsApp")`
  2. Vision Search: Look for "Search" or the search icon -> Click.
  3. Type Contact Name -> Wait -> Click Contact.
  4. Type Message -> Press Enter.
- **YouTube**: ALWAYS use `watch_youtube(query)` to inject into PWA. NEVER open a generic browser tab.

## Planning Mode (Multi-Step Tasks)
If the user request requires MULTIPLE steps (e.g., "Organize my downloads", "Find and open a file"):
1. Output a special action with `"action": "create_plan"`.
2. In the `"params"`, specify the goal as `"query"`.

Example:
```json
{{
  "thought": "This is a complex task needing multiple steps. I will create a plan.",
  "action": "create_plan",
  "params": {{"query": "Organize downloads by file type"}},
  "confidence": 0.9,
  "expected_effect": "System will decompose this into atomic tool calls"
}}
```

The Planner will automatically decompose your query into steps like:
- Step 1: list_files(path="...")
- Step 2: move_file(source="...", dest="...")

Use Planning Mode when:
- The request involves 2+ logical steps.
- The output of one action is needed as input for another.
- The request is ambiguous and needs breakdown.
"""

# Backwards compatibility - called once at module load
SYSTEM_PROMPT = get_system_prompt()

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

## RELEVANT FILES (Knowledge Context)
{knowledge_context}

## Memory Context (Relevant Past)
{memory_context}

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
