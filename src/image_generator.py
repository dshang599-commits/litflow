"""Multi-provider image generation for academic figures."""

import time
import base64
import os
import tempfile
from io import BytesIO
from dataclasses import dataclass
from typing import Optional

import streamlit as st
from src.session_manager import KEY_LANGUAGE


# --- Provider metadata ---

@dataclass
class ImageProvider:
    id: str
    name: str
    description: str
    api_url: str
    api_key_url: str
    api_key_help: str
    strengths: str
    model: str


# Provider definitions stored as callables keyed by language
_PROVIDER_DEFS = {
    "nano_banana": {
        "name": {
            "zh": "Nano Banana 2 (推荐)",
            "en": "Nano Banana 2 (Recommended)",
        },
        "description": {
            "zh": "Google Gemini 3.1 Flash Image，学术图表最强",
            "en": "Google Gemini 3.1 Flash Image — best for academic figures",
        },
        "api_url": "https://api.aimlapi.com/v1/images/generations",
        "api_key_url": "https://aimlapi.com",
        "api_key_help": {
            "zh": "在 aimlapi.com 注册 → 控制台获取 API Key → 充值（最低$5）",
            "en": "Sign up at aimlapi.com → Get API Key in console → Top up (min $5)",
        },
        "strengths": {
            "zh": "文字标签准确率97%+、4K分辨率、理解学术术语、推理式生成",
            "en": "97%+ text accuracy, 4K resolution, understands academic terms, reasoning-based",
        },
        "model": "google/nano-banana-2",
    },
    "gpt_image": {
        "name": {
            "zh": "GPT Image 2 (推荐)",
            "en": "GPT Image 2 (Recommended)",
        },
        "description": {
            "zh": "OpenAI 官方图片生成，4K+推理式生图，指令遵循度最高",
            "en": "OpenAI official image gen — 4K, reasoning-based, highest fidelity",
        },
        "api_url": "https://api.openai.com/v1/images/generations",
        "api_key_url": "https://platform.openai.com/api-keys",
        "api_key_help": {
            "zh": "在 platform.openai.com → API Keys → 创建 → 充值（最低$5）",
            "en": "Go to platform.openai.com → API Keys → Create → Top up (min $5)",
        },
        "strengths": {
            "zh": "4K分辨率、99%文字准确率、推理式生图、DALL-E 3 替代",
            "en": "4K resolution, 99% text accuracy, reasoning-based, DALL-E 3 successor",
        },
        "model": "gpt-image-2",
    },
    "recraft": {
        "name": {
            "zh": "Recraft v3",
            "en": "Recraft v3",
        },
        "description": {
            "zh": "矢量风格，流程图/框架图最佳",
            "en": "Vector style — best for flowcharts & framework diagrams",
        },
        "api_url": "https://external.api.recraft.ai/v1/images/generations",
        "api_key_url": "https://www.recraft.ai/api",
        "api_key_help": {
            "zh": "在 recraft.ai → API → 注册申请 → 获取 Key → 按量计费",
            "en": "Go to recraft.ai → API → Register → Get Key → Pay per use",
        },
        "strengths": {
            "zh": "矢量风格干净、6秒出图、价格最低、流程图专用",
            "en": "Clean vector style, 6s generation, lowest price, specialized for flowcharts",
        },
        "model": "recraft-v3",
    },
    "qwen_image": {
        "name": {
            "zh": "通义万相 Wanx 2.1",
            "en": "Qwen Wanx 2.1",
        },
        "description": {
            "zh": "阿里通义万相，中文提示词理解最强",
            "en": "Alibaba Qwen Wanx — best Chinese prompt understanding",
        },
        "api_url": "https://dashscope.aliyuncs.com/api/v1/services/aigc/text2image/image-synthesis",
        "api_key_url": "https://dashscope.console.aliyun.com/apiKey",
        "api_key_help": {
            "zh": "在阿里云 DashScope 控制台 → API-KEY管理 → 创建 → 开通按量计费",
            "en": "Go to Alibaba Cloud DashScope Console → API Keys → Create → Enable pay-as-you-go",
        },
        "strengths": {
            "zh": "中文理解最强、学术图表表现好、1024x1024",
            "en": "Best Chinese understanding, good academic charts, 1024x1024",
        },
        "model": "wanx2.1-t2i-turbo",
    },
}


def _get_lang() -> str:
    """Get current UI language, defaults to 'zh'."""
    try:
        return st.session_state.get(KEY_LANGUAGE, "zh")
    except Exception:
        return "zh"


