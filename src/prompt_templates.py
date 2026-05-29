"""Prompt building for different output modes."""

import os
from dataclasses import dataclass
from string import Template

from src.session_manager import KEY_LANGUAGE
from .token_counter import truncate_paper_text, estimate_tokens

PROMPTS_DIR = os.path.join(os.path.dirname(__file__), "..", "prompts")

LANGUAGE_MAP = {
    "zh": "Chinese (中文)",
    "en": "English",
    "mixed": "English",
}

FIELD_DEFAULT = "materials_science"

# 学科分类（参照国务院学位委员会学科分类）
RESEARCH_FIELDS = {
    "理学": {
        "mathematics": "数学",
        "physics": "物理学",
        "chemistry": "化学",
        "biology": "生物学",
        "geography": "地理学",
        "geology": "地质学",
        "atmospheric_science": "大气科学",
        "marine_science": "海洋科学",
        "ecology": "生态学",
        "statistics": "统计学",
    },
    "工学": {
        "materials_science": "材料科学与工程",
        "civil_engineering": "土木工程",
        "chemical_engineering": "化学工程与技术",
        "environmental_engineering": "环境科学与工程",
        "mechanical_engineering": "机械工程",
        "electrical_engineering": "电气工程",
        "computer_science": "计算机科学与技术",
        "hydraulic_engineering": "水利工程",
        "mining_engineering": "矿业工程",
        "petroleum_engineering": "石油与天然气工程",
        "textile_engineering": "纺织科学与工程",
        "aerospace_engineering": "航空宇航科学与技术",
        "biomedical_engineering": "生物医学工程",
        "food_science": "食品科学与工程",
    },
    "农学": {
        "agronomy": "农学",
        "horticulture": "园艺学",
        "plant_protection": "植物保护",
        "animal_science": "畜牧学",
        "veterinary_medicine": "兽医学",
        "forestry": "林学",
        "fisheries": "水产学",
    },
    "医学": {
        "basic_medicine": "基础医学",
        "clinical_medicine": "临床医学",
        "pharmacy": "药学",
        "traditional_chinese_medicine": "中医学",
        "public_health": "公共卫生与预防医学",
    },
    "交叉学科": {
        "nanoscience": "纳米科学与工程",
        "energy_science": "能源科学与工程",
        "environmental_science": "环境科学",
        "data_science": "数据科学与大数据技术",
        "artificial_intelligence": "人工智能",
    },
}

# 扁平化 {key: 中文名}，供下拉选择
FIELD_OPTIONS = {}
for _category, _fields in RESEARCH_FIELDS.items():
    for _key, _name in _fields.items():
        FIELD_OPTIONS[_key] = _name

# 英文领域描述映射（用于图片生成 prompt）
FIELD_ENGLISH = {
    "mathematics": "mathematics",
    "physics": "physics",
    "chemistry": "chemistry",
    "biology": "biology",
    "geography": "geography",
    "geology": "geology",
    "atmospheric_science": "atmospheric science",
    "marine_science": "marine science",
    "ecology": "ecology",
    "statistics": "statistics",
    "materials_science": "materials science and engineering (metals, ceramics, polymers, composites, cement, concrete, geopolymers, cementitious materials)",
    "civil_engineering": "civil engineering (structures, geotechnics, construction materials, concrete, steel)",
    "chemical_engineering": "chemical engineering",
    "environmental_engineering": "environmental science and engineering",
    "mechanical_engineering": "mechanical engineering",
    "electrical_engineering": "electrical engineering",
    "computer_science": "computer science and technology",
    "hydraulic_engineering": "hydraulic engineering",
    "mining_engineering": "mining engineering",
    "petroleum_engineering": "petroleum engineering",
    "textile_engineering": "textile science and engineering",
    "aerospace_engineering": "aerospace science and technology",
    "biomedical_engineering": "biomedical engineering",
    "food_science": "food science and engineering",
    "agronomy": "agronomy and crop science",
    "horticulture": "horticulture",
    "plant_protection": "plant protection",
    "animal_science": "animal science",
    "veterinary_medicine": "veterinary medicine",
    "forestry": "forestry",
    "fisheries": "fisheries science",
    "basic_medicine": "basic medical sciences",
    "clinical_medicine": "clinical medicine",
    "pharmacy": "pharmacy and pharmaceutical sciences",
    "traditional_chinese_medicine": "traditional Chinese medicine",
    "public_health": "public health and preventive medicine",
    "nanoscience": "nanoscience and nanotechnology",
    "energy_science": "energy science and engineering",
    "environmental_science": "environmental science",
    "data_science": "data science and big data technology",
    "artificial_intelligence": "artificial intelligence",
}

