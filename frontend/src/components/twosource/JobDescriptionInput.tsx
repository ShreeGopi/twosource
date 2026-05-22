type Props = {
  values: string[];
  onChange: (values: string[]) => void;
};

export function JobDescriptionInput({ values, onChange }: Props) {
  return (
    <section className="grid gap-3">
      <div className="flex items-center justify-between gap-3">
        <h2 className="text-lg font-semibold">Market Reality</h2>
        <button
          type="button"
          className="border border-ink px-3 py-2 text-sm font-semibold"
          onClick={() => onChange([...values, ""])}
        >
          Add job description
        </button>
      </div>
      {values.map((value, index) => (
        <label className="grid gap-2" key={index}>
          <span className="label">Job description {index + 1}</span>
          <textarea
            className="field min-h-32"
            value={value}
            onChange={(event) => {
              const next = [...values];
              next[index] = event.target.value;
              onChange(next);
            }}
          />
          {values.length > 1 ? (
            <button
              type="button"
              className="w-fit text-sm font-semibold text-rust"
              onClick={() => onChange(values.filter((_, itemIndex) => itemIndex !== index))}
            >
              Remove
            </button>
          ) : null}
        </label>
      ))}
    </section>
  );
}
