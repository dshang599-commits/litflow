"""Tab 5: Export — format parsing, image generation, text optimization, downloads."""
import json, re, os, tempfile
from datetime import datetime
import streamlit as st
from src.i18n import t, get_lang
from src.session_manager import (
    KEY_PAPERS, KEY_API_KEY, KEY_PROVIDER, KEY_MODEL,
    KEY_OUTPUT_CONFIG, KEY_GENERATED_TEXT,
    KEY_IMG_API_KEY, KEY_IMG_PROVIDER, KEY_IMG_GENERATED, KEY_IMG_RUNNING, KEY_FORMAT_PARAMS, KEY_FORMAT_REQUIREMENTS,
)
from src.token_counter import format_tokens
from src.prompt_templates import FIELD_OPTIONS, FIELD_ENGLISH
from src.optimize_prompts import build_polish_prompt, build_expand_shrink_prompt, build_deai_prompt
from src.exporter import export_markdown, export_docx, export_text, export_pdf, export_latex
from src.image_generator import (
    get_providers as get_img_providers,
    generate_image, extract_figure_descriptions, build_figure_prompt,
)
from src.services.llm import call_llm, track_api_call

def _extract_format_text(uploaded_file) -> str:
    """Extract text from format requirements file (PDF/Word/TXT)."""
    suffix = uploaded_file.name.rsplit(".", 1)[-1].lower() if "." in uploaded_file.name else "txt"
    with tempfile.NamedTemporaryFile(suffix=f".{suffix}", delete=False) as tmp:
        tmp.write(uploaded_file.read())
        tmp_path = tmp.name
    try:
        if suffix == "txt":
            return uploaded_file.read().decode("utf-8", errors="replace")
        elif suffix == "pdf":
            from src.pdf_processor import extract_pdf
            paper = extract_pdf(tmp_path)
            return paper.full_text if paper else ""
        elif suffix == "docx":
            from docx import Document
            doc = Document(tmp_path)
            return "\n".join(p.text for p in doc.paragraphs)
    except Exception:
        return ""
    finally:
        try: os.unlink(tmp_path)
        except OSError: pass


def _parse_format_with_ai(format_text: str) -> dict | None:
    """用 AI 将自然语言格式要求解析为结构化排版参数。"""
    api_key = st.session_state[KEY_API_KEY]
    provider = st.session_state[KEY_PROVIDER]
    model = st.session_state[KEY_MODEL]

    if not api_key or not format_text:
        return None

    prompt = (
        "请从以下学术论文格式要求中提取排版参数，仅返回 JSON，不要任何解释。\n\n"
        "JSON 格式：\n"
        '{\n'
        '  "body_font": "正文英文字体",\n'
        '  "body_font_cn": "正文中文字体",\n'
        '  "body_size": 正文字号数字,\n'
        '  "heading1_font": "一级标题字体",\n'
        '  "heading1_size": 一级标题字号,\n'
        '  "heading2_font": "二级标题字体",\n'
        '  "heading2_size": 二级标题字号,\n'
        '  "heading3_font": "三级标题字体",\n'
        '  "heading3_size": 三级标题字号,\n'
        '  "line_spacing": 行距数字(1.0/1.25/1.5/2.0),\n'
        '  "margin_top": 上边距cm数字,\n'
        '  "margin_bottom": 下边距cm数字,\n'
        '  "margin_left": 左边距cm数字,\n'
        '  "margin_right": 右边距cm数字,\n'
        '  "title_page": true或false,\n'
        '  "first_line_indent": 首行缩进字符数(0/2)\n'
        '}\n\n'
        '如果某项没有明确要求，使用常见学术默认值。\n\n'
        f'格式要求原文：\n{format_text[:8000]}'
    )
    system = "你是学术排版专家。只返回JSON，不要其他内容。"

    messages = [{"role": "user", "content": prompt}]

    try:
        raw = call_llm(provider, api_key, system, messages, model, max_tokens=1024)
        track_api_call(system + prompt, raw)

        # Extract JSON from response
        import json, re
        json_match = re.search(r'\{.*\}', raw, re.DOTALL)
        if json_match:
            return json.loads(json_match.group())
        return None
    except Exception:
        return None