def get_providers() -> dict:
    """Return PROVIDERS dict with translated strings based on current language."""
    lang = _get_lang()
    providers = {}
    for pid, defs in _PROVIDER_DEFS.items():
        providers[pid] = ImageProvider(
            id=pid,
            name=defs["name"].get(lang, defs["name"]["zh"]),
            description=defs["description"].get(lang, defs["description"]["zh"]),
            api_url=defs["api_url"],
            api_key_url=defs["api_key_url"],
            api_key_help=defs["api_key_help"].get(lang, defs["api_key_help"]["zh"]),
            strengths=defs["strengths"].get(lang, defs["strengths"]["zh"]),
            model=defs["model"],
        )
    return providers


# N.B. Always call get_providers() instead of referencing a module-level variable — it reflects the current UI language at call time, not at import time.


# --- Image generation client ---

MAX_IMAGE_BYTES = 10 * 1024 * 1024  # 10 MB per image


def _download_image(url: str, timeout: int = 30) -> bytes:
    """Download image with size limit to prevent OOM."""
    import requests
    resp = requests.get(url, timeout=timeout, stream=True)
    resp.raise_for_status()
    content_type = resp.headers.get("Content-Type", "")
    content_length = resp.headers.get("Content-Length")
    if content_length and int(content_length) > MAX_IMAGE_BYTES:
        raise RuntimeError(f"Image too large ({int(content_length) / 1024 / 1024:.1f} MB), max {MAX_IMAGE_BYTES / 1024 / 1024:.0f} MB")

    chunks: list[bytes] = []
    total = 0
    for chunk in resp.iter_content(chunk_size=8192):
        chunks.append(chunk)
        total += len(chunk)
        if total > MAX_IMAGE_BYTES:
            raise RuntimeError(f"Image exceeds {MAX_IMAGE_BYTES / 1024 / 1024:.0f} MB limit")
    return b"".join(chunks)


# --- Registry (same pattern as text_provider) ---
_IMG_GENERATORS: dict[str, callable] = {}


def _register_generator(provider_id: str, fn: callable) -> None:
    """Register an image generation function. Called after each _generate_xxx()."""
    _IMG_GENERATORS[provider_id] = fn


def generate_image(
    provider_id: str,
    api_key: str,
    prompt: str,
    size: str = "1024x1024",
    style: str = "scientific",
    n: int = 1,
) -> list[bytes]:
    """Generate images via registered provider. Returns list of image bytes."""
    if provider_id not in _IMG_GENERATORS:
        raise ValueError(f"Unknown image provider: {provider_id}")
    return _IMG_GENERATORS[provider_id](api_key, prompt, size, style, n)


def _generate_nano_banana(
    api_key: str, prompt: str, size: str, style: str, n: int
) -> list[bytes]:
    """Generate via AIMLAPI (OpenAI-compatible endpoint for Nano Banana 2)."""
    from openai import OpenAI

    client = OpenAI(
        api_key=api_key,
        base_url="https://api.aimlapi.com/v1",
    )

    aspect_ratio = _size_to_aspect(size)
    results = []

    for _ in range(n):
        try:
            response = client.images.generate(
                model="google/nano-banana-2",
                prompt=_enhance_prompt(prompt, style, "nano_banana"),
                n=1,
                size=size if size in ["1024x1024", "1024x1792", "1792x1024"] else "1024x1024",
                response_format="b64_json",
            )
            image_data = response.data[0]
            if hasattr(image_data, 'b64_json') and image_data.b64_json:
                results.append(base64.b64decode(image_data.b64_json))
            elif hasattr(image_data, 'url') and image_data.url:
                import requests
                r = requests.get(image_data.url, timeout=30)
                results.append(r.content)
        except Exception as e:
            raise RuntimeError(f"Nano Banana 生成失败: {e}")

    return results

_register_generator("nano_banana", _generate_nano_banana)


def _generate_gpt_image(
    api_key: str, prompt: str, size: str, style: str, n: int
) -> list[bytes]:
    """Generate via OpenAI Images API (GPT Image 2). DALL-E 3 was deprecated 2026-05-12."""
    from openai import OpenAI

    client = OpenAI(api_key=api_key)

    # GPT Image 2 supports flexible sizes (multiples of 16 up to 3840px)
    # Keep common presets; map to nearest valid
    valid_sizes = ["1024x1024", "1024x1792", "1792x1024"]
    if size not in valid_sizes:
        size = "1024x1024"

    results = []

    for _ in range(n):
        try:
            response = client.images.generate(
                model="gpt-image-2",
                prompt=_enhance_prompt(prompt, style, "gpt_image"),
                n=1,
                size=size,
            )
            image_data = response.data[0]
            if hasattr(image_data, 'b64_json') and image_data.b64_json:
                results.append(base64.b64decode(image_data.b64_json))
            elif hasattr(image_data, 'url') and image_data.url:
                import requests
                r = requests.get(image_data.url, timeout=30)
                results.append(r.content)
        except Exception as e:
            raise RuntimeError(f"GPT Image 生成失败: {e}")

    return results

