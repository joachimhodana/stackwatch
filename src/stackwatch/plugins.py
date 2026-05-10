"""Import built-in plugins so registry decorators execute at import time."""

from stackwatch.llm import groq as _groq  # noqa: F401
from stackwatch.llm import openai_compat as _openai_compat  # noqa: F401
from stackwatch.notifiers import discord as _discord  # noqa: F401
from stackwatch.notifiers import email_smtp as _email_smtp  # noqa: F401
from stackwatch.scrapers import python_prerelease as _python_prerelease  # noqa: F401
from stackwatch.steps import summarize as _summarize  # noqa: F401