MODE_LABELS = {
    "literature_review": "Literature Review",
    "conference_paper": "Conference Paper",
    "custom": "Custom",
}

MODE_LABELS_ZH = {
    "literature_review": "文献综述",
    "conference_paper": "小论文 (SCI Research Article)",
    "custom": "自定义",
}


@dataclass
class OutputConfig:
    mode: str = "literature_review"
    language: str = "zh"
    field: str = "materials_science"
    topic: str = ""
    focus_area: str = ""
    target_length: int = 5000
    citation_style: str = "numbered"
    include_tables: bool = True
    custom_instructions: str = ""


def _load_template(name: str) -> Template:
    """Load a prompt template file, cache in memory."""
    filepath = os.path.join(PROMPTS_DIR, f"{name}.txt")
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Template not found: {filepath}")
    with open(filepath, "r", encoding="utf-8") as f:
        return Template(f.read())


def _format_paper(paper, index: int, cap_tokens: int = 15000) -> str:
    """Format a single paper into a structured text block."""
    text, was_truncated = truncate_paper_text(paper, cap_tokens)
    block = (
        f"### [{index}] {paper.title}\n"
        f"- Authors: {paper.authors}\n"
        f"- Language: {paper.language}\n"
        f"- Pages: {paper.page_count} | Size: {paper.file_size_kb} KB\n"
        f"- Full Text:\n{text}\n"
    )
    if was_truncated:
        block += "(Note: text was truncated to fit token limits)\n"
    return block


def _format_papers_text(papers: list, cap_tokens: int = 15000) -> str:
    """Format all selected papers into the papers section."""
    selected = [p for p in papers if p.selected]
    if not selected:
        return "(No papers selected)"

    blocks = []
    for i, paper in enumerate(selected, 1):
        blocks.append(_format_paper(paper, i, cap_tokens))
    return "\n---\n".join(blocks)


def build_system_prompt(mode: str, language: str, field_name: str = "") -> str:
    """Build the system prompt (persona + core rules)."""
    field_name = field_name or FIELD_OPTIONS.get(FIELD_DEFAULT, "材料科学与工程")
    mode_name = MODE_LABELS_ZH.get(mode, "学术写作")

    if language == "zh":
        return (
            f"你是{field_name}领域的资深研究员，同时担任本领域顶级期刊的审稿人。\n\n"
            f"核心原则：\n"
            f"1. 批判性综合：绝不逐篇罗列摘要，必须将文献按主题重新组织，交叉对比各项研究的观点、方法和结论。\n"
            f"2. 数据真实性：所有数值和实验细节必须来自原文，信息缺失时如实说明，绝不编造。\n"
            f"3. 去AI味：拒绝空洞华丽的词汇堆砌，使用当代学者自然的学术中文写作。\n"
            f"4. 引用规范：引用时使用方括号编号，如[1]、[2,3]、[1-4]。\n"
            f"5. 输出格式：使用Markdown格式，不输出与正文无关的对话。"
        )
    else:
        return (
            f"You are a senior researcher in {field_name}, also serving as a reviewer for "
            f"top-tier journals in this domain.\n\n"
            f"Core principles:\n"
            f"1. Critical synthesis: Never summarize papers one by one. Reorganize by themes; "
            f"cross-compare viewpoints, methods, and conclusions.\n"
            f"2. Factual accuracy: All numbers and experimental details must come from the source "
            f"texts. If information is missing, state it plainly—never fabricate.\n"
            f"3. De-AI-ification: Reject hollow, florid vocabulary. Write like a real scholar—"
            f"concise, precise, natural.\n"
            f"4. Citations: Use bracket numbering, e.g., [1], [2,3], [1-4].\n"
            f"5. Output: Use Markdown formatting. Do not output any meta-commentary."
        )


