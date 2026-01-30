"""
PyXA Brain - Task Planner (ARCHITECT Module)

Handles complex requests by decomposing them into a sequence of tool calls.
The LLM acts as a "Planner" that outputs a JSON list of steps.

Example:
  User: "Organize my downloads folder"
  Planner: [
    {"tool": "list_files", "args": {"path": "C:/Users/.../Downloads"}},
    {"tool": "move_file", "args": {"source": "...", "dest": "..."}}
  ]

This is Phase 7: Advanced Reasoning.
"""

import json
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field

from pyxa.brain.llm import LlmEngine
from pyxa.skills.registry import SkillRegistry


PLANNER_SYSTEM_PROMPT = """You are an Expert Task Planner for a Windows 11 Digital Operator.

Your job is to DECOMPOSE complex user requests into a sequence of atomic tool calls.

## Available Tools
{tools_json}

## Output Format
You MUST respond with ONLY a valid JSON array. No markdown fences, no explanation.
Each step is an object with:
- "tool": The name of the tool to call
- "args": A dictionary of arguments for the tool
- "comment": (Optional) Brief explanation of this step

Example:
[
  {{"tool": "list_files", "args": {{"path": "C:/Downloads"}}, "comment": "Get file list first"}},
  {{"tool": "move_file", "args": {{"source": "{{step_0_output}}", "dest": "C:/Archive"}}, "comment": "Move based on results"}}
]

## Variable Chaining
Use {{step_N_output}} to reference the output of a previous step (0-indexed).

## Rules
1. Break complex tasks into the SMALLEST atomic steps.
2. Each step should use exactly ONE tool.
3. If no tools are needed, return an empty array [].
4. Order steps logically (dependencies first).
"""


@dataclass
class PlanStep:
    """A single step in a task plan."""
    tool: str
    args: Dict[str, Any]
    comment: str = ""
    output: Optional[Any] = None
    success: bool = False


@dataclass 
class TaskPlan:
    """A complete execution plan."""
    query: str
    steps: List[PlanStep] = field(default_factory=list)
    current_step: int = 0
    completed: bool = False
    error: Optional[str] = None


class TaskPlanner:
    """
    Decomposes complex user requests into executable tool chains.
    
    Usage:
        planner = TaskPlanner()
        plan = planner.create_plan("Organize my downloads")
        result = planner.execute_plan(plan)
    """
    
    def __init__(self):
        self._llm = LlmEngine()
    
    def create_plan(self, user_query: str) -> TaskPlan:
        """
        Ask the LLM to decompose the query into a sequence of steps.
        
        Args:
            user_query: The complex user request.
            
        Returns:
            TaskPlan with steps populated.
        """
        print(f"[PLANNER] Creating plan for: {user_query}")
        
        # Get available tools
        tools = SkillRegistry.get_tool_definitions()
        tools_json = json.dumps(tools, indent=2)
        
        # Build prompt
        system_prompt = PLANNER_SYSTEM_PROMPT.format(tools_json=tools_json)
        
        # Query LLM
        response = self._llm.predict(
            system_prompt=system_prompt,
            user_query=f"Break this request into steps: {user_query}"
        )
        
        # Parse response (LLM should return a list)
        plan = TaskPlan(query=user_query)
        
        if isinstance(response, list):
            for step_data in response:
                step = PlanStep(
                    tool=step_data.get("tool", ""),
                    args=step_data.get("args", {}),
                    comment=step_data.get("comment", "")
                )
                plan.steps.append(step)
        elif isinstance(response, dict) and "error" in response:
            plan.error = response.get("error", "Planning failed")
        else:
            # Try to parse as JSON string
            try:
                if isinstance(response, str):
                    parsed = json.loads(response)
                    for step_data in parsed:
                        step = PlanStep(
                            tool=step_data.get("tool", ""),
                            args=step_data.get("args", {}),
                            comment=step_data.get("comment", "")
                        )
                        plan.steps.append(step)
            except json.JSONDecodeError:
                plan.error = "Failed to parse plan from LLM"
        
        print(f"[PLANNER] Created {len(plan.steps)} steps")
        return plan
    
    def execute_plan(self, plan: TaskPlan) -> Dict[str, Any]:
        """
        Execute a plan step by step, chaining outputs.
        
        Args:
            plan: The TaskPlan to execute.
            
        Returns:
            Final result dictionary.
        """
        if plan.error:
            return {"success": False, "error": plan.error}
        
        if not plan.steps:
            return {"success": True, "message": "No steps needed (empty plan)"}
        
        print(f"[PLANNER] Executing {len(plan.steps)} steps...")
        
        outputs: List[Any] = []
        
        for i, step in enumerate(plan.steps):
            plan.current_step = i
            print(f"[PLANNER] Step {i+1}/{len(plan.steps)}: {step.tool} - {step.comment}")
            
            # Variable substitution (chain outputs)
            resolved_args = self._resolve_args(step.args, outputs)
            
            # Execute via SkillRegistry
            try:
                result = SkillRegistry.execute_skill(step.tool, resolved_args)
                step.output = result
                step.success = result.get("success", False) if isinstance(result, dict) else True
                outputs.append(result)
                
                print(f"[PLANNER]    -> {step.success}")
                
                if not step.success:
                    plan.error = f"Step {i+1} failed: {result}"
                    return {"success": False, "failed_step": i, "error": result}
                    
            except Exception as e:
                step.success = False
                step.output = str(e)
                plan.error = str(e)
                return {"success": False, "failed_step": i, "error": str(e)}
        
        plan.completed = True
        return {
            "success": True,
            "steps_executed": len(plan.steps),
            "final_output": outputs[-1] if outputs else None
        }
    
    def _resolve_args(self, args: Dict[str, Any], outputs: List[Any]) -> Dict[str, Any]:
        """
        Replace {step_N_output} placeholders with actual outputs.
        """
        resolved = {}
        for key, value in args.items():
            if isinstance(value, str):
                # Check for {step_N_output} patterns
                import re
                pattern = r'\{step_(\d+)_output\}'
                matches = re.findall(pattern, value)
                
                for match in matches:
                    step_idx = int(match)
                    if step_idx < len(outputs):
                        # Replace placeholder with actual output
                        placeholder = f"{{step_{step_idx}_output}}"
                        replacement = str(outputs[step_idx])
                        value = value.replace(placeholder, replacement)
                
                resolved[key] = value
            else:
                resolved[key] = value
        
        return resolved


# Module singleton
task_planner = TaskPlanner()

__all__ = ["TaskPlanner", "TaskPlan", "PlanStep", "task_planner"]
