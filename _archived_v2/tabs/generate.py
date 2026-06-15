"""Tab 4: Generate — outline + architecture diagram + full body text."""
import re
import streamlit as st
from src.i18n import t, get_lang
from src.session_manager import (
    KEY_PAPERS, KEY_API_KEY, KEY_PROVIDER, KEY_MODEL,
    KEY_OUTPUT_CONFIG, KEY_GENERATED_TEXT, KEY_TOKEN_BUDGET,
    KEY_GENERATION_RUNNING, KEY_OUTLINE, KEY_ARCHITECTURE_DIAGRAM,
    KEY_OUTLINE_CONFIRMED, KEY_ACTIVE_OUTLINE, KEY_ACTIVE_DIAGRAM, KEY_OUTLINE_EDIT_MODE,
    KEY_FORMAT_REQUIREMENTS,
)
from src.prompt_templates import (
    MODE_LABELS_ZH, FIELD_OPTIONS, build_full_request, build_outline_prompt,
)
from src.text_provider import get_provider_display_name
from src.services.llm import call_llm, track_api_call, render_mermaid


def _on_outline_click():
    """大纲生成按钮回调 — 在 widget 重新渲染前设置 flag，避免时序竞争。"""
    st.session_state["_do_outline_gen"] = True


def _on_body_click():
    """正文生成按钮回调 — 同上。"""
    st.session_state["_do_body_gen"] = True