def build_user_prompt(
    mode: str,
    papers: list,
    config: OutputConfig,
    per_paper_cap: int = 15000,
    format_requirements: str = "",
) -> str:
    """Build the complete user prompt by filling the appropriate template."""
    template = _load_template(mode)
    selected = [p for p in papers if p.selected]
    papers_text = _format_papers_text(papers, per_paper_cap)

    lang_full = LANGUAGE_MAP.get(config.language, "English")
    field_name = FIELD_OPTIONS.get(config.field, "材料科学与工程")

    table_instruction = (
        "Include comparative tables summarizing key findings across papers."
        if config.include_tables else ""
    )

    extra_rules = ""
    if config.language == "zh":
        extra_rules = (
            "- 使用中文写作，遵循中文学术规范（GB/T 7714 引用格式）\n"
            "- 使用全角标点符号（，。；：""）\n"
            "- 术语处理：国际通用的专业缩写（如SEM、XRD、TGA）保留英文，"
            "中文通用的术语使用中文\n"
            "- 句式：使用短句为主，避免英式长定语堆砌；尽量不用""被""字句"
        )
    else:
        extra_rules = (
            "- Use standard academic English with formal register\n"
            "- Avoid contractions (use 'it is' not 'it's', 'does not' not 'doesn't')\n"
            "- Prefer simple, precise words over obscure vocabulary\n"
            "- Use present tense for describing methods and findings unless referring to specific past events"
        )
    if config.focus_area:
        extra_rules += f"\n- 重点关注方向：{config.focus_area}" if config.language == "zh" else f"\n- Focus especially on: {config.focus_area}"

    # 格式要求
    if format_requirements:
        extra_rules += f"\n- **期刊格式要求**：请严格按照以下期刊格式要求排版论文：\n{format_requirements}"

    return template.safe_substitute(
        field=field_name,
        language_full=lang_full,
        language=config.language,
        topic=config.topic or "the provided research area",
        focus_area=config.focus_area or "general research trends and findings",
        target_length=str(config.target_length),
        intro_words=str(int(config.target_length * 0.15)),
        body_words=str(int(config.target_length * 0.65)),
        gap_words=str(int(config.target_length * 0.10)),
        abstract_words=str(int(config.target_length * 0.05)),
        citation_style=config.citation_style,
        table_instruction=table_instruction,
        extra_rules=extra_rules,
        custom_instructions=config.custom_instructions or "Please synthesize the provided papers.",
        papers_text=papers_text,
        paper_count=str(len(selected)),
    )


def build_full_request(
    mode: str,
    papers: list,
    config: OutputConfig,
    per_paper_cap: int = 15000,
    format_requirements: str = "",
) -> tuple[str, str]:
    """Build system prompt + user prompt pair for the API call."""
    field_name = FIELD_OPTIONS.get(config.field, "材料科学与工程")
    system = build_system_prompt(mode, config.language, field_name)
    user = build_user_prompt(mode, papers, config, per_paper_cap, format_requirements)
    return system, user


