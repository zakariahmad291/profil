import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { PinInput } from "@/components/PinInput";
import { api, errMsg } from "@/lib/api";

export const ResetPinDialog = ({ teacher, onClose, onDone }) => {
  const [pin, setPin] = useState("");
  const [result, setResult] = useState(null);
  useEffect(() => { setPin(""); setResult(null); }, [teacher]);

  const reset = async (random) => {
    if (!random && !/^\d{6}$/.test(pin)) return toast.error("PIN harus 6 digit angka");
    try {
      const { data } = await api.post(`/admin/teachers/${teacher.id}/reset-pin`, { new_pin: random ? null : pin });
      setResult(data.pin); toast.success("PIN berhasil direset"); onDone();
    } catch (e) { toast.error(errMsg(e)); }
  };

  return (
    <Dialog open={!!teacher} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="sm:max-w-sm bg-white" data-testid="reset-pin-dialog">
        <DialogHeader>
          <DialogTitle className="font-heading text-[#0F2C59]">Reset PIN Guru</DialogTitle>
          <DialogDescription>{teacher?.name}</DialogDescription>
        </DialogHeader>
        {result ? (
          <div className="text-center space-y-4">
            <p className="text-sm text-[#64748B]">PIN baru:</p>
            <div className="font-mono-pin text-4xl font-bold tracking-[0.3em] text-[#0F2C59]" data-testid="reset-pin-result">{result}</div>
            <Button className="w-full bg-[#0F2C59] hover:bg-[#163B72]" onClick={onClose} data-testid="reset-pin-close-btn">Selesai</Button>
          </div>
        ) : (
          <div className="space-y-4">
            <PinInput value={pin} onChange={setPin} testId="reset-pin-input" autoFocus />
            <Button className="w-full bg-[#0F2C59] hover:bg-[#163B72]" onClick={() => reset(false)} data-testid="reset-pin-submit-btn">Simpan PIN Baru</Button>
            <Button variant="outline" className="w-full" onClick={() => reset(true)} data-testid="reset-pin-random-btn">Buat PIN Acak</Button>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
};