def render():
    st.header(t("generate.header"))

    papers = st.session_state[KEY_PAPERS]
    selected = [p for p in papers if p.selected]
    config = st.session_state[KEY_OUTPUT_CONFIG]
    api_key = st.session_state[KEY_API_KEY]
    provider = st.session_state[KEY_PROVIDER]
    has_outline = bool(st.session_state[KEY_OUTLINE])
    has_confirmed = st.session_state[KEY_OUTLINE_CONFIRMED]

    if not selected:
        st.warning(t("generate.no_papers"))
        return
    if not api_key:
        st.warning(t("generate.no_api_key", provider_name=get_provider_display_name(provider)))
        return

    budget = st.session_state.get(KEY_TOKEN_BUDGET)
    if budget and budget.warning == "exceeded":
        st.error(t("generate.token_exceeded"))
        return

    provider_label = get_provider_display_name(provider)
    st.info(
        t("generate.ready",
          mode=MODE_LABELS_ZH[config.mode],
          lang=t("configure.language_zh") if config.language == "zh" else t("configure.language_en"),
          provider=provider_label,
          count=len(selected))
    )

    # ================================================
    # 阶段 1：生成大纲和架构图
    # ================================================
    st.divider()
    st.subheader(t("generate.phase1_title"))

    col1, col2 = st.columns([1, 3])
    with col1:
        st.button(
            t("generate.outline_btn"),
            type="secondary",
            use_container_width=True,
            disabled=has_confirmed or st.session_state.get(KEY_GENERATION_RUNNING, False),
            on_click=_on_outline_click,
            key="trigger_outline",
        )
    with col2:
        if has_confirmed:
            st.success(t("generate.outline_confirmed"))
        elif has_outline:
            st.info(t("generate.outline_review_hint"))
        else:
            st.caption(t("generate.outline_placeholder"))

    if st.session_state.pop("_do_outline_gen", False):
        st.session_state[KEY_GENERATION_RUNNING] = True
        try:
            with st.spinner(t("generate.generating_outline")):
                _run_outline_generation(papers, config, api_key, provider)
        except Exception as e:
            st.session_state["_outline_error"] = str(e)[:500]
        finally:
            st.session_state[KEY_GENERATION_RUNNING] = False
        st.rerun()

    # 显示大纲生成错误（如有）
    outline_error = st.session_state.pop("_outline_error", "")
    if outline_error:
        st.error(f"大纲生成失败: {outline_error}")

    # 显示并编辑大纲
    if has_outline and not has_confirmed:
        raw_outline = st.session_state[KEY_OUTLINE]
        raw_diagram = st.session_state[KEY_ARCHITECTURE_DIAGRAM]

        # 提取 mermaid 代码
        mermaid_match = re.search(r'```mermaid\s*\n(.*?)```', raw_outline, re.DOTALL)
        mermaid_code = mermaid_match.group(1).strip() if mermaid_match else raw_diagram

        # 纯文本大纲（去掉 mermaid 代码块）
        outline_text = raw_outline
        if mermaid_match:
            outline_text = raw_outline[:mermaid_match.start()] + raw_outline[mermaid_match.end():]
        outline_text = outline_text.strip()

        # 当前生效的大纲（可能是用户编辑过的）
        active_outline = st.session_state.get(KEY_ACTIVE_OUTLINE, outline_text)
        active_diagram = st.session_state.get(KEY_ACTIVE_DIAGRAM, mermaid_code)

        # ---- 操作按钮（先放按钮，用户进来了直接能看到）----
        edit_mode = st.session_state.get(KEY_OUTLINE_EDIT_MODE, "")

        st.info(t("generate.outline_review_tip"))
        col1, col2, col3 = st.columns(3)
        with col1:
            if edit_mode != "manual":
                if st.button(t("generate.outline_edit_manual"), use_container_width=True):
                    st.session_state[KEY_OUTLINE_EDIT_MODE] = "manual"
                    st.session_state["manual_outline"] = active_outline
                    st.rerun()
        with col2:
            if edit_mode != "ai":
                if st.button(t("generate.outline_regen_ai"), use_container_width=True):
                    st.session_state[KEY_OUTLINE_EDIT_MODE] = "ai"
                    st.rerun()
        with col3:
            if st.button(t("generate.outline_confirm_btn"), type="primary", use_container_width=True):
                if edit_mode == "manual":
                    active_outline = st.session_state.get("manual_outline", active_outline)
                st.session_state[KEY_ACTIVE_OUTLINE] = active_outline
                st.session_state[KEY_ACTIVE_DIAGRAM] = active_diagram
                st.session_state[KEY_OUTLINE] = active_outline
                st.session_state[KEY_ARCHITECTURE_DIAGRAM] = active_diagram
                st.session_state[KEY_OUTLINE_CONFIRMED] = True
                st.session_state[KEY_GENERATED_TEXT] = ""
                st.session_state[KEY_OUTLINE_EDIT_MODE] = ""
                st.rerun()

        st.divider()

        # 大纲内容
        with st.expander(t("generate.outline_expander"), expanded=True):
            st.markdown(active_outline)

        # 架构图
        with st.expander(t("generate.diagram_expander"), expanded=True):
            if active_diagram:
                render_mermaid(active_diagram)
            else:
                st.info(t("generate.diagram_not_found"))

        # ---- 手动修改模式 ----
        if edit_mode == "manual":
            st.divider()
            st.caption(t("generate.outline_edit_hint"))
            edited = st.text_area(
                t("generate.outline_edit_area"),
                key="manual_outline",
                height=400,
                label_visibility="collapsed",
            )
            st.session_state[KEY_ACTIVE_OUTLINE] = edited
            c1, c2 = st.columns(2)
            with c1:
                if st.button(t("generate.save_changes"), use_container_width=True):
                    st.session_state[KEY_ACTIVE_OUTLINE] = edited
                    st.session_state[KEY_OUTLINE] = edited
                    st.session_state[KEY_OUTLINE_EDIT_MODE] = ""
                    st.rerun()
            with c2:
                if st.button(t("generate.cancel_edit"), use_container_width=True):
                    st.session_state[KEY_OUTLINE_EDIT_MODE] = ""
                    st.rerun()

        # ---- AI 重新生成模式 ----
        if edit_mode == "ai":
            st.divider()
            st.caption(t("generate.ai_regen_hint"))
            mod_req = st.text_area(
                t("generate.ai_regen_placeholder"),
                key="outline_mod_req",
                height=120,
                placeholder=t("generate.ai_regen_placeholder"),
            )
            c1, c2 = st.columns(2)
            with c1:
                if st.button(t("generate.ai_regen_btn"), type="primary", use_container_width=True, key="trigger_regen_outline"):
                    if mod_req.strip():
                        _regenerate_outline_with_feedback(
                            papers, config, api_key, provider,
                            active_outline, active_diagram, mod_req,
                        )
                        st.session_state[KEY_OUTLINE_EDIT_MODE] = ""
                        st.rerun()
            with c2:
                if st.button(t("generate.cancel_edit"), use_container_width=True):
                    st.session_state[KEY_OUTLINE_EDIT_MODE] = ""
                    st.rerun()

        # 重置按钮
        if st.button(t("generate.reset_outline_btn")):
            for k in ["active_outline", "active_diagram", "outline_edit_mode",
                       "manual_outline", "outline_mod_req"]:
                st.session_state.pop(k, None)
            st.session_state[KEY_OUTLINE] = ""
            st.session_state[KEY_ARCHITECTURE_DIAGRAM] = ""
            st.session_state[KEY_OUTLINE_CONFIRMED] = False
            st.rerun()

    # ================================================
    # 阶段 2：生成正文
    # ================================================
    if has_confirmed:
        st.divider()
        st.subheader(t("generate.phase2_title"))

        st.caption(t("generate.phase2_hint"))

        col1, col2 = st.columns([1, 3])
        with col1:
            st.button(
                t("generate.body_btn"),
                type="primary",
                use_container_width=True,
                key="trigger_generate_body",
                disabled=st.session_state.get(KEY_GENERATION_RUNNING, False),
                on_click=_on_body_click,
            )

        if st.session_state.pop("_do_body_gen", False):
            st.session_state[KEY_GENERATION_RUNNING] = True
            try:
                confirmed_outline = st.session_state[KEY_OUTLINE]
                _run_generation_with_outline(selected, config, api_key, provider, confirmed_outline)
            except Exception as e:
                st.session_state["_body_error"] = str(e)[:500]
            finally:
                st.session_state[KEY_GENERATION_RUNNING] = False
            st.rerun()

        # 显示正文生成错误（如有）
        body_error = st.session_state.pop("_body_error", "")
        if body_error:
            st.error(f"正文生成失败: {body_error}")

        # 续写触发（在按钮渲染前检查独立 flag，避免被按钮 widget 覆盖）
        if st.session_state.get("_resume_body_gen", False):
            st.session_state["_resume_body_gen"] = False
            st.session_state[KEY_GENERATION_RUNNING] = True
            try:
                confirmed_outline = st.session_state[KEY_OUTLINE]
                _run_generation_with_outline(selected, config, api_key, provider, confirmed_outline)
            except Exception as e:
                st.session_state["_body_error"] = str(e)[:500]
            finally:
                st.session_state[KEY_GENERATION_RUNNING] = False
            st.rerun()

        # 检测中断后未完成的生成
        partial = st.session_state.get("_gen_partial", "")
        if partial and not st.session_state[KEY_GENERATED_TEXT] and \
           not st.session_state.get("_do_body_gen", False):
            st.warning(t("generate.partial_warning"))
            if st.button(t("generate.continue_btn"), type="primary"):
                st.session_state["_resume_body_gen"] = True
                st.session_state[KEY_GENERATED_TEXT] = partial
                st.rerun()

        # 显示生成结果
        if st.session_state[KEY_GENERATED_TEXT]:
            st.divider()
            st.subheader(t("generate.result_title"))
            with st.expander(t("generate.view_full"), expanded=True):
                st.markdown(st.session_state[KEY_GENERATED_TEXT])

        # 重置
        if st.session_state[KEY_GENERATED_TEXT]:
            if st.button(t("generate.reset_all_btn")):
                for k in ["outline_key_val", "diagram_key_val", "_outline_version"]:
                    st.session_state.pop(k, None)
                st.session_state[KEY_OUTLINE] = ""
                st.session_state[KEY_ARCHITECTURE_DIAGRAM] = ""
                st.session_state[KEY_OUTLINE_CONFIRMED] = False
                st.session_state[KEY_GENERATED_TEXT] = ""
                st.rerun()