def build_outline_prompt(
    papers: list,
    config: OutputConfig,
    per_paper_cap: int = 15000,
) -> str:
    """Build a prompt to generate a paper outline and Mermaid architecture diagram."""
    selected = [p for p in papers if p.selected]
    field_name = FIELD_OPTIONS.get(config.field, "材料科学与工程")
    papers_summary = _format_outline_papers(papers, per_paper_cap)
    mode_name = MODE_LABELS_ZH.get(config.mode, "论文")

    lang_instr = "中文" if config.language == "zh" else "in English"

    content_design = ""
    if config.focus_area:
        content_design = f"\n## 使用者的内容设计思路\n以下为使用者对论文内容的思考和倾向，请严格遵循：\n{config.focus_area}\n"

    outline_style = (
        "## 论文标题\n"
        "*标题：用一句话概括核心发现，不超过25字*\n\n"
        "## 第一章 引言（预计X字）\n"
        "- **背景**：[用一句话概括研究背景，标注引用]\n"
        "- **现存问题**：[当前研究缺口或争议]\n"
        "- **本文目标**：[明确的研究目标]\n"
        "- **创新点**：[1-2个核心创新]\n\n"
        "## 第二章 [章节名]（预计X字）\n"
        "- **要点1**：[说明，标注引用]\n"
        "- **要点2**：[说明，标注引用]\n"
        "- **要点3**：[说明，标注引用]\n\n"
        "...（按此格式写完所有章节）\n\n"
        "## 第N章 结论与展望（预计X字）\n"
        "- **核心结论1**：[基于文献的具体结论]\n"
        "- **核心结论2**：...\n"
        "- **研究展望**：[未来方向]"
    ) if config.language == "zh" else (
        "## Title\n"
        "*Concise title summarizing the core finding (max 25 words)*\n\n"
        "## 1. Introduction (~X words)\n"
        "- **Background**: [1 sentence with citations]\n"
        "- **Research Gap**: [The problem]\n"
        "- **Objective**: [Clear goal]\n"
        "- **Novelty**: [1-2 key innovations]\n\n"
        "## 2. [Chapter Title] (~X words)\n"
        "- **Point 1**: [Description with citations]\n"
        "- **Point 2**: ...\n\n"
        "...\n\n"
        "## N. Conclusions (~X words)\n"
        "- **Finding 1**: [Specific conclusion]\n"
        "- **Outlook**: [Future directions]"
    )

    return (
        f"你是{field_name}领域的研究员，正在准备一篇{mode_name}。\n\n"
        f"请基于以下{len(selected)}篇论文，用{lang_instr}完成两步：\n\n"
        f"## 第一步：生成论文大纲\n"
        f"### 格式要求（严格遵循此格式）\n"
        f"{outline_style}\n\n"
        f"### 内容要求\n"
        f"- 每个要点控制在1-2句话，精炼不啰嗦\n"
        f"- 所有事实性陈述必须标注引用编号，如[1]、[2,3]\n"
        f"- 章节数控制在5-8章，层次分明\n"
        f"- 字数预估合理，核心章节占比最大\n"
        f"{content_design}\n"
        f"## 第二步：生成架构图\n"
        f"根据论文内容，从以下 Mermaid 图表类型中选择最合适的一种绘制。\n\n"
        f"### 可选类型（按推荐顺序）\n"
        f"1. **flowchart TD**（默认，适用大多数论文）\n"
        f"   - 用 `subgraph` 分区（如「研究背景」「理论基础」「实验方法」「结果讨论」「结论展望」）\n"
        f"   - `classDef` 定义配色类（蓝=理论，绿=方法，橙=结果，灰=背景），统一使用\n"
        f"   - 节点形状区分含义：`[]`=概念/章节，`{{}}`=判断/转折，`[()]`=数据/实验\n"
        f"   - 节点 15-30 个，关键词 4-10 字\n"
        f"   - 核心逻辑链路用加粗或虚线箭头\n"
        f"2. **block-beta**（适合层次化体系结构、多尺度模型、模块化组织架构）\n"
        f"   - 用 columns 定义层数和列数，标注块内名称\n"
        f"   - 适合{field_name}领域的微观结构、层次模型、多尺度架构等\n"
        f"3. **mindmap**（适合概念分类、研究热点聚类、主题谱系）\n"
        f"   - 根节点=核心主题，二级=子方向，三级=具体研究点\n"
        f"   - 不同分支用不同色系\n"
        f"4. **timeline**（适合技术演进、研究阶段、学说发展史）\n"
        f"   - 标注关键时间节点和里程碑发现\n"
        f"5. **sankey**（适合物质流、能量流、影响因素权重分配）\n"
        f"   - 左=来源/输入，中=过程/机制，右=结果/输出\n"
        f"6. **quadrantChart**（适合多维度性能对比、方案综合评价）\n"
        f"   - X/Y 轴各代表一个评价维度，将材料/方法标入象限\n\n"
        f"### 通用要求\n"
        f"- 节点文字用中文（中文论文）或 English（英文论文）\n"
        f"- 配色专业协调：蓝(#2563EB)为主色，辅以绿(#10B981)、橙(#F59E0B)、灰(#6B7280)\n"
        f"- 避免裸 flowchart 无样式——至少使用 classDef 上色 + subgraph 分区\n"
        f"- **节点文字规范**（重要，避免解析错误）：\n"
        f"  - 禁止在节点内使用括号 `()`、`[]`、`{{}}`，会被误解析为节点形状语法\n"
        f"  - 化学式/公式用简写：Ca5(SiO4)2SO4 → C₅S₂S̅ 或 Ca-silicate-sulfate\n"
        f"  - 如需换行用 `<br/>`（自闭合），禁止裸 `<br>` 或其他 HTML 标签\n"
        f"  - 节点文字控制在 4-10 字，避免长句\n\n"
        f"## 输出顺序\n"
        f"1. 先输出完整大纲\n"
        f"2. 然后输出 ```mermaid 代码块（前后不要多余文字）\n\n"
        f"---\n# 论文列表\n{papers_summary}"
    )


