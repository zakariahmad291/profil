import { useState } from "react";
import { Eye, EyeOff } from "lucide-react";

export const PinInput = ({ value, onChange, testId, autoFocus, onComplete }) => {
  const [show, setShow] = useState(false);
  const handle = (e) => {
    const v = e.target.value.replace(/\D/g, "").slice(0, 6);
    onChange(v);
    if (v.length === 6 && onComplete) onComplete(v);
  };
  return (
    <div className="relative">
      <input
        type={show ? "text" : "password"}
        inputMode="numeric"
        autoComplete="off"
        maxLength={6}
        value={value}
        onChange={handle}
        autoFocus={autoFocus}
        placeholder="••••••"
        data-testid={testId}
        className="w-full h-14 rounded-lg border border-[#CBD5E1] bg-white text-center text-2xl tracking-[0.6em] font-mono-pin text-[#0F2C59] focus:outline-none focus:ring-2 focus:ring-[#D97706] focus:border-transparent"
      />
      <button
        type="button"
        onClick={() => setShow((s) => !s)}
        className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-[#0F2C59]"
        data-testid={`${testId}-toggle`}
        aria-label="Tampilkan PIN"
      >
        {show ? <EyeOff className="h-5 w-5" /> : <Eye className="h-5 w-5" />}
      </button>
    </div>
  );
};
