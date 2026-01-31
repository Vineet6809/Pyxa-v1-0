"""
Windows Sandbox Bridge for PyXA.

Executes untrusted Python code in an isolated Windows Sandbox environment.
This provides maximum security for "Code Interpreter" style tasks.
"""
import os
import subprocess
import tempfile
import time
import logging
from pathlib import Path
from typing import Dict, Any, Optional

from pyxa.skills.registry import register_skill

logger = logging.getLogger("PyXA.Sandbox")

# WSB Template with Python execution
WSB_TEMPLATE = """<Configuration>
    <VGpu>Default</VGpu>
    <Networking>Disable</Networking>
    <MappedFolders>
        <MappedFolder>
            <HostFolder>{host_folder}</HostFolder>
            <SandboxFolder>C:\\Users\\WDAGUtilityAccount\\Desktop\\pyxa_sandbox</SandboxFolder>
            <ReadOnly>false</ReadOnly>
        </MappedFolder>
    </MappedFolders>
    <LogonCommand>
        <Command>cmd /c "python C:\\Users\\WDAGUtilityAccount\\Desktop\\pyxa_sandbox\\script.py > C:\\Users\\WDAGUtilityAccount\\Desktop\\pyxa_sandbox\\output.txt 2>&1 && echo DONE > C:\\Users\\WDAGUtilityAccount\\Desktop\\pyxa_sandbox\\done.flag"</Command>
    </LogonCommand>
</Configuration>
"""


class SandboxRunner:
    """
    Manages Windows Sandbox execution for untrusted code.
    """
    
    def __init__(self):
        self._temp_dir = Path(tempfile.gettempdir()) / "pyxa_sandbox"
        self._temp_dir.mkdir(parents=True, exist_ok=True)
        
    def _check_sandbox_available(self) -> bool:
        """Check if Windows Sandbox is enabled."""
        try:
            result = subprocess.run(
                ["where", "WindowsSandbox.exe"],
                capture_output=True, text=True
            )
            return result.returncode == 0
        except Exception:
            return False
    
    def run_in_sandbox(
        self,
        python_script_content: str,
        timeout: int = 60
    ) -> Dict[str, Any]:
        """
        Execute Python code inside Windows Sandbox.
        
        Args:
            python_script_content: The Python code to execute
            timeout: Maximum seconds to wait for completion
            
        Returns:
            Dict with 'success', 'output', 'error' keys
        """
        if not self._check_sandbox_available():
            return {
                "success": False,
                "output": "",
                "error": "Windows Sandbox is not available. Enable it in Windows Features."
            }
        
        try:
            # Clean workspace
            for f in self._temp_dir.glob("*"):
                f.unlink(missing_ok=True)
            
            # Write script
            script_path = self._temp_dir / "script.py"
            with open(script_path, "w", encoding="utf-8") as f:
                f.write(python_script_content)
            
            # Create WSB config
            wsb_content = WSB_TEMPLATE.format(host_folder=str(self._temp_dir))
            wsb_path = self._temp_dir / "pyxa_sandbox.wsb"
            with open(wsb_path, "w", encoding="utf-8") as f:
                f.write(wsb_content)
            
            logger.info(f"[Sandbox] Launching WSB: {wsb_path}")
            
            # Launch sandbox
            subprocess.Popen(
                ["start", "", str(wsb_path)],
                shell=True
            )
            
            # Wait for done.flag (indicates script finished)
            done_flag = self._temp_dir / "done.flag"
            output_file = self._temp_dir / "output.txt"
            
            start_time = time.time()
            while not done_flag.exists():
                if time.time() - start_time > timeout:
                    return {
                        "success": False,
                        "output": "",
                        "error": f"Sandbox execution timed out after {timeout}s"
                    }
                time.sleep(1)
            
            # Read output
            output = ""
            if output_file.exists():
                output = output_file.read_text(encoding="utf-8", errors="ignore")
            
            logger.info(f"[Sandbox] Execution complete. Output length: {len(output)}")
            
            return {
                "success": True,
                "output": output,
                "error": ""
            }
            
        except Exception as e:
            logger.error(f"[Sandbox] Error: {e}")
            return {
                "success": False,
                "output": "",
                "error": str(e)
            }


# Singleton
sandbox_runner = SandboxRunner()


@register_skill(
    name="secure_code_execution",
    description="Execute untrusted Python code in Windows Sandbox for safety. Use for code from users or unknown sources.",
    safe=False
)
def secure_code_execution(code: str, timeout: int = 60) -> dict:
    """
    Execute Python code in an isolated Windows Sandbox.
    
    Args:
        code: The Python source code to execute
        timeout: Maximum seconds to wait (default 60)
        
    Returns:
        Result dictionary with output or error
    """
    return sandbox_runner.run_in_sandbox(code, timeout)