def _regenerate_outline_with_feedback(papers, config, api_key, provider, old_outline, old_diagram, feedback):
    """根据用户反馈重新生成大纲。注意：不要在函数内修改 KEY_GENERATION_RUNNING！"""
    try:
        field_name = FIELD_OPTIONS.get(config.field, "材料科学")
        papers_summary = "（论文列表同上一次生成）"

        prompt = (
            f"你是{field_name}领域的研究员。之前生成了以下论文大纲：\n\n"
            f"## 当前大纲\n{old_outline}\n\n"
            f"## 用户修改需求\n{feedback}\n\n"
            f"请根据用户需求修改大纲。保持原有格式，重新输出完整大纲和 Mermaid 架构图。\n"
            f"先输出大纲，再用 ```mermaid 代码块输出架构图。"
        )
        system = f"你是{field_name}领域的研究员。按需求修改大纲。"

        messages = [{"role": "user", "content": prompt}]
        model = st.session_state[KEY_MODEL]
        full_text = ""

        full_text = call_llm(provider, api_key, system, messages, model, max_tokens=4096)
        track_api_call(system + prompt, full_text)

        new_diagram = ""
        mermaid_match = re.search(r'```mermaid\s*\n(.*?)```', full_text, re.DOTALL)
        if mermaid_match:
            new_diagram = mermaid_match.group(1).strip()

        new_outline = full_text
        if mermaid_match:
            new_outline = full_text[:mermaid_match.start()] + full_text[mermaid_match.end():]

        st.session_state[KEY_OUTLINE] = new_outline.strip()
        st.session_state[KEY_ARCHITECTURE_DIAGRAM] = new_diagram
        st.session_state.pop(KEY_ACTIVE_OUTLINE, None)
        st.session_state.pop(KEY_ACTIVE_DIAGRAM, None)

    except Exception as e:
        st.error(t("generate.ai_regen_failed", error=e))


