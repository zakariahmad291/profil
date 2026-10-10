import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";

export const FormDialog = ({ open, onClose, title, description, children, testId }) => (
  <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
    <DialogContent className="sm:max-w-2xl bg-white max-h-[92vh] overflow-y-auto" data-testid={testId}>
      <DialogHeader>
        <DialogTitle className="font-heading text-2xl text-[#0F2C59]">{title}</DialogTitle>
        {description && <DialogDescription>{description}</DialogDescription>}
      </DialogHeader>
      {children}
    </DialogContent>
  </Dialog>
);
