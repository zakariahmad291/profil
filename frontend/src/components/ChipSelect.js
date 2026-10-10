import { Check } from "lucide-react";

export const ChipSelect = ({ options, value, onChange, testPrefix, compact }) => {
  const toggle = (o) => onChange(value.includes(o) ? value.filter((v) => v !== o) : [...value, o]);
  return (
    <div className={compact ? "grid grid-cols-4 sm:grid-cols-8 gap-2" : "flex flex-wrap gap-2"}>
      {options.map((o) => {
        const on = value.includes(o);
        return (
          <button
            type="button"
            key={o}
            onClick={() => toggle(o)}
            data-testid={`${testPrefix}-${o.replace(/[^a-zA-Z0-9]+/g, "-").toLowerCase()}`}
            aria-pressed={on}
            className={`inline-flex items-center justify-center gap-1.5 rounded-full border px-3 py-1.5 text-sm transition-colors duration-150 ${
              on ? "bg-[#0F2C59] border-[#0F2C59] text-white" : "bg-white border-[#CBD5E1] text-[#334155] hover:border-[#0F2C59]"
            }`}
          >
            {on && <Check className="h-3.5 w-3.5" />}
            {o}
          </button>
        );
      })}
    </div>
  );
};
