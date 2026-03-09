#!/usr/bin/env python
"""Database migration helper script.

This script provides a convenient interface for running Alembic migrations.
"""
import sys
import subprocess
from pathlib import Path


def run_command(cmd: list[str]) -> int:
    """Run a command and return the exit code."""
    print(f"Running: {' '.join(cmd)}")
    result = subprocess.run(cmd)
    return result.returncode


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage: python scripts/migrate.py <command>")
        print("\nCommands:")
        print("  upgrade    - Apply all pending migrations")
        print("  downgrade  - Rollback one migration")
        print("  current    - Show current migration version")
        print("  history    - Show migration history")
        print("  create     - Create a new migration (requires description)")
        print("\nExamples:")
        print("  python scripts/migrate.py upgrade")
        print("  python scripts/migrate.py downgrade")
        print("  python scripts/migrate.py create 'Add new column'")
        sys.exit(1)
    
    command = sys.argv[1].lower()
    
    if command == "upgrade":
        return run_command(["python", "-m", "alembic", "upgrade", "head"])
    
    elif command == "downgrade":
        return run_command(["python", "-m", "alembic", "downgrade", "-1"])
    
    elif command == "current":
        return run_command(["python", "-m", "alembic", "current"])
    
    elif command == "history":
        return run_command(["python", "-m", "alembic", "history"])
    
    elif command == "create":
        if len(sys.argv) < 3:
            print("Error: Migration description required")
            print("Usage: python scripts/migrate.py create 'Description of changes'")
            sys.exit(1)
        description = sys.argv[2]
        return run_command(["python", "-m", "alembic", "revision", "--autogenerate", "-m", description])
    
    else:
        print(f"Error: Unknown command '{command}'")
        print("Run 'python scripts/migrate.py' for usage information")
        sys.exit(1)


if __name__ == "__main__":
    sys.exit(main())
