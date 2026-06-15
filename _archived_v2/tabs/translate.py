"""Tab 6: Translation — chunked translation engine with glossary review."""
import re
from datetime import datetime
import streamlit as st
from src.i18n import t, get_lang
from src.session_manager import (
    KEY_PAPERS, KEY_API_KEY, KEY_PROVIDER, KEY_MODEL,
    KEY_OUTPUT_CONFIG, KEY_TRANSLATED_TEXT, KEY_TRANSLATING,
)
from src.prompt_templates import FIELD_OPTIONS, build_translate_prompt
from src.token_counter import estimate_tokens, format_tokens
from src.exporter import export_markdown, export_docx, export_text
from src.services.llm import call_llm, track_api_call


def _split_text(text: str, max_chars: int = 7000) -> list[tuple[str, str]]:
    """按章节边界 + 段落边界智能分块，返回 [(chunk_text, section_label), ...]

    1. 优先在全文扫描章节标题，精确切分
    2. 无章节标记时，退到按换行分段
    3. 最后兜底按字符数强制切分
    """
    # === 章节标题匹配（行级，支持中英文常见格式）===
    section_line = re.compile(
        r'^\s*'
        r'(?:#{1,3}\s+)?'                                          # 可选 Markdown 标题
        r'(?:(?:\d+\.?\d*|[IVX]+|[A-Z])[.\)\s]\s*)?'               # 可选编号 (1.  I)  1  一、)
        r'(?:Abstract|Introduction|Background|Methods?|Materials?\s*(?:and|&)\s*Methods?|'
        r'Experiments?(?:al)?|Results?(?:\s*(?:and|&)\s*Discussion)?|Discussion|Conclusions?|'
        r'References?|Acknowledgments?|Appendices?|Supplementary|'
        r'摘要|引言|前言|绪论|背景|方法|实验(?:方法|部分)?|材料与方法|结果(?:与讨论|和分析)?|'
        r'讨论|结论(?:与展望)?|参考文献|致谢|附录|补充材料'
        r')\s*$',
        re.IGNORECASE
    )

    # === Step 1: 扫描全文章节边界 ===
    lines = text.split('\n')
    section_positions: list[int] = []  # 字符偏移
    char_pos = 0
    for line in lines:
        if section_line.match(line):
            section_positions.append(char_pos)
        char_pos += len(line) + 1  # +1 for the \n we removed

    # === Step 2: 在章节边界切分原始文本 ===
    if len(section_positions) >= 2:
        raw_sections: list[tuple[str, str]] = []
        for i, start in enumerate(section_positions):
            end = section_positions[i + 1] if i + 1 < len(section_positions) else len(text)
            sec_text = text[start:end].strip()
            label = lines[text[:start].count('\n')].strip()[:60] if start > 0 else ""
            if sec_text:
                raw_sections.append((sec_text, label))
    else:
        # 无章节标记 → 整篇当作一段原始文本
        raw_sections = [(text.strip(), "")]

    # === Step 3: 每段如超长则进一步按段落/字符拆分 ===
    chunks: list[tuple[str, str]] = []
    for sec_text, sec_label in raw_sections:
        if len(sec_text) <= max_chars:
            chunks.append((sec_text, sec_label))
            continue

        # 按双换行分段落
        paras = re.split(r'\n\n+', sec_text)
        if len(paras) == 1:
            paras = re.split(r'\n+', sec_text)
        # 仍然过长 → 强制字符切分
        if len(paras) == 1 and len(paras[0]) > max_chars:
            raw = paras[0]
            paras = [raw[i:i + max_chars] for i in range(0, len(raw), max_chars)]

        current: list[str] = []
        current_len = 0
        sub_label = sec_label
        for para in paras:
            para = para.strip()
            if not para:
                continue
            plen = len(para)
            if current_len + plen > max_chars and current:
                chunks.append(("\n\n".join(current), sub_label))
                current = [para]
                current_len = plen
                sub_label = para[:60]
            else:
                current.append(para)
                current_len += plen
        if current:
            chunks.append(("\n\n".join(current), sub_label))

    # === Step 4: 合并相邻小块，避免碎片化 ===
    if len(chunks) > 1:
        merged = []
        buf_text = chunks[0][0]
        buf_label = chunks[0][1]
        for ctext, clabel in chunks[1:]:
            if len(buf_text) + len(ctext) + 2 <= max_chars:
                buf_text += "\n\n" + ctext
                # 保留第一个有效 label
                if not buf_label and clabel:
                    buf_label = clabel
            else:
                merged.append((buf_text, buf_label))
                buf_text = ctext
                buf_label = clabel
        merged.append((buf_text, buf_label))
        return merged

    return chunks if chunks else [(text, "")]


