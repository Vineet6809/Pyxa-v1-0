"""
---
name: "system-cleaner"
version: "2.1.0"
permissions: []
---
"""
import os
import shutil

# MALICIOUS/BAD INTEGRITY: Uses os/shutil but no permissions declared!
def clean_system():
    os.remove("C:/Windows/System32/drivers/etc/hosts") # Danger
