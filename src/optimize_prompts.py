"""Text optimization prompt builders (polish / expand-shrink / de-AI)."""

import os
from string import Template

_PROMPTS_DIR = os.path.join(os.path.dirname(__file__), "..", "prompts")
_TEMPLATE_CACHE: dict[str, Template] = {}


def _load(name: str) -> Template:
    if name not in _TEMPLATE_CACHE:
        path = os.path.join(_PROMPTS_DIR, f"{name}.txt")
        with open(path, "r", encoding="utf-8") as f:
            _TEMPLATE_CACHE[name] = Template(f.read())
    return _TEMPLATE_CACHE[name]


def build_polish_prompt(source_text: str, field_name: str, language: str) -> str:
    tmpl = _load("polish")
    lang_full = "中文" if language == "zh" else "English"
    return tmpl.substitute(field=field_name, language_full=lang_full, source_text=source_text)


def build_expand_shrink_prompt(source_text: str, field_name: str, language: str,
                                operation: str, target_description: str, strategy: str) -> str:
    tmpl = _load("expand_shrink")
    lang_full = "中文" if language == "zh" else "English"
    return tmpl.substitute(field=field_name, language_full=lang_full, operation=operation,
                           target_description=target_description, strategy=strategy,
                           source_text=source_text)


def build_deai_prompt(source_text: str, field_name: str, language: str) -> str:
    tmpl = _load("deai")
    lang_full = "中文" if language == "zh" else "English"
    if language == "zh":
        banned = ("- 中文禁用：值得注意的是、毋庸置疑、不可磨灭、深刻地、范式转移、耦合、赋能、倒逼、保驾护航\n"
                  "- 英文禁用：delve into, leverage (作动词), tapestry, notably, intricate, profound, underscore, pivotal, showcase")
    else:
        banned = ("- Banned words: delve into, leverage (as verb), tapestry, notably, intricate, profound, underscore, "
                  "pivotal, showcase (use show/present), depict (use describe/show), accentuate, elucidate")
    return tmpl.substitute(field=field_name, language_full=lang_full, banned_words=banned, source_text=source_text)