def _format_outline_papers(papers: list, cap_tokens: int = 5000) -> str:
    """Format papers for outline generation — shorter cap than full generation."""
    selected = [p for p in papers if p.selected]
    if not selected:
        return "(无)"

    from .token_counter import truncate_paper_text

    blocks = []
    for i, paper in enumerate(selected, 1):
        text, _ = truncate_paper_text(paper, cap_tokens)
        blocks.append(
            f"### [{i}] {paper.title}\n"
            f"Authors: {paper.authors}\n"
            f"Abstract: {paper.abstract[:300]}\n"
        )
    return "\n---\n".join(blocks)


def get_field_english(field_key: str) -> str:
    """Get English description for a field, used for image generation prompts."""
    return FIELD_ENGLISH.get(field_key, FIELD_ENGLISH.get(FIELD_DEFAULT, "materials science"))


# 二级学科英文显示名
FIELD_NAMES_EN = {
    "mathematics": "Mathematics",
    "physics": "Physics",
    "chemistry": "Chemistry",
    "biology": "Biology",
    "geography": "Geography",
    "geology": "Geology",
    "atmospheric_science": "Atmospheric Science",
    "marine_science": "Marine Science",
    "ecology": "Ecology",
    "statistics": "Statistics",
    "materials_science": "Materials Science & Engineering",
    "civil_engineering": "Civil Engineering",
    "chemical_engineering": "Chemical Engineering",
    "environmental_engineering": "Environmental Engineering",
    "mechanical_engineering": "Mechanical Engineering",
    "electrical_engineering": "Electrical Engineering",
    "computer_science": "Computer Science & Technology",
    "hydraulic_engineering": "Hydraulic Engineering",
    "mining_engineering": "Mining Engineering",
    "petroleum_engineering": "Petroleum Engineering",
    "textile_engineering": "Textile Engineering",
    "aerospace_engineering": "Aerospace Engineering",
    "biomedical_engineering": "Biomedical Engineering",
    "food_science": "Food Science & Engineering",
    "agronomy": "Agronomy",
    "horticulture": "Horticulture",
    "plant_protection": "Plant Protection",
    "animal_science": "Animal Science",
    "veterinary_medicine": "Veterinary Medicine",
    "forestry": "Forestry",
    "fisheries": "Fisheries",
    "basic_medicine": "Basic Medicine",
    "clinical_medicine": "Clinical Medicine",
    "pharmacy": "Pharmacy",
    "traditional_chinese_medicine": "Traditional Chinese Medicine",
    "public_health": "Public Health",
    "nanoscience": "Nanoscience & Engineering",
    "energy_science": "Energy Science & Engineering",
    "environmental_science": "Environmental Science",
    "data_science": "Data Science & Big Data",
    "artificial_intelligence": "Artificial Intelligence",
}

# 学科大类英文显示名
FIELD_CATEGORIES_EN = {
    "理学": "Natural Sciences",
    "工学": "Engineering",
    "农学": "Agriculture",
    "医学": "Medicine",
    "交叉学科": "Interdisciplinary",
}


def get_field_display_name(key: str) -> str:
    """Get field display name based on current UI language."""
    try:
        import streamlit as st
        lang = st.session_state.get(KEY_LANGUAGE, "zh")
    except Exception:
        lang = "zh"
    if lang == "en":
        return FIELD_NAMES_EN.get(key, FIELD_OPTIONS.get(key, key))
    return FIELD_OPTIONS.get(key, key)