def render():
    st.header(t("export.header"))
    st.caption(t("export.caption"))

    text = st.session_state[KEY_GENERATED_TEXT]
    config = st.session_state[KEY_OUTPUT_CONFIG]
    papers = st.session_state[KEY_PAPERS]
    selected_count = sum(1 for p in papers if p.selected)

    if not text:
        st.info(t("export.no_content"))
        return

    with st.expander(t("export.preview"), expanded=False):
        st.markdown(text)

    # ===== 格式要求导入与解析 =====
    st.divider()
    st.subheader(t("export.format_section"))

    if "format_params" not in st.session_state:
        st.session_state[KEY_FORMAT_PARAMS] = None
    if "format_requirements" not in st.session_state:
        st.session_state[KEY_FORMAT_REQUIREMENTS] = ""

    # 格式要求文件上传
    format_file = st.file_uploader(
        t("export.format_uploader"),
        type=["pdf", "docx", "txt"],
        key="export_format_uploader",
        help=t("export.format_uploader_help"),
    )

    if format_file is not None:
        format_text = _extract_format_text(format_file)
        if format_text:
            st.session_state[KEY_FORMAT_REQUIREMENTS] = format_text[:200000]
            st.success(t("export.format_loaded", chars=len(st.session_state[KEY_FORMAT_REQUIREMENTS])))
            with st.expander(t("export.format_preview")):
                st.text(st.session_state[KEY_FORMAT_REQUIREMENTS][:1500])
        else:
            st.warning(t("export.format_unrecognized"))

    # 解析格式按钮
    if st.session_state[KEY_FORMAT_REQUIREMENTS] and not st.session_state[KEY_FORMAT_PARAMS]:
        if st.button(t("export.parse_format_btn"), type="secondary"):
            with st.spinner(t("export.parsing_format")):
                parsed = _parse_format_with_ai(st.session_state[KEY_FORMAT_REQUIREMENTS])
                if parsed:
                    st.session_state[KEY_FORMAT_PARAMS] = parsed
                    st.rerun()

    # 显示已解析的格式参数
    if st.session_state[KEY_FORMAT_PARAMS]:
        fp = st.session_state[KEY_FORMAT_PARAMS]
        st.success(t("export.format_ready"))
        with st.expander(t("export.view_format_params")):
            st.json(fp)
        if st.button(t("export.clear_format_btn")):
            st.session_state[KEY_FORMAT_PARAMS] = None
            st.session_state[KEY_FORMAT_REQUIREMENTS] = ""
            st.rerun()
    elif st.session_state[KEY_FORMAT_REQUIREMENTS]:
        st.info(t("export.format_click_hint"))

    # ===== 图片生成 =====
    st.divider()
    st.subheader(t("export.figure_section"))

    figures = extract_figure_descriptions(text)
    img_key = st.session_state[KEY_IMG_API_KEY]
    img_provider_id = st.session_state[KEY_IMG_PROVIDER]
    img_providers = get_providers()
    img_provider = img_providers.get(img_provider_id)

    if not figures:
        st.info(t("export.figure_no_markers"))
    else:
        st.success(t("export.figure_count", count=len(figures)))

        for i, fig in enumerate(figures):
            with st.expander(f"Fig {i+1}: {fig['title']}" if get_lang() == "en" else f"图 {i+1}: {fig['title']}", expanded=(i == 0)):
                st.caption(f"**{t('export.figure_description')}**{t('export.figure_send_hint')}")
                st.text(fig["description"])

                # Show already generated images for this figure
                existing = [
                    img for img in st.session_state[KEY_IMG_GENERATED]
                    if img.get("fig_index") == i
                ]
                if existing:
                    for j, img_data in enumerate(existing):
                        st.image(img_data["bytes"], caption=t("export.figure_generated", title=fig["title"]), width=600)
                        st.download_button(
                            label=t("export.download_image", i=i+1, j=j+1),
                            data=img_data["bytes"],
                            file_name=f"figure_{i+1}_{j+1}.png",
                            mime="image/png",
                            key=f"dl_{i}_{j}",
                        )

                if not img_key:
                    st.warning(t("export.figure_no_api_key"))
                elif st.button(
                    t("export.gen_fig_btn", i=i+1),
                    key=f"gen_img_{i}",
                    disabled=st.session_state[KEY_IMG_RUNNING],
                ):
                    st.session_state[KEY_IMG_RUNNING] = True
                    with st.spinner(t("export.gen_fig_running", provider=img_provider.name if img_provider else "AI", i=i+1)):
                        try:
                            field_en = FIELD_ENGLISH.get(config.field, "materials science")
                            prompt = build_figure_prompt(fig, field_en)
                            st.caption(f"_Prompt:_ {prompt[:200]}...")
                            image_bytes_list = generate_image(
                                img_provider_id,
                                img_key,
                                prompt,
                                size="1024x1024",
                                style="scientific",
                                n=1,
                            )
                            for img_bytes in image_bytes_list:
                                st.session_state[KEY_IMG_GENERATED].append({
                                    "fig_index": i,
                                    "title": fig["title"],
                                    "bytes": img_bytes,
                                })
                            st.rerun()
                        except Exception as e:
                            st.error(t("export.gen_fig_failed", error=e))
                        finally:
                            st.session_state[KEY_IMG_RUNNING] = False

        # Clear all images button
        if st.session_state[KEY_IMG_GENERATED]:
            st.divider()
            if st.button(t("export.clear_images_btn")):
                st.session_state[KEY_IMG_GENERATED] = []
                st.rerun()

    # ===== 文本优化 =====
    st.divider()
    st.subheader(t("optimize.section"))
    st.caption(t("optimize.caption"))

    api_key = st.session_state[KEY_API_KEY]
    provider = st.session_state[KEY_PROVIDER]
    model = st.session_state[KEY_MODEL]
    config = st.session_state[KEY_OUTPUT_CONFIG]
    field_name = FIELD_OPTIONS.get(config.field, "材料科学与工程")

    opt_col1, opt_col2, opt_col3, opt_col4 = st.columns(4)
    with opt_col1:
        if st.button(t("optimize.polish_btn"), use_container_width=True, help=t("optimize.polish_desc"),
                     disabled=not api_key, key="opt_polish"):
            with st.spinner(t("optimize.running", operation="表达润色" if get_lang() == "zh" else "Polish")):
                try:
                    prompt = build_polish_prompt(text, field_name, config.language)
                    system = f"你是{field_name}领域的资深学术编辑。请按要求润色文本。"
                    new_text = call_llm(provider, api_key, system, [{"role":"user","content":prompt}], model, max_tokens=16000)
                    if new_text.strip():
                        st.session_state[KEY_GENERATED_TEXT] = new_text
                        st.success(t("optimize.done", operation="润色完成" if get_lang()=="zh" else "Polish", chars=len(new_text)))
                        st.rerun()
                except Exception as e:
                    st.error(t("optimize.failed", operation="润色" if get_lang()=="zh" else "Polish", error=str(e)[:200]))
    with opt_col2:
        if st.button(t("optimize.shrink_btn"), use_container_width=True, help=t("optimize.shrink_desc"),
                     disabled=not api_key, key="opt_shrink"):
            with st.spinner(t("optimize.running", operation="缩写" if get_lang() == "zh" else "Shrink")):
                try:
                    target = f"目标：将文本字数缩减约 {max(15, int(len(text) * 0.15))}-{max(30, int(len(text) * 0.25))} 字，删除冗余表达，保留核心内容。"
                    strategy = ("- 句法压缩：将从句转化为短语，被动语态改为主动语态（如更简练）\n"
                               "- 剔除冗余：删除无意义的填充词和重复表述\n"
                               "- 合并同类：将表达相近的句子合并，避免重复论证")
                    prompt = build_expand_shrink_prompt(text, field_name, config.language, "缩写精简", target, strategy)
                    system = f"你是{field_name}领域的资深编辑。"
                    new_text = call_llm(provider, api_key, system, [{"role":"user","content":prompt}], model, max_tokens=16000)
                    if new_text.strip():
                        st.session_state[KEY_GENERATED_TEXT] = new_text
                        st.success(t("optimize.done", operation="缩写完成" if get_lang()=="zh" else "Shrink", chars=len(new_text)))
                        st.rerun()
                except Exception as e:
                    st.error(t("optimize.failed", operation="缩写" if get_lang()=="zh" else "Shrink", error=str(e)[:200]))
    with opt_col3:
        if st.button(t("optimize.expand_btn"), use_container_width=True, help=t("optimize.expand_desc"),
                     disabled=not api_key, key="opt_expand"):
            with st.spinner(t("optimize.running", operation="扩写" if get_lang() == "zh" else "Expand")):
                try:
                    target = f"目标：将文本字数扩充约 {max(15, int(len(text) * 0.15))}-{max(30, int(len(text) * 0.25))} 字，增加细节论述和文献支撑。"
                    strategy = ("- 深度论证：对关键论点增加解释和文献支撑\n"
                               "- 细化描述：对方法、结果增加更多细节说明\n"
                               "- 适度重复核心观点：在不同章节用不同角度重申创新点")
                    prompt = build_expand_shrink_prompt(text, field_name, config.language, "扩写丰富", target, strategy)
                    system = f"你是{field_name}领域的资深学者。"
                    new_text = call_llm(provider, api_key, system, [{"role":"user","content":prompt}], model, max_tokens=16000)
                    if new_text.strip():
                        st.session_state[KEY_GENERATED_TEXT] = new_text
                        st.success(t("optimize.done", operation="扩写完成" if get_lang()=="zh" else "Expand", chars=len(new_text)))
                        st.rerun()
                except Exception as e:
                    st.error(t("optimize.failed", operation="扩写" if get_lang()=="zh" else "Expand", error=str(e)[:200]))
    with opt_col4:
        if st.button(t("optimize.deai_btn"), use_container_width=True, help=t("optimize.deai_desc"),
                     disabled=not api_key, key="opt_deai"):
            with st.spinner(t("optimize.running", operation="去AI味" if get_lang() == "zh" else "De-AI")):
                try:
                    prompt = build_deai_prompt(text, field_name, config.language)
                    system = f"你是严格的学术论文质检员。请检测并消除文本中的AI写作痕迹。"
                    new_text = call_llm(provider, api_key, system, [{"role":"user","content":prompt}], model, max_tokens=16000)
                    if new_text.strip():
                        st.session_state[KEY_GENERATED_TEXT] = new_text
                        st.success(t("optimize.done", operation="去AI完成" if get_lang()=="zh" else "De-AI", chars=len(new_text)))
                        st.rerun()
                except Exception as e:
                    st.error(t("optimize.failed", operation="去AI" if get_lang()=="zh" else "De-AI", error=str(e)[:200]))

    # ===== 下载选项 =====
    st.divider()
    st.subheader(t("export.download_section"))

    metadata = {
        "title": config.topic or t("export.filename_literature_review"),
        "date": datetime.now().strftime("%Y-%m-%d"),
        "model": st.session_state[KEY_MODEL],
        "paper_count": str(selected_count),
        "mode": config.mode,
    }

    col1, col2, col3, col4, col5 = st.columns(5)

    date_str = datetime.now().strftime('%Y%m%d')
    fp = st.session_state.get(KEY_FORMAT_PARAMS)  # 格式参数
    base_filename = t("export.filename_literature_review")

    with col1:
        md_bytes = export_markdown(text, metadata)
        st.download_button(
            label=t("export.download_md"),
            data=md_bytes,
            file_name=f"{base_filename}_{date_str}.md",
            mime="text/markdown",
            use_container_width=True,
        )

    with col2:
        try:
            docx_bytes = export_docx(text, metadata, fp)
            label = t("export.download_docx_formatted") if fp else t("export.download_docx")
            help_text = t("export.download_docx_help") if fp else None
            st.download_button(
                label=label,
                data=docx_bytes,
                file_name=f"{base_filename}_{date_str}.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True,
                help=help_text,
            )
        except Exception as e:
            st.error(t("export.docx_failed", error=e))

    with col3:
        try:
            pdf_bytes = export_pdf(text, metadata, fp)
            label = t("export.download_pdf_formatted") if fp else t("export.download_pdf")
            st.download_button(
                label=label,
                data=pdf_bytes,
                file_name=f"{base_filename}_{date_str}.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
        except Exception as e:
            st.error(t("export.pdf_failed", error=e))

    with col4:
        try:
            latex_bytes = export_latex(text, metadata)
            st.download_button(
                label=t("export.download_latex"),
                data=latex_bytes,
                file_name=f"{base_filename}_{date_str}.tex",
                mime="application/x-tex",
                use_container_width=True,
            )
        except Exception as e:
            st.error(t("export.latex_failed", error=e))

    with col5:
        txt_bytes = export_text(text)
        st.download_button(
            label=t("export.download_txt"),
            data=txt_bytes,
            file_name=f"{base_filename}_{date_str}.txt",
            mime="text/plain",
            use_container_width=True,
        )

    st.divider()
    st.caption(t("common.or_copy"))
    st.code(text, language="markdown", line_numbers=False)


# ============================================================
# Tab 6: 文献翻译
# ============================================================