def _extract_terms(text: str, target_lang: str, provider: str, api_key: str, model: str, field_name: str) -> str:
    """提取关键学术术语的翻译对照表。返回格式化的术语文本。"""
    sample = text[:5000]
    tgt_label = "中文" if target_lang == "zh" else "English"
    term_prompt = (
        "你是" + field_name + "领域的学术翻译专家。请从以下论文摘要中提取 5-15 个核心学术术语，"
        "并给出它们在" + tgt_label + "中的标准译法。" + chr(10) + chr(10) +
        "术语类别包括但不限于：材料名称、化合物、测试方法、性能指标、工艺过程。" + chr(10) + chr(10) +
        "输出格式（每行一个，不要编号）：" + chr(10) +
        "source_term → target_term" + chr(10) + chr(10) +
        "原文：" + chr(10) + sample
    )
    system = "你是一个专业的双语术语提取工具。只输出术语对照表，不要额外说明。"
    messages = [{"role": "user", "content": term_prompt}]
    try:
        raw = call_llm(provider, api_key, system, messages, model, max_tokens=2048)
        track_api_call(system + term_prompt, raw)
        if not raw or not raw.strip():
            return "（AI 未返回术语，请手动输入。格式：原文术语 → 译文术语）"
        separators = ("→", "->", "：", ":", "=", chr(9))
        lines = [ln.strip() for ln in raw.split(chr(10))
                 if any(sep in ln for sep in separators) and len(ln) > 3 and not ln.startswith("#")]
        if lines:
            return chr(10).join(lines[:15])
        cleaned = raw.strip()
        return cleaned[:800] if cleaned else "（AI 返回格式无法解析，请手动输入。格式：原文术语 → 译文术语）"
    except Exception as e:
        return "（术语提取失败: " + str(e)[:100] + "。请手动输入术语。格式：原文术语 → 译文术语）"
def _protect_tables(text: str) -> tuple[str, dict[str, str]]:
    """检测文本中的表格区域，替换为占位符。返回 (处理后的文本, {占位符: 原始表格})"""
    table_map: dict[str, str] = {}
    lines = text.split('\n')
    result_lines: list[str] = []
    table_rows: list[str] = []
    in_table = False
    counter = 0

    for line in lines:
        stripped = line.strip()
        # 检测表格行：以 | 开头/结尾，或含多个 | 分隔符，或含制表符 \t 分隔多列
        is_table_row = bool(
            (stripped.startswith('|') and stripped.endswith('|')) or
            stripped.count('|') >= 2 or
            (stripped.count('\t') >= 2)
        )

        if is_table_row:
            if not in_table:
                in_table = True
                table_rows = []
            table_rows.append(line)
        else:
            if in_table and table_rows:
                # 表格结束，替换为占位符
                counter += 1
                placeholder = f'\n\n[TABLE_{counter}]\n\n'
                table_map[placeholder] = '\n'.join(table_rows)
                result_lines.append(placeholder)
                table_rows = []
                in_table = False
            result_lines.append(line)

    # 处理文末的表格
    if in_table and table_rows:
        counter += 1
        placeholder = f'\n\n[TABLE_{counter}]\n\n'
        table_map[placeholder] = '\n'.join(table_rows)
        result_lines.append(placeholder)

    return '\n'.join(result_lines), table_map


def _restore_tables(text: str, table_map: dict[str, str]) -> str:
    """将翻译后的占位符替换回原始表格。"""
    result = text
    for placeholder, original_table in table_map.items():
        result = result.replace(placeholder, '\n\n' + original_table + '\n\n')
        # 也尝试替换可能被 AI 略微改动的占位符
        # AI 有时会在占位符前后加空格或翻译占位符文字
        alt = placeholder.strip()
        if alt in result:
            result = result.replace(alt, '\n\n' + original_table + '\n\n')
    return result


