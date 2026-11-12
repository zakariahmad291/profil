import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { AppHeader, yearLabel } from "@/components/AppHeader";
import { TeachersTable } from "@/components/admin/TeachersTable";
import { MasterList } from "@/components/admin/MasterList";
import { StudentsPanel } from "@/components/admin/StudentsPanel";
import { AdminRecap } from "@/components/admin/AdminRecap";
import { ReportPanel } from "@/components/report/ReportPanel";
import { LegerPanel } from "@/components/report/LegerPanel";
import { ReportSettings } from "@/components/report/ReportSettings";
import { useApp } from "@/context/AppContext";

export default function AdminPage() {
  const { year } = useApp();
  return (
    <div className="min-h-screen">
      <AppHeader />
      <main className="max-w-7xl mx-auto px-4 sm:px-8 py-12">
        <p className="text-xs uppercase tracking-[0.25em] text-[#D97706] font-semibold">Panel Administrator · TA {yearLabel(year)}</p>
        <h1 className="font-heading text-4xl sm:text-5xl font-extrabold tracking-tight text-[#0F2C59] mt-2">Manajemen Data</h1>
        <Tabs defaultValue="teachers" className="mt-10">
          <TabsList className="bg-white border border-[#E2E8F0] h-auto flex-wrap justify-start">
            <TabsTrigger value="teachers" data-testid="tab-teachers">Data Guru</TabsTrigger>
            <TabsTrigger value="students" data-testid="tab-students">Data Murid</TabsTrigger>
            <TabsTrigger value="recap" data-testid="tab-recap">Rekap Nilai</TabsTrigger>
            <TabsTrigger value="report" data-testid="tab-report">Raport</TabsTrigger>
            <TabsTrigger value="leger" data-testid="tab-leger">Leger</TabsTrigger>
            <TabsTrigger value="report-settings" data-testid="tab-report-settings">Pengaturan Raport</TabsTrigger>
            <TabsTrigger value="classes" data-testid="tab-classes">Kelas</TabsTrigger>
            <TabsTrigger value="subjects" data-testid="tab-subjects">Mata Pelajaran</TabsTrigger>
          </TabsList>
          <TabsContent value="teachers" className="mt-6"><TeachersTable year={year} /></TabsContent>
          <TabsContent value="students" className="mt-6"><StudentsPanel year={year} /></TabsContent>
          <TabsContent value="recap" className="mt-6"><AdminRecap /></TabsContent>
          <TabsContent value="report" className="mt-6"><ReportPanel /></TabsContent>
          <TabsContent value="leger" className="mt-6"><LegerPanel /></TabsContent>
          <TabsContent value="report-settings" className="mt-6"><ReportSettings /></TabsContent>
          <TabsContent value="classes" className="mt-6"><MasterList kind="classes" title="Daftar Kelas" /></TabsContent>
          <TabsContent value="subjects" className="mt-6"><MasterList kind="subjects" title="Daftar Mata Pelajaran" /></TabsContent>
        </Tabs>
      </main>
    </div>
  );
}
