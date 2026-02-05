import { useMemo, useState } from "react";
import { Button, Space, Table, Typography } from "antd";
import type { ColumnsType } from "antd/es/table";
import { useI18n } from "../../../i18n";

const { Text } = Typography;

type RowItem = {
  model_id: string;
  field_name: string;
  name: string;
};

type Props = {
  dataKey?: string;
  label?: string;
  rowsJson?: string;
  submitText?: string;
  onSubmit: (key: string, value: string) => void;
};

const columns: ColumnsType<RowItem> = [
  { title: "model_id", dataIndex: "model_id" },
  { title: "field_name", dataIndex: "field_name" },
  { title: "name", dataIndex: "name" },
];

export default function XTable({ dataKey, label, rowsJson, submitText, onSubmit }: Props) {
  const { t } = useI18n();
  const rows = useMemo<RowItem[]>(() => {
    if (!rowsJson) {
      return [];
    }
    try {
      return JSON.parse(rowsJson) as RowItem[];
    } catch {
      return [];
    }
  }, [rowsJson]);

  const [selectedId, setSelectedId] = useState<string | null>(null);

  if (!dataKey) {
    return <Text type="secondary">{t("ui.missingDataKey")}</Text>;
  }

  if (!rows.length) {
    return <Text type="secondary">{t("ui.noOptions")}</Text>;
  }

  return (
    <Space direction="vertical" style={{ width: "100%" }}>
      {label ? <Text>{label}</Text> : null}
      <Table<RowItem>
        size="small"
        rowKey="model_id"
        columns={columns}
        dataSource={rows}
        pagination={false}
        rowSelection={{
          type: "radio",
          selectedRowKeys: selectedId ? [selectedId] : [],
          onChange: (keys) => setSelectedId((keys[0] as string) || null),
        }}
        onRow={(record) => ({
          onClick: () => setSelectedId(record.model_id),
        })}
      />
      <Button type="primary" disabled={!selectedId} onClick={() => selectedId && onSubmit(dataKey, selectedId)}>
        {submitText || t("ui.submit")}
      </Button>
    </Space>
  );
}
