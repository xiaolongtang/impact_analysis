import { useState } from "react";
import { Button, Input, Space, Typography } from "antd";
import { useI18n } from "../../../i18n";

const { Text } = Typography;

type Props = {
  dataKey?: string;
  label?: string;
  placeholder?: string;
  submitText?: string;
  onSubmit: (key: string, value: string) => void;
};

export default function XInput({ dataKey, label, placeholder, submitText, onSubmit }: Props) {
  const { t } = useI18n();
  const [value, setValue] = useState("");

  if (!dataKey) {
    return <Text type="secondary">{t("ui.missingDataKey")}</Text>;
  }

  return (
    <Space direction="vertical" style={{ width: "100%" }}>
      {label ? <Text>{label}</Text> : null}
      <Space.Compact style={{ width: "100%" }}>
        <Input
          value={value}
          placeholder={placeholder || t("ui.input.placeholder")}
          onChange={(event) => setValue(event.target.value)}
          onPressEnter={() => value.trim() && onSubmit(dataKey, value.trim())}
        />
        <Button type="primary" onClick={() => value.trim() && onSubmit(dataKey, value.trim())}>
          {submitText || t("ui.submit")}
        </Button>
      </Space.Compact>
    </Space>
  );
}
