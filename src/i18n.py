"""LitFlow i18n — centralized Chinese/English translation dictionary.

Usage:
    from src.i18n import t, get_lang
    st.markdown(t("sidebar.title"))
    st.write(t("upload.file_count", count=5))
"""

import streamlit as st
from src.session_manager import KEY_LANGUAGE

TRANSLATIONS = {
    # ===== 品牌栏 / Brand Bar =====
    "brand.tagline": {
        "zh": "AI 驱动的学术写作助手 · 从文献到论文，一气呵成",
        "en": "AI-Powered Academic Writing Assistant · From Literature to Paper, Seamlessly",
    },
    "brand.step_upload": {"zh": "上传", "en": "Upload"},
    "brand.step_review": {"zh": "审阅", "en": "Review"},
    "brand.step_configure": {"zh": "配置", "en": "Configure"},
    "brand.step_generate": {"zh": "生成", "en": "Generate"},
    "brand.step_export": {"zh": "导出", "en": "Export"},

    # ===== 侧边栏 / Sidebar =====
    "sidebar.title": {"zh": "📚 设置", "en": "📚 Settings"},
    "sidebar.text_ai": {"zh": "📝 文本 AI", "en": "📝 Text AI"},
    "sidebar.provider": {"zh": "提供商", "en": "Provider"},
    "sidebar.model": {"zh": "模型", "en": "Model"},
    "sidebar.model_help": {
        "zh": "DeepSeek V4 Pro 支持 1M 上下文，性价比高；Claude 系列模型能力更强。",
        "en": "DeepSeek V4 Pro supports 1M context, great value; Claude series offers stronger reasoning.",
    },
    "sidebar.token_gauge": {"zh": "Token 用量", "en": "Token Usage"},
    "sidebar.token_used": {"zh": "已用", "en": "Used"},
    "sidebar.token_papers": {"zh": "论文", "en": "Papers"},
    "sidebar.token_remaining": {"zh": "剩余", "en": "Remaining"},
    "sidebar.token_no_papers": {"zh": "尚未加载论文", "en": "No papers loaded yet"},
    "sidebar.token_selected_count": {
        "zh": "已选中 {count} 篇论文",
        "en": "{count} paper(s) selected",
    },
    "sidebar.token_exceeded": {
        "zh": "Token 预算超限！请减少论文或缩短输出长度。",
        "en": "Token budget exceeded! Reduce papers or output length.",
    },
    "sidebar.token_critical": {
        "zh": "接近 Token 上限，建议减少论文数量。",
        "en": "Near token limit; consider reducing paper count.",
    },
    "sidebar.token_high": {
        "zh": "Token 用量较高，但仍在安全范围内。",
        "en": "Token usage is high but within safe range.",
    },
    "sidebar.image_gen": {"zh": "🖼️ 图片生成", "en": "🖼️ Image Generation"},
    "sidebar.image_model": {"zh": "图片生成模型", "en": "Image Model"},
    "sidebar.image_model_help": {"zh": "选择用于生成论文配图的 AI 模型", "en": "Select AI model for figure generation"},
    "sidebar.api_guide": {"zh": "📖 API Key 获取指引", "en": "📖 API Key Guide"},
    "sidebar.api_guide_fee": {"zh": "费用", "en": "Cost"},
    "sidebar.api_guide_table_header": {
        "zh": "| 模型 | 价格 | 最适合 |\n|------|------|--------|",
        "en": "| Model | Price | Best For |\n|------|------|--------|",
    },
    "sidebar.api_guide_nano_row": {
        "zh": "| Nano Banana 2 | ~$0.05/张 | 机制图、标注图、学术海报 |",
        "en": "| Nano Banana 2 | ~$0.05/img | Mechanism & annotation diagrams, posters |",
    },
    "sidebar.api_guide_gpt_row": {
        "zh": "| GPT Image 1.5 | ~$0.08/张 | 综合性学术配图 |",
        "en": "| GPT Image 1.5 | ~$0.08/img | General academic figures |",
    },
    "sidebar.api_guide_recraft_row": {
        "zh": "| Recraft v3 | ~$0.03/张 | 流程图、框架图、矢量图 |",
        "en": "| Recraft v3 | ~$0.03/img | Flowcharts, frameworks, vector graphics |",
    },
    "sidebar.remember": {"zh": "💾 记住 API Key", "en": "💾 Remember API Key"},
    "sidebar.remember_help": {
        "zh": "勾选后，API Key 将保存到本机，下次启动自动填入。不勾选则仅本次会话有效。",
        "en": "When checked, API keys are saved locally and auto-filled on next launch. Otherwise session-only.",
    },
    "sidebar.modify_btn": {"zh": "修改", "en": "Edit"},
    "sidebar.api_key_warning_text": {
        "zh": "请先输入{which} AI Key",
        "en": "Please enter {which} AI Key first",
    },
    "sidebar.api_key_warning_text_short": {"zh": "文本", "en": "text"},
    "sidebar.api_key_warning_img_short": {"zh": "图片", "en": "image"},
    "sidebar.footer": {
        "zh": "⚡ LitFlow v2.0\n\nAI 驱动的文献综述与论文写作工具。",
        "en": "⚡ LitFlow v2.0\n\nAI-powered literature review & paper writing tool.",
    },
    "sidebar.language": {"zh": "🌐 界面语言", "en": "🌐 Language"},

    # ===== API Key 输入 / API Key Input =====
    "apikey.label_deepseek": {"zh": "DeepSeek API Key", "en": "DeepSeek API Key"},
    "apikey.label_claude": {"zh": "Anthropic API Key", "en": "Anthropic API Key"},
    "apikey.placeholder_deepseek": {"zh": "sk-...", "en": "sk-..."},
    "apikey.placeholder_claude": {"zh": "sk-ant-...", "en": "sk-ant-..."},
    "apikey.help_deepseek": {
        "zh": "在 https://platform.deepseek.com 获取",
        "en": "Get at https://platform.deepseek.com",
    },
    "apikey.help_claude": {
        "zh": "在 https://console.anthropic.com 获取",
        "en": "Get at https://console.anthropic.com",
    },
    "apikey.label_qwen": {"zh": "DashScope API Key (通义)", "en": "DashScope API Key (Qwen)"},
    "apikey.label_openai": {"zh": "OpenAI API Key", "en": "OpenAI API Key"},
    "apikey.label_zhipu": {"zh": "智谱 API Key", "en": "Zhipu API Key"},
    "apikey.placeholder_qwen": {"zh": "sk-...", "en": "sk-..."},
    "apikey.placeholder_openai": {"zh": "sk-...", "en": "sk-..."},
    "apikey.placeholder_zhipu": {"zh": "...", "en": "..."},
    "apikey.help_qwen": {
        "zh": "在 https://dashscope.console.aliyun.com 获取",
        "en": "Get at https://dashscope.console.aliyun.com",
    },
    "apikey.help_openai": {
        "zh": "在 https://platform.openai.com/api-keys 获取",
        "en": "Get at https://platform.openai.com/api-keys",
    },
    "apikey.help_zhipu": {
        "zh": "在 https://open.bigmodel.cn 获取",
        "en": "Get at https://open.bigmodel.cn",
    },
    "apikey.placeholder_img": {"zh": "输入图片生成 API Key…", "en": "Enter image generation API Key…"},

    # ===== 模型显示名 / Model Display Names =====
    "model.deepseek-v4-pro": {
        "zh": "DeepSeek V4 Pro（旗舰 · 1M 上下文）",
        "en": "DeepSeek V4 Pro (Flagship · 1M ctx)",
    },
    "model.deepseek-v4-flash": {
        "zh": "DeepSeek V4 Flash（轻量 · 1M 上下文 · 推荐）",
        "en": "DeepSeek V4 Flash (Lightweight · 1M ctx · Recommended)",
    },
    "model.deepseek-chat": {
        "zh": "DeepSeek Chat（旧ID，即将废弃）",
        "en": "DeepSeek Chat (Legacy ID, deprecated)",
    },
    "model.deepseek-reasoner": {
        "zh": "DeepSeek R1（旧推理模型）",
        "en": "DeepSeek R1 (Legacy reasoning model)",
    },
    "model.claude-sonnet-4-20250514": {
        "zh": "Claude Sonnet 4（1M 上下文）",
        "en": "Claude Sonnet 4 (1M ctx)",
    },
    "model.claude-sonnet-4-6": {
        "zh": "Claude Sonnet 4.6（1M 上下文）",
        "en": "Claude Sonnet 4.6 (1M ctx)",
    },
    "model.claude-opus-4-7": {
        "zh": "Claude Opus 4.7（1M 上下文）",
        "en": "Claude Opus 4.7 (1M ctx)",
    },
    "model.claude-haiku-4-5-20251001": {
        "zh": "Claude Haiku 4.5（1M 上下文）",
        "en": "Claude Haiku 4.5 (1M ctx)",
    },
    "model.claude-3-5-sonnet-20241022": {
        "zh": "Claude 3.5 Sonnet（200K）",
        "en": "Claude 3.5 Sonnet (200K)",
    },
    "model.claude-3-5-haiku-20241022": {
        "zh": "Claude 3.5 Haiku（200K）",
        "en": "Claude 3.5 Haiku (200K)",
    },
    "model.claude-3-opus-20240229": {
        "zh": "Claude 3 Opus（200K）",
        "en": "Claude 3 Opus (200K)",
    },

    "model.qwen3-max": {
        "zh": "Qwen3 Max（旗舰 · 128K）",
        "en": "Qwen3 Max (Flagship · 128K)",
    },
    "model.qwen3-plus": {
        "zh": "Qwen3 Plus（均衡 · 128K · 推荐）",
        "en": "Qwen3 Plus (Balanced · 128K · Recommended)",
    },
    "model.qwen3-turbo": {
        "zh": "Qwen3 Turbo（快速 · 128K）",
        "en": "Qwen3 Turbo (Fast · 128K)",
    },
    "model.qwen3-flash": {
        "zh": "Qwen3 Flash（极速 · 128K）",
        "en": "Qwen3 Flash (Ultra-fast · 128K)",
    },
    "model.qwq-32b": {
        "zh": "QwQ-32B（推理增强 · 128K）",
        "en": "QwQ-32B (Reasoning · 128K)",
    },
    "model.gpt-4.1": {
        "zh": "GPT-4.1（旗舰 · 1M 上下文）",
        "en": "GPT-4.1 (Flagship · 1M ctx)",
    },
    "model.gpt-4.1-mini": {
        "zh": "GPT-4.1 Mini（轻量 · 1M 上下文）",
        "en": "GPT-4.1 Mini (Light · 1M ctx)",
    },
    "model.gpt-4o": {
        "zh": "GPT-4o（多模态 · 128K）",
        "en": "GPT-4o (Multimodal · 128K)",
    },
    "model.gpt-4o-mini": {
        "zh": "GPT-4o Mini（极速 · 128K）",
        "en": "GPT-4o Mini (Fast · 128K)",
    },
    "model.glm-4-plus": {
        "zh": "GLM-4 Plus（旗舰 · 128K）",
        "en": "GLM-4 Plus (Flagship · 128K)",
    },
    "model.glm-4-flash": {
        "zh": "GLM-4 Flash（免费额度 · 128K · 推荐）",
        "en": "GLM-4 Flash (Free tier · 128K · Recommended)",
    },

    # ===== Tab 1: 上传 PDF / Upload =====
    "upload.header": {"zh": "第一步：上传 PDF 论文", "en": "Step 1: Upload PDF Papers"},
    "upload.caption": {
        "zh": "上传您的研究论文 PDF 文件，支持中英文混排、多栏布局的学术 PDF。",
        "en": "Upload your research paper PDFs. Supports bilingual and multi-column academic PDFs.",
    },
    "upload.file_uploader": {
        "zh": "拖拽 PDF 文件到此处",
        "en": "Drag and drop PDF files here",
    },
    "upload.file_uploader_help": {
        "zh": "可一次性上传几十篇论文。",
        "en": "You can upload dozens of papers at once.",
    },
    "upload.no_files": {
        "zh": "尚未上传文件。请上传 PDF 论文开始使用。",
        "en": "No files uploaded yet. Upload PDF papers to get started.",
    },
    "upload.file_count": {
        "zh": "已选择 **{count}** 个文件",
        "en": "**{count}** file(s) selected",
    },
    "upload.extract_btn": {"zh": "开始提取全部论文", "en": "Extract All Papers"},
    "upload.extract_result": {
        "zh": "提取结果（共 {count} 篇）",
        "en": "Extraction Results ({count} papers)",
    },
    "upload.metric_ok": {"zh": "成功", "en": "Success"},
    "upload.metric_warn": {"zh": "有警告", "en": "Warnings"},
    "upload.metric_err": {"zh": "失败", "en": "Failed"},
    "upload.metric_ok_unit": {"zh": "篇", "en": ""},
    "upload.metric_warn_unit": {"zh": "篇", "en": ""},
    "upload.metric_err_unit": {"zh": "篇", "en": ""},
    "upload.expander_errors": {"zh": "查看失败文件", "en": "View Failed Files"},
    "upload.expander_warnings": {"zh": "查看警告", "en": "View Warnings"},
    "upload.progress_extracting": {"zh": "正在提取 PDF 文本…", "en": "Extracting PDF text…"},
    "upload.progress_processing": {
        "zh": "正在处理：{name}（{i}/{total}）",
        "en": "Processing: {name} ({i}/{total})",
    },
    "upload.extract_done": {
        "zh": "提取完成：共 {count} 篇论文",
        "en": "Extraction complete: {count} paper(s)",
    },

    # ===== Tab 2: 审阅论文 / Review =====
    "review.header": {"zh": "第二步：审阅与筛选论文", "en": "Step 2: Review & Select Papers"},
    "review.caption": {
        "zh": "检查提取的论文信息，取消勾选不需要纳入分析的论文。",
        "en": "Review extracted paper info. Deselect papers you don't want to include.",
    },
    "review.no_papers": {
        "zh": "暂无论文可审阅。请先在第一步上传并提取 PDF。",
        "en": "No papers to review. Upload and extract PDFs in Step 1 first.",
    },
    "review.select_all": {"zh": "全选", "en": "Select All"},
    "review.deselect_all": {"zh": "取消全选", "en": "Deselect All"},
    "review.selected_label": {"zh": "已选中", "en": "Selected"},
    "review.lang_zh": {"zh": "中文", "en": "Chinese"},
    "review.lang_en": {"zh": "英文", "en": "English"},
    "review.lang_mixed": {"zh": "中英混合", "en": "Mixed"},
    "review.expander_detail": {"zh": "详情与摘要", "en": "Details & Summary"},
    "review.ai_summary": {"zh": "AI 内容总结：", "en": "AI Summary:"},
    "review.summary_lang": {"zh": "语言", "en": "Language"},
    "review.summary_lang_zh": {"zh": "中文", "en": "Chinese"},
    "review.summary_lang_en": {"zh": "English", "en": "English"},
    "review.regen_btn": {"zh": "重新生成", "en": "Regenerate"},
    "review.gen_summary_btn": {"zh": "生成摘要", "en": "Generate Summary"},
    "review.need_api_key": {"zh": "（需先配置 API Key）", "en": "(API Key required)"},
    "review.gen_summary_failed": {
        "zh": "生成失败: {error}",
        "en": "Generation failed: {error}",
    },
    "review.paper_pages": {"zh": "页", "en": "pg"},
    "review.token_summary": {
        "zh": "**已选论文 Token 数：** {used} / {limit}（{pct:.0f}%）—— 不含 prompt 模板开销",
        "en": "**Selected papers tokens:** {used} / {limit} ({pct:.0f}%) — excluding prompt overhead",
    },
    "review.token_too_high": {
        "zh": "已选论文 Token 数过高，请取消部分选择，否则可能超出上下文限制。",
        "en": "Token count too high. Please deselect some papers to avoid exceeding context limits.",
    },
    "review.summary_running": {"zh": "正在生成摘要…", "en": "Generating summary…"},
    "review.paper_file_info": {
        "zh": "文件：{filename} · {size} KB · {chars:,} 字符",
        "en": "File: {filename} · {size} KB · {chars:,} chars",
    },

    # ===== Tab 3: 配置输出 / Configure =====
    "configure.header": {"zh": "第三步：配置输出要求", "en": "Step 3: Configure Output"},
    "configure.caption": {
        "zh": "设置文献综述或论文的生成参数。",
        "en": "Set generation parameters for your literature review or paper.",
    },
    "configure.mode_label": {"zh": "输出类型", "en": "Output Type"},
    "configure.mode_help": {
        "zh": "文献综述：系统性的文献回顾与评述；小论文：可直接投递 SCI 期刊的研究论文 (Research Article)。",
        "en": "Literature Review: systematic review; Paper: a full SCI-ready Research Article.",
    },
    "configure.mode_literature_review": {"zh": "文献综述", "en": "Literature Review"},
    "configure.mode_conference_paper": {"zh": "小论文 (SCI Research Article)", "en": "Paper (SCI Research Article)"},
    "configure.mode_custom": {"zh": "自定义", "en": "Custom"},
    "configure.language_label": {"zh": "输出语言", "en": "Output Language"},
    "configure.language_zh": {"zh": "中文", "en": "Chinese"},
    "configure.language_en": {"zh": "English", "en": "English"},
    "configure.field_category": {"zh": "学科大类", "en": "Category"},
    "configure.field_category_help": {"zh": "选择您的研究所属的学科门类。", "en": "Select your research discipline category."},
    "configure.field_sub": {"zh": "二级学科", "en": "Sub-discipline"},
    "configure.field_sub_help": {
        "zh": "选择具体的二级学科，AI 将据此调整术语和领域知识。",
        "en": "Select your specific sub-discipline. AI will adapt terminology accordingly.",
    },
    "configure.field_english": {
        "zh": "英文描述: {name}",
        "en": "English: {name}",
    },
    "configure.citation_style": {"zh": "引用格式", "en": "Citation Style"},
    "configure.citation_numbered": {"zh": "编号引用 [1], [2,3]", "en": "Numbered [1], [2,3]"},
    "configure.citation_author_year": {"zh": "作者-年份 (Author, 2024)", "en": "Author-Year (Author, 2024)"},
    "configure.citation_gbt": {"zh": "GB/T 7714 国标格式", "en": "GB/T 7714 (Chinese standard)"},
    "configure.topic": {"zh": "研究主题", "en": "Research Topic"},
    "configure.topic_placeholder": {"zh": "例如：地聚物混凝土耐久性研究进展", "en": "e.g., Advances in geopolymer concrete durability"},
    "configure.topic_help": {"zh": "文献综述的核心主题。", "en": "Core topic of the literature review."},
    "configure.focus_area": {"zh": "内容设计", "en": "Content Design"},
    "configure.focus_area_placeholder": {
        "zh": "在此输入您对论文内容和结构的思考与设计…\n\n"
             "例如：\n"
             "- 我希望论文围绕「碱激发材料的收缩机理」展开\n"
             "- 重点对比粉煤灰基和矿渣基地聚物的收缩行为差异\n"
             "- 论文结构建议：前言→化学收缩→干燥收缩→自收缩→综合讨论\n"
             "- 结论部分应强调工程应用中的体积稳定性问题\n"
             "- 请包含一张综合对比表格，按原料类型、碱激发剂模数、养护条件分别列出收缩值",
        "en": "Enter your thoughts on the paper's content and structure…\n\n"
             "Examples:\n"
             "- Focus the review on 'shrinkage mechanisms of alkali-activated materials'\n"
             "- Compare shrinkage behavior between fly-ash-based and slag-based geopolymers\n"
             "- Suggested structure: Introduction → Chemical Shrinkage → Drying Shrinkage → Autogenous Shrinkage → Discussion\n"
             "- Emphasize volume stability in engineering applications in the conclusions\n"
             "- Include a comparison table by raw material type, activator modulus, and curing condition",
    },
    "configure.focus_area_help": {
        "zh": "输入您对论文的构思、倾向和结构设计，AI 将按照您的思路进行写作。",
        "en": "Enter your ideas and structural preferences — AI will follow your guidance.",
    },
    "configure.target_length": {"zh": "目标字数（字/词）", "en": "Target Length (words)"},
    "configure.target_length_help": {"zh": "输出的大致长度。", "en": "Approximate output length."},
    "configure.include_tables": {"zh": "包含对比表格", "en": "Include comparison tables"},
    "configure.include_tables_help": {
        "zh": "让 AI 用表格总结各项研究的数据对比。",
        "en": "Have AI summarize study comparisons in tables.",
    },
    "configure.custom_instructions": {"zh": "自定义指令", "en": "Custom Instructions"},
    "configure.custom_placeholder": {
        "zh": "在此输入您对 AI 的具体要求…\n\n"
             "例如：\n- 对比各论文的实验方法\n- 重点分析文献之间的矛盾和共识\n- 写一篇定量结果的元分析",
        "en": "Enter specific instructions for the AI…\n\n"
             "Examples:\n- Compare experimental methods across papers\n- Analyze contradictions and consensus in the literature\n- Write a meta-analysis of quantitative results",
    },
    "configure.token_preview": {"zh": "预估 Token 用量", "en": "Estimated Token Usage"},
    "configure.token_paper_content": {"zh": "论文内容", "en": "Paper Content"},
    "configure.token_system_prompt": {"zh": "系统提示", "en": "System Prompt"},
    "configure.token_output_reserved": {"zh": "输出预留", "en": "Output Reserved"},
    "configure.token_remaining_space": {"zh": "剩余空间", "en": "Remaining"},
    "configure.token_used_pct": {"zh": "已用 {pct:.0f}%", "en": "{pct:.0f}% used"},
    "configure.token_exceeded": {
        "zh": "Token 预算超限！请减少论文数量或缩短目标字数。",
        "en": "Token budget exceeded! Reduce paper count or target length.",
    },
    "configure.token_critical": {
        "zh": "接近 Token 上限，建议适当减少论文或输出长度。",
        "en": "Near token limit. Consider reducing papers or output length.",
    },
    "configure.format_requirements_label": {"zh": "格式要求", "en": "Format Requirements"},

    # ===== Tab 4: 生成 / Generate =====
    "generate.header": {"zh": "第四步：生成", "en": "Step 4: Generate"},
    "generate.no_papers": {
        "zh": "尚未选择论文。请到第二步勾选需要纳入的论文。",
        "en": "No papers selected. Go to Step 2 to select papers for inclusion.",
    },
    "generate.no_api_key_deepseek": {
        "zh": "未输入 DeepSeek API Key。请在左侧边栏输入。",
        "en": "DeepSeek API Key not entered. Please enter it in the sidebar.",
    },
    "generate.no_api_key_claude": {
        "zh": "未输入 Anthropic API Key。请在左侧边栏输入。",
        "en": "Anthropic API Key not entered. Please enter it in the sidebar.",
    },
    "generate.no_api_key": {
        "zh": "未输入 {provider_name} API Key。请在左侧边栏输入。",
        "en": "{provider_name} API Key not entered. Please enter it in the sidebar.",
    },

    "generate.token_exceeded": {
        "zh": "Token 预算超限！请返回第三步减少论文数量或缩短输出长度。",
        "en": "Token budget exceeded! Go back to Step 3 and reduce papers or output length.",
    },
    "generate.ready": {
        "zh": "准备就绪：**{mode}** · **{lang}** · **{provider}** · **{count}** 篇论文",
        "en": "Ready: **{mode}** · **{lang}** · **{provider}** · **{count}** paper(s)",
    },
    "generate.phase1_title": {"zh": "📋 阶段一：论文大纲与架构图", "en": "📋 Phase 1: Outline & Architecture Diagram"},
    "generate.outline_btn": {"zh": "生成大纲与架构图", "en": "Generate Outline & Diagram"},
    "generate.outline_confirmed": {"zh": "大纲已确认 ✓", "en": "Outline Confirmed ✓"},
    "generate.outline_review_hint": {
        "zh": "请审阅下方大纲，修改后点击「确认大纲」继续",
        "en": "Review the outline below, edit if needed, then click 'Confirm Outline' to continue",
    },
    "generate.outline_placeholder": {
        "zh": "先生成论文大纲和架构图，审阅修改后再生成正文。",
        "en": "Generate an outline and diagram first, review and edit before generating the full text.",
    },
    "generate.outline_review_tip": {
        "zh": "💡 审阅下方大纲，使用按钮修改或确认",
        "en": "💡 Review the outline below, use the buttons to edit or confirm",
    },
    "generate.outline_edit_manual": {"zh": "✏️ 手动修改大纲", "en": "✏️ Edit Outline Manually"},
    "generate.outline_regen_ai": {"zh": "🤖 按需求重新生成", "en": "🤖 Regenerate with Feedback"},
    "generate.outline_confirm_btn": {"zh": "✅ 确认大纲，生成正文", "en": "✅ Confirm Outline & Generate"},
    "generate.outline_expander": {"zh": "📝 论文大纲（点击展开）", "en": "📝 Paper Outline (click to expand)"},
    "generate.diagram_expander": {"zh": "🔷 架构图（点击展开）", "en": "🔷 Architecture Diagram (click to expand)"},
    "generate.diagram_not_found": {
        "zh": "未检测到架构图代码。可在第三步「内容设计」中注明需要架构图。",
        "en": "No diagram detected. Specify diagram needs in Step 3 'Content Design'.",
    },
    "generate.outline_edit_area": {"zh": "大纲编辑区", "en": "Outline Editor"},
    "generate.outline_edit_hint": {"zh": "直接在下方编辑大纲内容：", "en": "Edit the outline directly below:"},
    "generate.save_changes": {"zh": "保存修改", "en": "Save Changes"},
    "generate.cancel_edit": {"zh": "取消修改", "en": "Cancel"},
    "generate.ai_regen_hint": {"zh": "输入修改需求，AI 将基于当前大纲重新生成：", "en": "Enter your feedback — AI will regenerate based on the current outline:"},
    "generate.ai_regen_placeholder": {"zh": "输入你的修改需求…", "en": "Enter your revision requests…"},
    "generate.ai_regen_btn": {"zh": "🚀 按需求重新生成", "en": "🚀 Regenerate with Feedback"},
    "generate.ai_regen_failed": {"zh": "重新生成失败: {error}", "en": "Regeneration failed: {error}"},
    "generate.reset_outline_btn": {"zh": "🔄 清除大纲，重新开始", "en": "🔄 Clear Outline & Restart"},
    "generate.phase2_title": {"zh": "✍️ 阶段二：生成正文", "en": "✍️ Phase 2: Generate Full Text"},
    "generate.phase2_hint": {
        "zh": "以下基于您确认的大纲进行正文生成。",
        "en": "Generating full text based on your confirmed outline.",
    },
    "generate.body_btn": {"zh": "开始生成正文", "en": "Start Generating"},
    "generate.generating_status": {"zh": "正在生成正文，请稍候…", "en": "Generating full text, please wait…"},
    "generate.interruption_tip": {
        "zh": "💡 如内容不符合预期，可刷新页面中断生成，重载后可继续",
        "en": "💡 Refresh the page to interrupt generation if content is unsatisfactory; resume after reload",
    },
    "generate.partial_warning": {
        "zh": "检测到未完成的生成（可能因刷新页面中断），您可以继续生成。",
        "en": "Incomplete generation detected (possibly interrupted by page refresh). You can resume.",
    },
    "generate.continue_btn": {"zh": "▶ 继续生成", "en": "▶ Resume Generation"},
    "generate.result_title": {"zh": "生成结果", "en": "Generated Content"},
    "generate.view_full": {"zh": "查看完整输出", "en": "View Full Output"},
    "generate.reset_all_btn": {
        "zh": "🔄 重新开始（清除大纲和正文）",
        "en": "🔄 Restart (Clear Outline & Text)",
    },
    "generate.generating_outline": {
        "zh": "正在生成大纲和架构图，请稍候…",
        "en": "Generating outline and diagram, please wait…",
    },

    # ===== Tab 5: 导出 / Export =====
    "export.header": {"zh": "第五步：导出结果", "en": "Step 5: Export Results"},
    "export.caption": {
        "zh": "将生成的文献综述下载为不同格式，或为综述生成配图。",
        "en": "Download the generated review in different formats, or generate figures.",
    },
    "export.no_content": {
        "zh": "尚未生成内容。请先在第四步生成文献综述。",
        "en": "No content generated yet. Generate a literature review in Step 4 first.",
    },
    "export.preview": {"zh": "预览", "en": "Preview"},
    "export.format_section": {"zh": "📋 排版格式设置", "en": "📋 Formatting Settings"},
    "export.format_uploader": {
        "zh": "上传目标期刊/学校的格式要求文件（PDF/Word/TXT）",
        "en": "Upload journal/school formatting requirements (PDF/Word/TXT)",
    },
    "export.format_uploader_help": {
        "zh": "上传后点击「解析格式」，AI 将自动提取排版参数并应用于导出文件。",
        "en": "Upload then click 'Parse Format' — AI will extract layout parameters for export.",
    },
    "export.format_loaded": {
        "zh": "已加载格式文件（{chars:,} 字符）",
        "en": "Format file loaded ({chars:,} chars)",
    },
    "export.format_preview": {"zh": "预览格式原文", "en": "Preview Format Text"},
    "export.format_unrecognized": {
        "zh": "无法识别该文件格式。",
        "en": "Unrecognized file format.",
    },
    "export.parse_format_btn": {"zh": "🔍 解析格式", "en": "🔍 Parse Format"},
    "export.parsing_format": {"zh": "AI 正在从格式文件中提取排版参数…", "en": "AI is extracting layout parameters from format file…"},
    "export.format_ready": {"zh": "格式参数已就绪，导出时将自动应用", "en": "Format parameters ready — will be applied on export"},
    "export.view_format_params": {"zh": "查看排版参数", "en": "View Layout Parameters"},
    "export.clear_format_btn": {"zh": "清除格式参数", "en": "Clear Format Parameters"},
    "export.format_click_hint": {"zh": "请点击「🔍 解析格式」按钮以提取排版参数", "en": "Click '🔍 Parse Format' to extract layout parameters"},
    "export.figure_section": {"zh": "🖼️ 生成配图", "en": "🖼️ Generate Figures"},
    "export.figure_no_markers": {
        "zh": "生成的文章中未检测到配图标记。\n\n"
             "如果想自动生成配图，请回到**第三步**，在「内容设计」中写明你想要的图表类型，"
             "然后重新生成即可。AI 会在文章中用 `[FIGURE: 标题]` 标记配图位置。",
        "en": "No figure markers detected in the generated text.\n\n"
             "To auto-generate figures, go back to **Step 3** and specify desired chart types in 'Content Design', "
             "then regenerate. AI will mark figure positions with `[FIGURE: title]`.",
    },
    "export.figure_count": {
        "zh": "检测到 **{count}** 处配图标记",
        "en": "Detected **{count}** figure marker(s)",
    },
    "export.figure_description": {"zh": "配图描述", "en": "Figure Description"},
    "export.figure_send_hint": {"zh": "（将发送给图片生成 AI）：", "en": "(will be sent to image generation AI):"},
    "export.figure_generated": {"zh": "已生成: {title}", "en": "Generated: {title}"},
    "export.download_image": {"zh": "下载图片 {i}-{j} (.png)", "en": "Download Figure {i}-{j} (.png)"},
    "export.figure_no_api_key": {
        "zh": "请先在左侧边栏输入图片生成 API Key",
        "en": "Enter image generation API Key in the sidebar first",
    },
    "export.gen_fig_btn": {"zh": "生成图 {i}", "en": "Generate Fig {i}"},
    "export.gen_fig_running": {
        "zh": "正在用 {provider} 生成图 {i}...",
        "en": "Generating Fig {i} with {provider}...",
    },
    "export.gen_fig_failed": {
        "zh": "图片生成失败: {error}",
        "en": "Image generation failed: {error}",
    },
    "export.clear_images_btn": {"zh": "清除所有生成的图片", "en": "Clear All Generated Images"},
    "export.download_section": {"zh": "下载选项", "en": "Download Options"},
    "export.download_md": {"zh": "📝 Markdown", "en": "📝 Markdown"},
    "export.download_docx": {"zh": "📄 Word", "en": "📄 Word"},
    "export.download_docx_formatted": {"zh": "📄 Word ✓", "en": "📄 Word ✓"},
    "export.download_pdf": {"zh": "📕 PDF", "en": "📕 PDF"},
    "export.download_pdf_formatted": {"zh": "📕 PDF ✓", "en": "📕 PDF ✓"},
    "export.download_latex": {"zh": "📘 LaTeX", "en": "📘 LaTeX"},
    "export.download_txt": {"zh": "📋 纯文本", "en": "📋 Plain Text"},
    "export.download_docx_help": {"zh": "已按格式要求排版", "en": "Formatted as specified"},
    "export.copy_hint": {"zh": "或直接复制下方文本：", "en": "Or copy the text below:"},
    "export.docx_failed": {"zh": "Word 导出失败：{error}", "en": "Word export failed: {error}"},
    "export.pdf_failed": {"zh": "PDF 导出失败：{error}", "en": "PDF export failed: {error}"},
    "export.latex_failed": {"zh": "LaTeX 导出失败：{error}", "en": "LaTeX export failed: {error}"},
    "export.filename_literature_review": {
        "zh": "文献综述",
        "en": "Literature_Review",
    },
    "export.pdf_export_error": {
        "zh": "PDF 导出需要在 Windows 上安装 Microsoft Word 和 pywin32。请运行: pip install pywin32",
        "en": "PDF export requires Microsoft Word and pywin32 on Windows. Run: pip install pywin32",
    },

    # ===== 底部栏 / Footer =====
    "footer.text": {
        "zh": "**⚡ LitFlow** &nbsp;·&nbsp; AI 驱动的学术写作助手 &nbsp;·&nbsp; v2.0<br>"
             "<span style=\"font-size:0.78rem;\">Powered by DeepSeek / Claude / Qwen / OpenAI / Zhipu &nbsp;·&nbsp; Nano Banana / GPT Image / Recraft / Wanx<br>"
             "Designed by <strong>SHANGDI</strong> &nbsp;·&nbsp; "
             "📧 建议与反馈：<a href=\"mailto:shangdi6215@163.com\">shangdi6215@163.com</a></span>",
        "en": "**⚡ LitFlow** &nbsp;·&nbsp; AI-Powered Academic Writing Assistant &nbsp;·&nbsp; v2.0<br>"
             "<span style=\"font-size:0.78rem;\">Powered by DeepSeek / Claude / Qwen / OpenAI / Zhipu &nbsp;·&nbsp; Nano Banana / GPT Image / Recraft / Wanx<br>"
             "Designed by <strong>SHANGDI</strong> &nbsp;·&nbsp; "
             "📧 Feedback: <a href=\"mailto:shangdi6215@163.com\">shangdi6215@163.com</a></span>",
    },

    # ===== 图片生成 Provider 元数据 / Image Provider Metadata =====
    "img_provider.nano_banana.name": {
        "zh": "Nano Banana 2 (推荐)",
        "en": "Nano Banana 2 (Recommended)",
    },
    "img_provider.nano_banana.desc": {
        "zh": "Google Gemini 3.1 Flash Image，学术图表最强",
        "en": "Google Gemini 3.1 Flash Image — best for academic figures",
    },
    "img_provider.nano_banana.api_help": {
        "zh": "在 aimlapi.com 注册 → 控制台获取 API Key → 充值（最低$5）",
        "en": "Sign up at aimlapi.com → Get API Key in console → Top up (min $5)",
    },
    "img_provider.nano_banana.strengths": {
        "zh": "文字标签准确率97%+、4K分辨率、理解学术术语、推理式生成",
        "en": "97%+ text accuracy, 4K resolution, understands academic terms, reasoning-based",
    },
    "img_provider.gpt_image.name": {
        "zh": "GPT Image 1.5 (DALL-E 3)",
        "en": "GPT Image 1.5 (DALL-E 3)",
    },
    "img_provider.gpt_image.desc": {
        "zh": "OpenAI 官方图片生成，指令遵循度最高",
        "en": "OpenAI official image gen — highest instruction fidelity",
    },
    "img_provider.gpt_image.api_help": {
        "zh": "在 platform.openai.com → API Keys → 创建 → 充值（最低$5）",
        "en": "Go to platform.openai.com → API Keys → Create → Top up (min $5)",
    },
    "img_provider.gpt_image.strengths": {
        "zh": "指令遵循最精准、通用性强、与文本AI同一生态",
        "en": "Most precise instruction following, versatile, same ecosystem as text AI",
    },
    "img_provider.recraft.name": {
        "zh": "Recraft v3",
        "en": "Recraft v3",
    },
    "img_provider.recraft.desc": {
        "zh": "矢量风格，流程图/框架图最佳",
        "en": "Vector style — best for flowcharts & framework diagrams",
    },
    "img_provider.recraft.api_help": {
        "zh": "在 recraft.ai → API → 注册申请 → 获取 Key → 按量计费",
        "en": "Go to recraft.ai → API → Register → Get Key → Pay per use",
    },
    "img_provider.recraft.strengths": {
        "zh": "矢量风格干净、6秒出图、价格最低、流程图专用",
        "en": "Clean vector style, 6s generation, lowest price, specialized for flowcharts",
    },

    "img_provider.qwen_image.name": {
        "zh": "通义万相 Wanx 2.0",
        "en": "Qwen Wanx 2.0",
    },
    "img_provider.qwen_image.desc": {
        "zh": "阿里通义万相，中文提示词理解最强，学术图表表现好",
        "en": "Alibaba Qwen Wanx — best Chinese prompt understanding, good academic charts",
    },
    "img_provider.qwen_image.api_help": {
        "zh": "在阿里云 DashScope 控制台 → API-KEY管理 → 创建 → 开通按量计费",
        "en": "Go to Alibaba Cloud DashScope Console → API Keys → Create → Enable pay-as-you-go",
    },
    "img_provider.qwen_image.strengths": {
        "zh": "中文理解最强、学术图表表现好、1024x1024",
        "en": "Best Chinese understanding, good academic charts, 1024x1024",
    },

    # ===== 通用 / Common =====
    "common.tokens": {"zh": "tokens", "en": "tokens"},

    # ===== 文本优化 / Text Optimization (Export tab) =====
    "optimize.section": {"zh": "📝 文本优化", "en": "📝 Text Optimization"},
    "optimize.caption": {
        "zh": "对生成的论文文本进行表达润色、字数调整或去除 AI 写作痕迹。",
        "en": "Polish expression, adjust word count, or remove AI writing traces from the generated text.",
    },
    "optimize.polish_btn": {"zh": "✨ 表达润色", "en": "✨ Polish Expression"},
    "optimize.polish_desc": {"zh": "提升学术表达质量，不改内容", "en": "Improve academic expression without changing content"},
    "optimize.shrink_btn": {"zh": "📉 缩写精简", "en": "📉 Abbreviate"},
    "optimize.shrink_desc": {"zh": "压缩字数，删除冗余", "en": "Reduce word count, remove redundancy"},
    "optimize.expand_btn": {"zh": "📈 扩写丰富", "en": "📈 Expand"},
    "optimize.expand_desc": {"zh": "扩展内容，增加细节论述", "en": "Expand content with detailed discussion"},
    "optimize.deai_btn": {"zh": "🔍 去 AI 味", "en": "🔍 De-AI"},
    "optimize.deai_desc": {"zh": "消除AI写作痕迹，让文本更自然", "en": "Remove AI writing traces for more natural text"},
    "optimize.running": {"zh": "正在{operation}，请稍候…", "en": "{operation} in progress, please wait…"},
    "optimize.done": {"zh": "{operation}完成 · {chars:,} 字符", "en": "{operation} complete · {chars:,} chars"},
    "optimize.failed": {"zh": "{operation}失败: {error}", "en": "{operation} failed: {error}"},

"common.or_copy": {"zh": "或直接复制下方文本：", "en": "Or copy the text below:"},

    # ===== 翻译 / Translation (Tab 6) =====
    "translate.tab": {"zh": "翻译", "en": "Translate"},
    "translate.header": {"zh": "文献翻译", "en": "Literature Translation"},
    "translate.caption": {
        "zh": "将已上传的 PDF 论文翻译为中/英文。使用 AI 进行学术级翻译，保留术语准确性和引用格式。",
        "en": "Translate uploaded PDF papers between Chinese and English. AI-powered academic translation preserving terminology and citation formats.",
    },
    "translate.no_papers": {
        "zh": "尚未上传论文。请先在「上传 PDF」标签页中上传论文。",
        "en": "No papers uploaded yet. Please upload PDFs in the 'Upload PDF' tab first.",
    },
    "translate.no_api_key": {
        "zh": "未输入 API Key，请在左侧边栏中输入。",
        "en": "API Key not entered. Please enter it in the sidebar.",
    },
    "translate.select_paper": {"zh": "选择论文", "en": "Select Paper"},
    "translate.source_lang": {"zh": "源语言", "en": "Source Language"},
    "translate.target_lang": {"zh": "目标语言", "en": "Target Language"},
    "translate.scope": {"zh": "翻译范围", "en": "Scope"},
    "translate.scope_full": {"zh": "全文翻译", "en": "Full Text"},
    "translate.scope_abstract": {"zh": "仅翻译摘要", "en": "Abstract Only"},
    "translate.auto_detect": {"zh": "自动检测", "en": "Auto Detect"},
    "translate.chinese": {"zh": "中文", "en": "Chinese"},
    "translate.english": {"zh": "English", "en": "English"},
    "translate.start_btn": {"zh": "开始翻译", "en": "Start Translation"},
    "translate.translating": {"zh": "正在翻译，请稍候…", "en": "Translating, please wait…"},
    "translate.original": {"zh": "原文", "en": "Original"},
    "translate.translated": {"zh": "译文", "en": "Translation"},
    "translate.download_md": {"zh": "下载 Markdown", "en": "Download Markdown"},
    "translate.download_docx": {"zh": "下载 Word", "en": "Download Word"},
    "translate.download_txt": {"zh": "下载 TXT", "en": "Download TXT"},
    "translate.download_bilingual": {"zh": "双语对照下载", "en": "Bilingual Download"},
    "translate.done": {
        "zh": "翻译完成 · {chars:,} 字符",
        "en": "Translation complete · {chars:,} characters",
    },
    "translate.export_filename": {
        "zh": "{title}_翻译_{lang}",
        "en": "{title}_translated_{lang}",
    },
    "translate.clear_btn": {"zh": "清除翻译结果", "en": "Clear Translation"},
    "translate.split_into": {"zh": "原文共 {total_chars:,} 字符，将分为 {n} 段翻译", "en": "Source text: {total_chars:,} chars, will be translated in {n} chunks"},
    "translate.extracting_terms": {"zh": "正在提取关键术语…", "en": "Extracting key terms…"},
    "translate.terms_extracted": {"zh": "已提取 {n} 个关键术语", "en": "{n} key terms extracted"},
    "translate.translating_chunk": {"zh": "正在翻译第 {i}/{n} 段{location}…", "en": "Translating chunk {i}/{n}{location}…"},
    "translate.chunk_done": {"zh": "第 {i}/{n} 段完成 · {chars:,} 字符", "en": "Chunk {i}/{n} done · {chars:,} chars"},
    "translate.all_done": {"zh": "翻译完成 · 共 {chunks} 段 · {total_chars:,} 字符", "en": "Translation complete · {chunks} chunks · {total_chars:,} chars"},
    "translate.stitching": {"zh": "正在拼接译文…", "en": "Stitching translation chunks…"},
    "translate.note_image": {"zh": "💡 提示：图片内容不进行翻译，仅翻译图片标题文字（Figure caption）。表格数据区原样保留。", "en": "💡 Note: Images are not translated — only figure captions are. Table data areas are preserved as-is."},
    "translate.single_chunk": {"zh": "单段翻译（无需分块）", "en": "Single chunk (no splitting needed)"},
    "translate.review_glossary": {
        "zh": "### 📝 审核术语表\nAI 已提取以下关键术语及其建议译法。请在下方编辑区中修改或补充术语（每行一条，格式：`原文 → 译文`），确认无误后点击「确认并开始翻译」。",
        "en": "### 📝 Review Glossary\nAI has extracted the following key terms with suggested translations. Edit or add terms below (one per line, format: `source → target`), then click 'Confirm & Start Translation'.",
    },
    "translate.confirm_glossary": {"zh": "确认术语表，开始翻译", "en": "Confirm Glossary & Start Translation"},
    "translate.skip_glossary": {"zh": "跳过术语表，直接翻译", "en": "Skip Glossary, Translate Directly"},
    "translate.glossary_hint": {
        "zh": "每行一条：英文术语 → 中文译法（或反过来）。可添加、删除、修改行。\n示例：water-to-cement ratio → 水灰比\ncompressive strength → 抗压强度",
        "en": "One per line: source_term → target_term. You can add, delete, or modify lines.\nExample: ettringite → 钙矾石\ninterfacial transition zone → 界面过渡区",
    },
}