def _run_outline_generation(papers, config, api_key, provider):
    """生成论文大纲和架构图。不在函数内操作 Streamlit widget。"""
    prompt = build_outline_prompt(papers, config)
    system = f"你是{FIELD_OPTIONS.get(config.field, '材料科学')}领域的研究员。请按要求输出大纲和架构图。"
    messages = [{"role": "user", "content": prompt}]
    model = st.session_state[KEY_MODEL]

    full_text = ""

    full_text = call_llm(provider, api_key, system, messages, model, max_tokens=4096)
    track_api_call(system + prompt, full_text)

    st.session_state[KEY_OUTLINE] = full_text


def _run_generation_with_outline(papers, config, api_key, provider, outline):
    """基于确认的大纲生成正文，流式输出到页面。"""
    format_req = st.session_state.get(KEY_FORMAT_REQUIREMENTS, "")
    system_prompt, user_prompt = build_full_request(
        config.mode, papers, config,
        format_requirements=format_req,
    )
    user_prompt += (
        f"\n\n---\n## 已确认的论文大纲（请严格按照此大纲写作）\n{outline}"
    )

    model = st.session_state[KEY_MODEL]
    max_tokens = min(config.target_length * 3, 32000)
    messages = [{"role": "user", "content": user_prompt}]

    # 续写模式：从已有内容后追加
    existing_text = st.session_state[KEY_GENERATED_TEXT] or ""
    if existing_text:
        user_prompt += f"\n\n---\n## 上文已生成的内容（请从下文继续写，不要重复上文）\n{existing_text[-500:]}"

    # 流式输出 — 动效容器包裹
    st.markdown(f"""
    <div class="litflow-generating-box">
        <div class="gen-status"><span class="litflow-pulse-dot"></span> {t('generate.generating_status')}</div>
        <div style="font-size:0.78rem;color:#94A3B8;margin-top:4px;">
            {t('generate.interruption_tip')}
        </div>
    """, unsafe_allow_html=True)

    placeholder = st.empty()
    full_text = existing_text
    chunk_count = 0

    client = unified_create_client(provider, api_key)
    stream = unified_stream_generate(provider, client, system_prompt, messages, model, max_tokens)

    for chunk in stream:
        full_text += chunk
        chunk_count += 1
        if chunk_count % 3 == 0:
            placeholder.markdown(
                f'<div class="litflow-fade-in">{full_text}<span class="litflow-typing"></span></div>',
                unsafe_allow_html=True,
            )
        # 每 20 个片段保存一次，刷新页面后可恢复
        if chunk_count % 20 == 0:
            st.session_state["_gen_partial"] = full_text

    placeholder.markdown(full_text)
    st.markdown("</div>", unsafe_allow_html=True)
    track_api_call(system_prompt + user_prompt, full_text)
    st.session_state[KEY_GENERATED_TEXT] = full_text
    st.session_state["_gen_partial"] = ""  # 清除部分保存


# ============================================================
# 标签页 5：导出
# ============================================================
