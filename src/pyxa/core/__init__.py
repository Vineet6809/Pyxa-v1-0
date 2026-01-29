"""
PyXA Core Module - Execution Controller and State Machine

This module contains the "brain" of PyXA:
- AgentLoop: The OODA-V loop in a QThread
- SafetyLayer: Kill switch and safety mechanisms
- ExecutionController: Coordinates all modules

The core follows the "Zero Trust" paradigm where the LLM
is never trusted - every action is verified.
"""

from pyxa.core.safety import (
    KILL_SWITCH_ENGAGED,
    engage_kill_switch,
    disengage_kill_switch,
    is_kill_switch_engaged,
    SafetyState,
    SafetyLayer,
    safety_layer,
)

from pyxa.core.agent_loop import (
    AgentPhase,
    LoopContext,
    AgentLoop,
    agent_loop,
)


__all__ = [
    # Safety
    "KILL_SWITCH_ENGAGED",
    "engage_kill_switch",
    "disengage_kill_switch",
    "is_kill_switch_engaged",
    "SafetyState",
    "SafetyLayer",
    "safety_layer",
    # Agent Loop
    "AgentPhase",
    "LoopContext",
    "AgentLoop",
    "agent_loop",
]
