type Props = {
  value: string;
  onChange: (value: string) => void;
};

export function TargetRoleSelect({ value, onChange }: Props) {
  return (
    <label className="grid gap-2">
      <span className="label">Target role</span>
      <input
        className="field"
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder="Frontend Engineer, Product Engineer, Full-stack Engineer"
      />
    </label>
  );
}