# 学科大类名称
FIELD_CATEGORIES_ZH = {
    "理学": "理学 (Natural Sciences)",
    "工学": "工学 (Engineering)",
    "农学": "农学 (Agriculture)",
    "医学": "医学 (Medicine)",
    "交叉学科": "交叉学科 (Interdisciplinary)",
}

FIELD_CATEGORIES_EN = {
    "理学": "Natural Sciences",
    "工学": "Engineering",
    "农学": "Agriculture",
    "医学": "Medicine",
    "交叉学科": "Interdisciplinary",
}

# 二级学科英文名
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


def get_lang() -> str:
    """Get current UI language from session state. Defaults to 'zh'."""
    if "language" not in st.session_state:
        st.session_state[KEY_LANGUAGE] = "zh"
    return st.session_state[KEY_LANGUAGE]


def t(key: str, **kwargs) -> str:
    """Return the translated string for `key` in the current UI language.

    Supports Python format string interpolation: t("upload.file_count", count=5)
    Falls back to `default` kwarg if provided, then the key itself.
    """
    default = kwargs.pop("default", key)
    lang = get_lang()
    entry = TRANSLATIONS.get(key)
    if entry is None:
        return default
    text = entry.get(lang, entry.get("zh", default))
    if kwargs:
        try:
            return text.format(**kwargs)
        except (KeyError, ValueError):
            return text
    return text


def get_field_category_name(cat_zh: str) -> str:
    """Get the display name for a field category based on current language."""
    lang = get_lang()
    if lang == "en":
        return FIELD_CATEGORIES_EN.get(cat_zh, cat_zh)
    return cat_zh


def get_field_name(key: str, zh_name: str) -> str:
    """Get the display name for a field based on current language."""
    lang = get_lang()
    if lang == "en":
        return FIELD_NAMES_EN.get(key, zh_name)
    return zh_name
