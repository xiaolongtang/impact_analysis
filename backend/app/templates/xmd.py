from __future__ import annotations

import json
from typing import Any

from app.i18n import t


def render_field_name_input(lang: str | None = None) -> str:
    return f"""{t(lang, 'field.prompt')}

<x-input
  data-key="field_name"
  data-label="{t(lang, 'field.label')}"
  data-placeholder="{t(lang, 'field.placeholder')}"
  data-submit-text="{t(lang, 'field.submit')}">
</x-input>
""".strip()


def render_model_select(candidates: list[dict[str, Any]], lang: str | None = None) -> str:
    rows_json = json.dumps(candidates, ensure_ascii=False)
    return f"""{t(lang, 'model.prompt')}

<x-table
  data-key="model_id"
  data-label="{t(lang, 'model.label')}"
  data-rows='{rows_json}'
  data-submit-text="{t(lang, 'model.submit')}">
</x-table>
""".strip()


def render_result(conversation_id: str, table_rows: list[dict[str, str]], summary_md: str, depth: int, lang: str | None = None) -> str:
    if table_rows:
        header = "| model_id | field_name | name |\n|---|---|---|"
        rows = "\n".join(
            f"| {row['model_id']} | {row['field_name']} | {row['name']} |" for row in table_rows
        )
        table_md = f"{header}\n{rows}"
    else:
        table_md = t(lang, "result.table_empty")

    return f"""{t(lang, 'result.graph_title', depth=depth)}

<x-graph data-json="/api/impact-analysis/{conversation_id}/graph.json" data-src="/api/impact-analysis/{conversation_id}/graph.svg"></x-graph>

{t(lang, 'result.table_title')}
{table_md}

{t(lang, 'result.summary_title')}
{summary_md}
""".strip()
