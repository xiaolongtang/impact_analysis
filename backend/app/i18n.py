from __future__ import annotations

from typing import Any

Lang = str

_MESSAGES: dict[str, dict[str, str]] = {
    "zh": {
        "error.unsupported_intent": "暂时只支持 data model impact analysis，请输入相关需求。",
        "error.session_expired": "会话已过期，请重新输入需求。",
        "error.no_candidates": "未找到匹配的 Data Model，请检查 fieldName 后重试。",
        "error.candidates_empty": "候选列表为空，请重新输入 fieldName。",
        "error.invalid_selection": "选择无效，请从候选列表中选择。",
        "error.unknown_submit": "未知的提交类型。",
        "field.prompt": "请输入要分析的 Data Model fieldName：",
        "field.label": "fieldName",
        "field.placeholder": "例如：customer_id",
        "field.submit": "下一步",
        "model.prompt": "找到多个同名 fieldName 的 Data Model，请选择一个：",
        "model.label": "DataModel",
        "model.submit": "开始分析",
        "result.graph_title": "下游影响分析图（深度 {depth}）：",
        "result.table_title": "下游影响清单（示例）：",
        "result.table_empty": "暂无下游影响数据。",
        "result.summary_title": "**总结：**",
        "summary.no_llm": "暂无 LLM 服务，已返回原始下游影响清单。",
        "summary.llm_failed": "LLM 总结失败：{error}。请参考下游清单与图。",
        "graphviz.failed": "Graphviz 渲染失败：{error}",
    },
    "en": {
        "error.unsupported_intent": "Only data model impact analysis is supported for now. Please enter a relevant request.",
        "error.session_expired": "Session expired. Please resend your request.",
        "error.no_candidates": "No matching Data Model found. Please check fieldName and try again.",
        "error.candidates_empty": "Candidate list is empty. Please enter fieldName again.",
        "error.invalid_selection": "Invalid selection. Please choose from the candidate list.",
        "error.unknown_submit": "Unknown submit type.",
        "field.prompt": "Enter the Data Model fieldName to analyze:",
        "field.label": "fieldName",
        "field.placeholder": "e.g. customer_id",
        "field.submit": "Next",
        "model.prompt": "Multiple Data Models share the same fieldName. Please choose one:",
        "model.label": "DataModel",
        "model.submit": "Start analysis",
        "result.graph_title": "Downstream impact graph (depth {depth}):",
        "result.table_title": "Downstream list (sample):",
        "result.table_empty": "No downstream impact data.",
        "result.summary_title": "**Summary:**",
        "summary.no_llm": "LLM service is unavailable. Returning the downstream list only.",
        "summary.llm_failed": "LLM summary failed: {error}. Please refer to the downstream list and graph.",
        "graphviz.failed": "Graphviz render failed: {error}",
    },
}


def normalize_lang(lang: str | None) -> str:
    if not lang:
        return "zh"
    lang = lang.lower()
    return "en" if lang.startswith("en") else "zh"


def t(lang: str | None, key: str, **kwargs: Any) -> str:
    lang = normalize_lang(lang)
    template = _MESSAGES.get(lang, {}).get(key) or _MESSAGES["zh"].get(key) or key
    if kwargs:
        try:
            return template.format(**kwargs)
        except Exception:
            return template
    return template