_register_generator("gpt_image", _generate_gpt_image)


def _generate_recraft(
    api_key: str, prompt: str, size: str, style: str, n: int
) -> list[bytes]:
    """Generate via Recraft API."""
    import requests

    # Recraft has its own style system
    recraft_style = "vector_illustration" if style == "scientific" else "any"
    width, height = _parse_size(size)

    results = []

    for _ in range(n):
        try:
            resp = requests.post(
                "https://external.api.recraft.ai/v1/images/generations",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "prompt": _enhance_prompt(prompt, style, "recraft"),
                    "style": recraft_style,
                    "size": {"width": width, "height": height},
                    "model": "recraft-v3",
                },
                timeout=60,
            )

            if resp.status_code == 200:
                data = resp.json()
                img_url = data.get("data", [{}])[0].get("url", "")
                if img_url:
                    results.append(_download_image(img_url))
            elif resp.status_code == 429:
                time.sleep(3)
                continue
            else:
                raise RuntimeError(f"Recraft API 返回错误 ({resp.status_code}): {resp.text[:200]}")
        except Exception as e:
            raise RuntimeError(f"Recraft 生成失败: {e}")

    return results


_register_generator("recraft", _generate_recraft)


# --- Prompt builders for image generation ---

def _enhance_prompt(prompt: str, style: str, provider_id: str) -> str:
    """Build a detailed, structured image generation prompt optimized for each provider."""
    base = prompt.strip()

    if provider_id == "nano_banana":
        return _build_nano_banana_prompt(base, style)
    elif provider_id == "gpt_image":
        return _build_gpt_image_prompt(base, style)
    elif provider_id == "recraft":
        return _build_recraft_prompt(base, style)
    elif provider_id == "qwen_image":
        return _build_qwen_prompt(base, style)
    return base


def _build_nano_banana_prompt(base: str, style: str) -> str:
    """Nano Banana 2 / Gemini — following the verified prompt structure from
    Leey21/awesome-ai-research-writing (MSRA/PKU/SJTU researchers)."""
    return (
        f"You are an expert Scientific Illustrator for top-tier academic journals "
        f"in materials science and civil engineering (Cement and Concrete Research, "
        f"Construction and Building Materials).\n\n"
        f"Your task is to generate a professional scientific diagram based on "
        f"the following description.\n\n"
        f"**Description:**\n"
        f"{base}\n\n"
        f"**Visual Style Requirements:**\n"
        f"1. Style: Flat vector illustration, clean lines, academic aesthetic. "
        f"Similar to figures in top materials science journals.\n"
        f"2. Layout: Organized logical flow. Group related components clearly.\n"
        f"3. Color Palette: Professional muted tones — use blues, grays, "
        f"and earth tones. White background. Avoid neon and pure black.\n"
        f"4. Text Rendering: You MUST include legible text labels for all "
        f"key components, phases, materials, and reactions mentioned in the description.\n"
        f"5. For mechanism/reaction diagrams: Show reactants → intermediates → products "
        f"with clear solid arrows. Use dashed arrows for secondary/catalytic effects.\n"
        f"6. For comparison charts: Use clean grouped bar charts with readable axis labels, "
        f"error bars where applicable, and a clear legend.\n\n"
        f"**Negative Constraints:**\n"
        f"- NO photorealistic photos or 3D renderings\n"
        f"- NO dark backgrounds or gradients\n"
        f"- NO unreadable, garbled, or misaligned text\n"
        f"- NO overly bright or saturated colors\n"
        f"- NO cluttered or crowded layout — maintain breathing space\n"
        f"- NO messy sketch-like or hand-drawn appearance\n\n"
        f"**Generation Instruction:**\n"
        f"Highlight the core process or relationship described. "
        f"Ensure all connections and labels are scientifically accurate."
    )


def _build_gpt_image_prompt(base: str, style: str) -> str:
    """GPT Image 1.5 / DALL-E 3 — excels at instruction following."""
    return (
        f"A professional academic scientific diagram for a materials science journal. "
        f"White background, flat vector illustration style, clean lines. "
        f"Professional color palette: muted blues, grays, earth tones. "
        f"All elements must have clear readable English labels. "
        f"Logical flow, organized layout, suitable for SCI publication. "
        f"NO photorealistic elements, NO dark backgrounds, NO 3D shading. "
        f"Content: {base}"
    )


def _build_recraft_prompt(base: str, style: str) -> str:
    """Recraft v3 — strongest at clean vector graphics and flowcharts."""
    return (
        f"Clean academic vector illustration for a scientific journal: {base}. "
        f"Flat vector style, white background, professional muted color palette, "
        f"clear labels, organized layout, clean geometric shapes and arrows. "
        f"Suitable for SCI publication. NO photorealistic or 3D elements."
    )


