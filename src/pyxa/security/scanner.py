"""
Static Analysis Scanner for OpenClaw Skills.
Uses AST to detect dangerous imports and network calls before execution.
"""
import ast
from dataclasses import dataclass, field
from typing import List, Set, Dict, Any
from enum import Enum

class RiskLevel(Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"

@dataclass
class ScanResult:
    risk_level: RiskLevel
    flags: List[str] = field(default_factory=list)
    
    @property
    def is_safe(self) -> bool:
        return self.risk_level == RiskLevel.LOW

class SecurityScanner:
    """
    Static code analyzer using Python's AST.
    """
    
    # Imports that allow OS manipulation or process spawning
    DANGEROUS_IMPORTS = {
        'os', 'subprocess', 'sys', 'shutil', 'ctypes', 'win32api', 'win32con'
    }
    
    # Imports that imply network activity
    NETWORK_IMPORTS = {
        'requests', 'urllib', 'socket', 'http', 'ftplib', 'smtplib'
    }

    def scan_file(self, filepath: str) -> ScanResult:
        """
        Scan a Python file for security risks.
        """
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                source = f.read()
            return self.scan_source(source)
        except Exception as e:
            # If we can't read/parse it, assume it's risky
            return ScanResult(RiskLevel.HIGH, flags=[f"Parse Error: {str(e)}"])

    def scan_source(self, source: str) -> ScanResult:
        """
        Scan Python source code string.
        """
        try:
            tree = ast.parse(source)
        except SyntaxError as e:
            return ScanResult(RiskLevel.HIGH, flags=[f"Syntax Error: {str(e)}"])

        visitor = self._ImportVisitor()
        visitor.visit(tree)
        
        flags = []
        risk = RiskLevel.LOW
        
        # Check Dangerous
        if visitor.dangerous_found:
            risk = RiskLevel.HIGH
            flags.extend([f"Dangerous Import: {i}" for i in visitor.dangerous_found])
            
        # Check Network (only if not already High)
        if visitor.network_found and risk != RiskLevel.HIGH:
            risk = RiskLevel.MEDIUM
            flags.extend([f"Network Import: {i}" for i in visitor.network_found])
        elif visitor.network_found:
            # Add to flags even if already high
             flags.extend([f"Network Import: {i}" for i in visitor.network_found])

        return ScanResult(risk_level=risk, flags=flags)

    class _ImportVisitor(ast.NodeVisitor):
        def __init__(self):
            self.dangerous_found = set()
            self.network_found = set()

        def visit_Import(self, node):
            for alias in node.names:
                self._check_module(alias.name)
            self.generic_visit(node)

        def visit_ImportFrom(self, node):
            if node.module:
                self._check_module(node.module)
            self.generic_visit(node)
            
        def _check_module(self, module_name: str):
            # Check for exact match or submodule (e.g. os.path)
            base_module = module_name.split('.')[0]
            
            if base_module in SecurityScanner.DANGEROUS_IMPORTS:
                self.dangerous_found.add(module_name)
            
            if base_module in SecurityScanner.NETWORK_IMPORTS:
                self.network_found.add(module_name)
