import { useNavigate } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { AppHeader, yearLabel } from "@/components/AppHeader";
import { ReportPanel } from "@/components/report/ReportPanel";
import { LegerPanel } from "@/components/report/LegerPanel";
import { useApp } from "@/context/AppContext";

export default function HomeroomPage() {
  const { profile, year } = useApp();
  const nav = useNavigate();
  const cls = profile.assignment?.is_homeroom ? profile.assignment.homeroom_class : null;

  return (
    <div className="min-h-screen">
      <AppHeader />
      <main className="max-w-7xl mx-auto px-4 sm:px-8 py-10 space-y-8">
        <div>
          <Button variant="ghost" className="-ml-3 text-[#64748B]" onClick={() => nav("/guru")} data-testid="homeroom-back-btn"><ArrowLeft className="h-4 w-4 mr-1" />Kembali</Button>
          <p className="text-xs uppercase tracking-[0.25em] text-[#D97706] font-semibold mt-2">{cls ? `Wali Kelas ${cls} · ` : ""}TA {yearLabel(year)}</p>
          <h1 className="font-heading text-4xl sm:text-5xl font-extrabold tracking-tight text-[#0F2C59] mt-1">Raport & Leger</h1>
        </div>
        {!cls ? (
          <p className="text-[#64748B]" data-testid="homeroom-not-allowed">Fitur ini hanya untuk wali kelas.</p>
        ) : (
          <Tabs defaultValue="report">
            <TabsList className="bg-white border border-[#E2E8F0]">
              <TabsTrigger value="report" data-testid="homeroom-tab-report">Raport</TabsTrigger>
              <TabsTrigger value="leger" data-testid="homeroom-tab-leger">Leger Nilai</TabsTrigger>
            </TabsList>
            <TabsContent value="report" className="mt-6"><ReportPanel fixedClass={cls} /></TabsContent>
            <TabsContent value="leger" className="mt-6"><LegerPanel fixedClass={cls} /></TabsContent>
          </Tabs>
        )}
      </main>
    </div>
  );
}
