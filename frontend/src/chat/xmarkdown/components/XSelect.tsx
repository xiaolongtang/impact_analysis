import { useMemo, useState } from "react";
import { Button, Select, Space, Typography } from "antd";
import { useI18n } from "../../../i18n";

const { Text } = Typography;

type Option = {
  label: string;
  value: string;
};

type Props = {
  dataKey?: string;
  label?: string;
  optionsJson?: string;
  submitText?: string;
  onSubmit: (key: string, value: string) => void;
};

export default function XSelect({ dataKey, label, optionsJson, submitText, onSubmit }: Props) {
  const { t } = useI18n();
  const options = useMemo<Option[]>(() => {
    if (!optionsJson) {
      return [];
    }
    try {
      return JSON.parse(optionsJson) as Option[];
    } catch {
      return [];
    }
  }, [optionsJson]);

  const [value, setValue] = useState<string | undefined>();

  if (!dataKey) {
    return <Text type="secondary">{t("ui.missingDataKey")}</Text>;
  }

  return (
    <Space direction="vertical" style={{ width: "100%" }}>
      {label ? <Text>{label}</Text> : null}
      <Select
        placeholder={t("ui.select.placeholder")}
        options={options}
        value={value}
        onChange={(val) => setValue(val)}
        style={{ width: "100%" }}
      />
      <Button type="primary" onClick={() => value && onSubmit(dataKey, value)}>
        {submitText || t("ui.submit")}
      </Button>
    </Space>
  );
}