def _build_qwen_prompt(base: str, style: str) -> str:
    """Qwen Wanx — excels at Chinese-language prompts and academic illustrations."""
    return (
        f"专业的学术科研插图，用于材料科学期刊发表。"
        f"白色背景，扁平矢量风格，清晰线条。"
        f"专业配色：柔和的蓝色、灰色、大地色调。"
        f"所有元素必须有清晰可读的中英文标签。"
        f"逻辑清晰，布局合理，适合SCI发表。"
        f"不要照片级真实感，不要深色背景，不要3D渲染。"
        f"内容：{base}"
    )


def _generate_qwen_image(
    api_key: str, prompt: str, size: str, style: str, n: int
) -> list[bytes]:
    """Generate images via Qwen Wanx (DashScope) — async task submission + polling."""
    import requests
    import time

    enhanced = _build_qwen_prompt(prompt, style)
    w, h = _parse_size(size)
    size_str = f"{w}*{h}"
    results = []
    endpoint = "https://dashscope.aliyuncs.com/api/v1/services/aigc/text2image/image-synthesis"

    for idx in range(n):
        try:
            # Submit async task
            resp = requests.post(
                endpoint,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                    "X-DashScope-Async": "enable",
                },
                json={
                    "model": "wanx2.1-t2i-turbo",
                    "input": {"prompt": enhanced},
                    "parameters": {"size": size_str, "n": 1},
                },
                timeout=60,
            )
            if resp.status_code != 200:
                err_msg = resp.json().get("message", resp.text[:300])
                raise RuntimeError(f"DashScope 调用失败 (HTTP {resp.status_code}): {err_msg}")

            data = resp.json()
            task_id = data.get("output", {}).get("task_id", "")
            if not task_id:
                raise RuntimeError(f"DashScope 响应异常: {resp.text[:300]}")

            # Poll for completion
            task_url = f"https://dashscope.aliyuncs.com/api/v1/tasks/{task_id}"
            for _poll in range(45):  # max 90s
                time.sleep(2)
                task_resp = requests.get(
                    task_url,
                    headers={"Authorization": f"Bearer {api_key}"},
                    timeout=30,
                )
                if task_resp.status_code != 200:
                    continue
                task_data = task_resp.json()
                status = task_data.get("output", {}).get("task_status", "")
                if status == "SUCCEEDED":
                    results_list = task_data.get("output", {}).get("results", [])
                    if results_list:
                        img_url = results_list[0].get("url", "")
                        if img_url:
                            results.append(_download_image(img_url))
                        else:
                            raise RuntimeError("DashScope 任务成功但无图片 URL")
                    break
                elif status == "FAILED":
                    raise RuntimeError(
                        f"Qwen Wanx 任务失败: {task_data.get('message', '')}"
                    )
            else:
                raise RuntimeError(f"Qwen Wanx 任务轮询超时 (90s), task_id: {task_id}")

        except RuntimeError:
            raise
        except Exception as e:
            raise RuntimeError(f"Qwen Wanx 生成失败 (第{idx+1}张): {e}")

    return results

_register_generator("qwen_image", _generate_qwen_image)


def _size_to_aspect(size: str) -> str:
    """Convert size string to aspect ratio for Nano Banana."""
    mapping = {
        "1024x1024": "1:1",
        "1024x1792": "9:16",
        "1792x1024": "16:9",
        "1024x1536": "3:4",
        "1536x1024": "4:3",
    }
    return mapping.get(size, "1:1")


def _parse_size(size: str) -> tuple[int, int]:
    """Parse 'WxH' string to (width, height) tuple."""
    try:
        w, h = size.split("x")
        return int(w), int(h)
    except Exception:
        return 1024, 1024


# --- Figure description extraction from generated text ---

def extract_figure_descriptions(text: str) -> list[dict]:
    """Parse figure descriptions from the generated literature review text.

    Expected format in the text:
    ```
    [FIGURE: 标题]
    描述文字...
    [/FIGURE]
    ```
    """
    import re
    figures = []
    pattern = re.compile(r'\[FIGURE:\s*(.+?)\]\s*\n(.*?)\n\s*\[/FIGURE\]', re.DOTALL)
    for match in pattern.finditer(text):
        title = match.group(1).strip()
        description = match.group(2).strip()
        figures.append({"title": title, "description": description})
    return figures


def build_figure_prompt(fig: dict, field: str = "building materials") -> str:
    """Build a base figure description. The provider-specific _enhance_prompt()
    will wrap it with detailed style instructions before sending to the API."""
    return (
        f"Topic: {fig['title']}\n"
        f"Field: {field} (cement, concrete, geopolymers, cementitious materials)\n"
        f"Description: {fig['description']}"
    )
