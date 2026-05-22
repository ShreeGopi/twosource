type Props = {
  value: string;
  onChange: (value: string) => void;
};

export function ResumeInput({ value, onChange }: Props) {
  return (
    <label className="grid gap-2">
      <span className="label">Resume text</span>
      <textarea
        className="field min-h-44"
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder="Paste resume text. Day 0 stores it as candidate source, not final truth."
      />
    </label>
  );
}
