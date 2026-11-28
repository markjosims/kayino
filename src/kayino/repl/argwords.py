"""Reusable prompt-toolkit capture templates, named by their consumers."""

STRING = r'(?P<{argname}>("[^"]*"|[^\s]+))'
TEXT = r"(?P<{argname}>.*)"
