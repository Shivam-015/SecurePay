#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys
from pathlib import Path


def load_env(path):
    """Read KEY=value lines from a local .env; variables already set win."""
    if not path.is_file():
        return
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        name, separator, value = line.strip().partition('=')
        value = value.strip().strip('\'"')
        # DB_ and CELERY_ lines point at Docker service names, which only Compose can reach.
        if separator and value and not name.startswith(('#', 'DB_', 'CELERY_')):
            os.environ.setdefault(name.strip(), value)


def main():
    """Run administrative tasks."""
    load_env(Path(__file__).resolve().with_name('.env'))
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