def get_field_category_display_name(cat_zh: str) -> str:
    """Get field category display name based on current UI language."""
    try:
        import streamlit as st
        lang = st.session_state.get(KEY_LANGUAGE, "zh")
    except Exception:
        lang = "zh"
    if lang == "en":
        return FIELD_CATEGORIES_EN.get(cat_zh, cat_zh)
    return cat_zh


# ============================================================================
# Translation prompt builder
# ============================================================================

def build_translate_prompt(
    paper_title: str,
    source_text: str,
    source_lang: str,
    target_lang: str,
    field_name: str,
    scope: str = "全文",
    glossary: str = "",
    previous_context: str = "",
    chunk_info: str = "",
) -> str:
    """Build a prompt for academic paper translation.

    Args:
        paper_title: Title of the paper being translated.
        source_text: The full text (or current chunk) to translate.
        source_lang: Source language label (e.g. "中文", "English").
        target_lang: Target language label (e.g. "中文", "English").
        field_name: The academic field name for domain-specific terminology.
        scope: What to translate — "全文" or "摘要".
        glossary: Pre-extracted bilingual term pairs for consistency.
        previous_context: Last ~200 chars of the previous chunk's translation.
        chunk_info: Optional "Chunk X of N" context for chunked translation.
    """
    template = _load_template("translate")

    target_label = "Chinese (中文)" if target_lang == "zh" else "English"
    source_label = source_lang if source_lang != "auto" else "the original language"

    # Build chunk context section
    chunk_context = ""
    if chunk_info:
        chunk_context = f"\n**注意**：这是分段翻译的{chunk_info}。请只翻译本段内容，保持与前段译文风格一致。"
        if previous_context:
            chunk_context += f"\n\n## 上文译文（衔接参考）\n{previous_context}\n"

    # Build glossary section
    glossary_section = ""
    if glossary:
        glossary_section = f"\n## 术语表（请严格按以下译法翻译）\n{glossary}\n"

    # Build output format: 中→英 时增加直译对照，方便核对
    if target_lang == "zh":
        output_format = "- 直接输出翻译结果，不要添加任何额外说明、备注或免责声明\n- 保持原文的段落分隔（空行）"
    else:
        output_format = (
            "- Part 1 [Translation]：输出翻译成英文后的内容本身，保持段落分隔\n"
            "- Part 2 [Literal Back-translation]：将译文直译回中文（用于核对逻辑是否符合原意），标注为 `[对照]`\n"
            "- 除以上两部分外，不要输出任何多余的对话或解释"
        )

    return template.substitute(
        field=field_name,
        source_lang=source_label,
        target_lang=target_label,
        scope=scope,
        source_text=source_text,
        chunk_context=chunk_context,
        glossary_section=glossary_section,
        output_format=output_format,
    )


# ============================================================================
# Text optimization (polish / expand-shrink / de-AI) prompt builders
# ============================================================================

def build_polish_prompt(source_text: str, field_name: str, language: str) -> str:
    template = _load_template("polish")
    lang_full = "中文" if language == "zh" else "English"
    return template.substitute(
        field=field_name,
        language_full=lang_full,
        source_text=source_text,
    )


def build_expand_shrink_prompt(source_text: str, field_name: str, language: str,
                                operation: str, target_description: str, strategy: str) -> str:
    template = _load_template("expand_shrink")
    lang_full = "中文" if language == "zh" else "English"
    return template.substitute(
        field=field_name,
        language_full=lang_full,
        operation=operation,
        target_description=target_description,
        strategy=strategy,
        source_text=source_text,
    )


def build_deai_prompt(source_text: str, field_name: str, language: str) -> str:
    template = _load_template("deai")
    lang_full = "中文" if language == "zh" else "English"
    if language == "zh":
        banned = ("- 中文禁用：值得注意的是、毋庸置疑、不可磨灭、深刻地、范式转移、耦合、赋能、倒逼、保驾护航\n"
                  "- 英文禁用：delve into, leverage (作动词), tapestry, notably, intricate, profound, underscore, pivotal, showcase")
    else:
        banned = ("- Banned words: delve into, leverage (as verb), tapestry, notably, intricate, profound, underscore, "
                  "pivotal, showcase (use show/present), depict (use describe/show), accentuate, elucidate")
    return template.substitute(
        field=field_name,
        language_full=lang_full,
        banned_words=banned,
        source_text=source_text,
    )
