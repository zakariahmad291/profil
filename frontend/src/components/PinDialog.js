import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Lock } from "lucide-react";
import { toast } from "sonner";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { PinInput } from "@/components/PinInput";
import { useApp } from "@/context/AppContext";
import { errMsg } from "@/lib/api";

export const PinDialog = ({ target, onClose }) => {
  const { enterProfile } = useApp();
  const nav = useNavigate();
  const [pin, setPin] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => { setPin(""); setError(""); }, [target]);

  const submit = async (value = pin) => {
    if (value.length !== 6 || busy) return;
    setBusy(true); setError("");
    try {
      const p = await enterProfile(target.id, value);
      toast.success(`Selamat datang, ${p.name}`);
      nav(p.role === "admin" ? "/admin" : "/guru");
    } catch (e) {
      setError(errMsg(e)); setPin("");
    } finally { setBusy(false); }
  };

  return (
    <Dialog open={!!target} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="sm:max-w-sm bg-white" data-testid="pin-dialog">
        <DialogHeader className="items-center text-center">
          <div className="h-12 w-12 rounded-full bg-[#FEF3C7] text-[#D97706] grid place-items-center mb-2"><Lock className="h-5 w-5" /></div>
          <DialogTitle className="font-heading text-[#0F2C59]">Masukkan PIN</DialogTitle>
          <DialogDescription data-testid="pin-dialog-target">{target?.name}</DialogDescription>
        </DialogHeader>
        <form onSubmit={(e) => { e.preventDefault(); submit(); }} className="space-y-4">
          <PinInput value={pin} onChange={setPin} onComplete={submit} testId="pin-input-field" autoFocus />
          {error && <p className="text-sm text-[#DC2626] text-center" data-testid="pin-error">{error}</p>}
          <Button type="submit" disabled={pin.length !== 6 || busy} className="w-full bg-[#0F2C59] hover:bg-[#163B72]" data-testid="pin-submit-btn">
            {busy ? "Memeriksa..." : "Masuk"}
          </Button>
        </form>
      </DialogContent>
    </Dialog>
  );
};