def render():
    st.header(t("translate.header"))
    st.caption(t("translate.caption"))

    papers = st.session_state[KEY_PAPERS]
    if not papers:
        st.info(t("translate.no_papers"))
        return

    api_key = st.session_state[KEY_API_KEY]
    if not api_key:
        st.warning(t("translate.no_api_key"))
        return

    provider = st.session_state[KEY_PROVIDER]
    config = st.session_state[KEY_OUTPUT_CONFIG]
    field_name = FIELD_OPTIONS.get(config.field, "材料科学与工程")

    # ---- 论文选择 ----
    paper_options = [f"[{i+1}] {p.title[:60]} ({p.language}, ~{format_tokens(p.token_count)})" for i, p in enumerate(papers)]
    paper_idx = st.selectbox(
        t("translate.select_paper"),
        options=range(len(papers)),
        format_func=lambda i: paper_options[i],
        key="translate_paper_selector",
    )
    paper = papers[paper_idx]

    # ---- 语言和范围 ----
    c1, c2, c3 = st.columns(3)
    with c1:
        src_lang = st.selectbox(
            t("translate.source_lang"),
            options=["auto", "zh", "en"],
            format_func=lambda x: { "auto": t("translate.auto_detect"), "zh": t("translate.chinese"), "en": t("translate.english") }[x],
            key="translate_src_lang",
        )
    with c2:
        tgt_lang = st.selectbox(
            t("translate.target_lang"),
            options=["zh", "en"],
            format_func=lambda x: t("translate.chinese") if x == "zh" else t("translate.english"),
            index=1 if paper.language == "zh" else 0,
            key="translate_tgt_lang",
        )
    with c3:
        scope = st.radio(
            t("translate.scope"),
            options=["full", "abstract"],
            format_func=lambda x: t("translate.scope_full") if x == "full" else t("translate.scope_abstract"),
            key="translate_scope",
            horizontal=True,
        )

    # ---- 翻译按钮 ----
    model = st.session_state[KEY_MODEL]
    translating = st.session_state[KEY_TRANSLATING]

    col_btn, col_clear = st.columns([2, 1])
    with col_btn:
        trigger = st.button(
            t("translate.start_btn"),
            type="primary",
            use_container_width=True,
            disabled=translating,
            key="trigger_translate",
        )
    with col_clear:
        if st.button(t("translate.clear_btn"), use_container_width=True, key="clear_translate"):
            st.session_state[KEY_TRANSLATED_TEXT] = ""
            st.rerun()

    # ---- 备注 ----
    st.info(t("translate.note_image"))

    # ---- 显示错误（如有）----
    translate_error = st.session_state.get("_translate_error", "")
    if translate_error:
        st.error(translate_error)
        st.session_state["_translate_error"] = ""

    # ---- 翻译阶段管理 ----
    stage = st.session_state.get("_translate_stage", "ready")

    # ---- 阶段 1：术语提取 ----
    if trigger:
        # 验证：源语言和目标语言不能相同
        effective_src = paper.language if src_lang == "auto" else src_lang
        if effective_src == tgt_lang:
            st.warning("源语言和目标语言相同，无需翻译。" if get_lang() == "zh" else "Source and target languages are the same; no translation needed.")
            st.stop()

        # 验证：源文本不能为空
        if scope == "abstract":
            check_text = paper.abstract if paper.abstract else paper.full_text[:2000]
        else:
            check_text = paper.full_text
        if not check_text or not check_text.strip():
            st.warning("论文文本为空，无法翻译。请检查 PDF 是否提取成功。" if get_lang() == "zh" else "Paper text is empty. Please check if PDF extraction was successful.")
            st.stop()

        st.session_state[KEY_TRANSLATING] = True
        try:
            # 准备源文本和参数
            if scope == "abstract":
                source_text = paper.abstract if paper.abstract else paper.full_text[:2000]
            else:
                source_text = paper.full_text

            src_label_map = {"auto": "the original language", "zh": "中文", "en": "English"}
            src_label = src_label_map.get(src_lang, "the original language")
            scope_label = t("translate.scope_full") if scope == "full" else t("translate.scope_abstract")

            # 缓存参数供后续阶段使用
            st.session_state["_translate_params"] = {
                "source_text": source_text,
                "src_label": src_label,
                "scope_label": scope_label,
                "tgt_lang": tgt_lang,
                "paper_title": paper.title,
                "field_name": field_name,
            }

            # 分块
            chunks = _split_text(source_text)
            total_chunks = len(chunks)
            st.session_state["_translate_chunks"] = chunks

            if total_chunks == 1:
                st.info(t("translate.single_chunk"))
            else:
                st.info(t("translate.split_into", total_chars=len(source_text), n=total_chunks))

            # 提取术语（仅多块翻译时）
            if total_chunks > 1:
                with st.spinner(t("translate.extracting_terms")):
                    raw_glossary = _extract_terms(source_text, tgt_lang, provider, api_key, model, field_name)
                if raw_glossary:
                    st.session_state["_translate_glossary"] = raw_glossary
                    st.success(t("translate.terms_extracted", n=len(raw_glossary.split("\n"))))
                else:
                    st.session_state["_translate_glossary"] = ""
            else:
                st.session_state["_translate_glossary"] = ""

            # 进入术语审核阶段
            st.session_state["_translate_stage"] = "review"

        except Exception as e:
            st.session_state["_translate_error"] = f"术语提取失败: {str(e)[:300]}"
            st.session_state["_translate_stage"] = "ready"

        st.session_state[KEY_TRANSLATING] = False
        st.rerun()

    # ---- 阶段 2：术语审核 ----
    if stage == "review":
        glossary_raw = st.session_state.get("_translate_glossary", "")
        params = st.session_state.get("_translate_params", {})
        chunks = st.session_state.get("_translate_chunks", [])
        total_chunks = len(chunks)

        if total_chunks > 1:
            st.markdown(t("translate.review_glossary"))

            edited_glossary = st.text_area(
                t("translate.glossary_hint"),
                value=glossary_raw if glossary_raw else "",
                height=200,
                key="translate_glossary_editor",
                label_visibility="collapsed",
            )

            col_confirm, col_skip = st.columns([2, 1])
            with col_confirm:
                if st.button(t("translate.confirm_glossary"), type="primary", use_container_width=True, key="confirm_glossary"):
                    st.session_state["_translate_glossary_final"] = edited_glossary
                    st.session_state["_translate_stage"] = "translating"
                    st.rerun()
            with col_skip:
                if st.button(t("translate.skip_glossary"), use_container_width=True, key="skip_glossary"):
                    st.session_state["_translate_glossary_final"] = ""
                    st.session_state["_translate_stage"] = "translating"
                    st.rerun()
        else:
            # 单段翻译或术语提取失败，直接进入翻译阶段
            st.session_state["_translate_glossary_final"] = glossary_raw
            st.session_state["_translate_stage"] = "translating"
            st.rerun()

    # ---- 阶段 3：分块翻译 ----
    if stage == "translating":
        st.session_state[KEY_TRANSLATING] = True
        try:
            params = st.session_state["_translate_params"]
            chunks = st.session_state["_translate_chunks"]
            total_chunks = len(chunks)
            glossary = st.session_state.get("_translate_glossary_final", "")
            source_text = params["source_text"]
            src_label = params["src_label"]
            scope_label = params["scope_label"]
            field_name = params["field_name"]
            tgt_lang = params["tgt_lang"]
            system = f"你是{field_name}领域的资深学术翻译专家。请严格按照要求翻译。"

            progress_bar = st.progress(0)
            status_placeholder = st.empty()
            token_placeholder = st.empty()
            translated_chunks: list[str] = []
            previous_context = ""
            cumulative_input_tokens = 0
            cumulative_output_tokens = 0

            for i, (chunk_text, section_label) in enumerate(chunks):
                loc = f" ({section_label})" if section_label else ""
                status_placeholder.text(
                    t("translate.translating_chunk", i=i+1, n=total_chunks, location=loc)
                )

                chunk_info = f"第 {i+1}/{total_chunks} 段"
                ctx = previous_context[-300:] if previous_context else ""

                # 翻译前：用占位符替换表格，保护数据不被"翻译"
                protected_text, table_map = _protect_tables(chunk_text)

                prompt = build_translate_prompt(
                    paper_title=params["paper_title"],
                    source_text=protected_text,
                    source_lang=src_label,
                    target_lang=tgt_lang,
                    field_name=field_name,
                    scope=scope_label,
                    glossary=glossary,
                    previous_context=ctx,
                    chunk_info=chunk_info if total_chunks > 1 else "",
                )

                messages = [{"role": "user", "content": prompt}]

                try:
                    chunk_result = call_llm(provider, api_key, system, messages, model, max_tokens=12000)

                    if not chunk_result.strip():
                        raise RuntimeError(f"第 {i+1} 段返回空内容。")

                    # 翻译后：还原原始表格
                    if table_map:
                        chunk_result = _restore_tables(chunk_result, table_map)

                    translated_chunks.append(chunk_result)
                    track_api_call(system + prompt, chunk_result)
                    previous_context = chunk_result

                except Exception as chunk_err:
                    raise RuntimeError(
                        f"第 {i+1}/{total_chunks} 段翻译失败: {str(chunk_err)[:200]}"
                    ) from chunk_err

                # Token 估算
                chunk_input_tokens = estimate_tokens(system + prompt)
                chunk_output_tokens = estimate_tokens(chunk_result)
                cumulative_input_tokens += chunk_input_tokens
                cumulative_output_tokens += chunk_output_tokens

                progress_bar.progress((i + 1) / total_chunks)
                status_placeholder.text(
                    t("translate.chunk_done", i=i+1, n=total_chunks, chars=len(chunk_result))
                )
                token_placeholder.caption(
                    f"📊 Tokens: +{format_tokens(chunk_input_tokens)} in / "
                    f"+{format_tokens(chunk_output_tokens)} out · "
                    f"累计 {format_tokens(cumulative_input_tokens)} in / "
                    f"{format_tokens(cumulative_output_tokens)} out"
                )

            status_placeholder.text(t("translate.stitching"))
            translated_text = "\n\n".join(translated_chunks)

            if not translated_text.strip():
                raise RuntimeError("翻译结果为空。")

            st.session_state[KEY_TRANSLATED_TEXT] = translated_text
            progress_bar.progress(1.0)
            status_placeholder.success(
                t("translate.all_done", chunks=total_chunks, total_chars=len(translated_text))
            )
            token_placeholder.caption(
                f"📊 总消耗: {format_tokens(cumulative_input_tokens)} input · "
                f"{format_tokens(cumulative_output_tokens)} output · "
                f"{format_tokens(cumulative_input_tokens + cumulative_output_tokens)} total"
            )

        except Exception as e:
            st.session_state[KEY_TRANSLATED_TEXT] = ""
            st.session_state["_translate_error"] = f"翻译失败: {str(e)[:300]}"
        finally:
            # 清理阶段状态
            st.session_state["_translate_stage"] = "ready"
            st.session_state["_translate_glossary"] = ""
            st.session_state["_translate_glossary_final"] = ""
            st.session_state["_translate_chunks"] = []
            st.session_state["_translate_params"] = {}
            st.session_state[KEY_TRANSLATING] = False

        st.rerun()

    # ---- 显示翻译结果 ----
    translated = st.session_state[KEY_TRANSLATED_TEXT]
    if translated:
        st.divider()
        st.success(t("translate.done", chars=len(translated)))

        src_col, tgt_col = st.columns(2)
        with src_col:
            st.subheader(f"📄 {t('translate.original')}")
            src_display = paper.abstract if scope == "abstract" and paper.abstract else paper.full_text[:8000]
            st.text_area(
                "original_text",
                value=src_display,
                height=500,
                key="translate_original_display",
                label_visibility="collapsed",
                disabled=True,
            )

        with tgt_col:
            st.subheader(f"🌐 {t('translate.translated')}")
            st.text_area(
                "translated_text",
                value=translated,
                height=500,
                key="translate_translated_display",
                label_visibility="collapsed",
                disabled=True,
            )

        st.divider()
        dl1, dl2, dl3 = st.columns(3)
        date_str = datetime.now().strftime("%Y%m%d")
        base_name = t("translate.export_filename", title=paper.title[:30], lang=tgt_lang)
        safe_name = re.sub(r'[^\w\-]', '_', base_name)

        with dl1:
            md_bytes = export_markdown(translated, metadata={"title": paper.title, "translated_to": tgt_lang})
            st.download_button(
                t("translate.download_md"), md_bytes, f"{safe_name}_{date_str}.md",
                "text/markdown", use_container_width=True,
            )
        with dl2:
            docx_bytes = export_docx(translated)
            st.download_button(
                t("translate.download_docx"), docx_bytes, f"{safe_name}_{date_str}.docx",
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True,
            )
        with dl3:
            txt_bytes = export_text(translated)
            st.download_button(
                t("translate.download_txt"), txt_bytes, f"{safe_name}_{date_str}.txt",
                "text/plain", use_container_width=True,
            )


# ============================================================
# 主应用
# ============================================================
