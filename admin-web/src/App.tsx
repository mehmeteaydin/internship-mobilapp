import { lazy, Suspense, useState } from "react";
import {
  QueryClient,
  QueryClientProvider,
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";
import {
  BrowserRouter,
  Link,
  Navigate,
  NavLink,
  Route,
  Routes,
} from "react-router-dom";
import {
  BookOpen,
  Calendar,
  ClipboardList,
  FileText,
  GitBranch,
  History,
  LogOut,
  Sliders,
  Tag,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Alert } from "@/components/ui/primitives";
import { AuthProvider, formatApiError, useAuth } from "@/features/auth/AuthContext";
import { LoginPage } from "@/features/auth/LoginPage";
import { RuleMatrixPage } from "@/features/rule-matrix/RuleMatrixPage";
import type { RuleConfigV31 } from "@/features/rule-matrix/schema";
import { computeNextDraftVersionTag } from "@/features/version-history/versionTag";
import { adminApi } from "@/lib/api/client";

const LazyAuditLogsPage = lazy(() =>
  import("@/features/audit-logs/AuditLogsPage").then((m) => ({
    default: m.AuditLogsPage,
  }))
);

const LazyFlowchartViewerPage = lazy(() =>
  import("@/features/flowchart-viewer/FlowchartViewerPage").then((m) => ({
    default: m.FlowchartViewerPage,
  }))
);
const LazyVersionHistoryPage = lazy(() =>
  import("@/features/version-history/VersionHistoryPage").then((m) => ({
    default: m.VersionHistoryPage,
  }))
);
const LazyAcademicCalendarPage = lazy(() =>
  import("@/features/academic-calendar/AcademicCalendarPage").then((m) => ({
    default: m.AcademicCalendarPage,
  }))
);
const LazyCourseAliasesPage = lazy(() =>
  import("@/features/course-aliases/CourseAliasesPage").then((m) => ({
    default: m.CourseAliasesPage,
  }))
);
const LazyTemplatesPage = lazy(() =>
  import("@/features/templates/TemplatesPage").then((m) => ({
    default: m.TemplatesPage,
  }))
);
const LazyRagKnowledgePage = lazy(() =>
  import("@/features/rag-knowledge/RagKnowledgePage").then((m) => ({
    default: m.RagKnowledgePage,
  }))
);

const NAV_ITEMS: Array<{ to: string; label: string; icon: typeof Sliders }> = [
  { to: "/matrix", label: "Kural Matrisi", icon: Sliders },
  { to: "/flowchart", label: "Akış Diyagramı", icon: GitBranch },
  { to: "/versions", label: "Simülasyon & Sürümler", icon: History },
  { to: "/calendar", label: "Takvim & Tatiller", icon: Calendar },
  { to: "/aliases", label: "İSG Takma Adları", icon: Tag },
  { to: "/templates", label: "Şablonlar", icon: FileText },
  { to: "/rag", label: "Bilgi Tabanı", icon: BookOpen },
  { to: "/audit", label: "Denetim Kayıtları", icon: ClipboardList },
];

function RuleSetsGuard({
  loading,
  error,
  onRetry,
  children,
}: {
  loading: boolean;
  error: unknown;
  onRetry: () => void;
  children: React.ReactNode;
}) {
  if (loading) {
    return (
      <div className="rounded-lg border bg-white p-8 text-center text-sm text-slate-500">
        Kural sürümleri yükleniyor...
      </div>
    );
  }
  if (error) {
    return (
      <Alert variant="danger" className="mb-4 flex items-center justify-between gap-4">
        <span>Kural sürümleri alınamadı: {formatApiError(error)}</span>
        <Button variant="outline" size="sm" onClick={onRetry}>
          Tekrar Dene
        </Button>
      </Alert>
    );
  }
  return <>{children}</>;
}

function AdminShell() {
  const { admin, loading, connectionError, retryConnection, logout } = useAuth();
  const qc = useQueryClient();
  const [saveMessage, setSaveMessage] = useState<string | null>(null);
  const [globalError, setGlobalError] = useState<string | null>(null);

  const ruleSetsQuery = useQuery({
    queryKey: ["rule-sets"],
    queryFn: () => adminApi.listRuleSets(),
    enabled: Boolean(admin),
  });

  const saveDraftMutation = useMutation({
    mutationFn: ({ id, config, lockVersion }: { id: string; config: RuleConfigV31; lockVersion: number }) =>
      adminApi.updateRuleDraft(id, { config_json: config, lock_version: lockVersion }),
    onSuccess: async (updated) => {
      setSaveMessage(`Taslak kaydedildi (${updated.version_tag}).`);
      await qc.invalidateQueries({ queryKey: ["rule-sets"] });
    },
    onError: (err) => setGlobalError(formatApiError(err)),
  });

  const createDraftMutation = useMutation({
    mutationFn: ({ sourceId, versionTag }: { sourceId: string; versionTag: string }) =>
      adminApi.createDraftFrom(sourceId, versionTag),
    onSuccess: async (created) => {
      setSaveMessage(`Yeni taslak oluşturuldu (${created.version_tag}).`);
      await qc.invalidateQueries({ queryKey: ["rule-sets"] });
    },
    onError: async (err) => {
      setGlobalError(formatApiError(err));
      // Another commission member may have created the draft already: show it instead of a dead end.
      await qc.invalidateQueries({ queryKey: ["rule-sets"] });
    },
  });

  const deleteDraftMutation = useMutation({
    mutationFn: (id: string) => adminApi.deleteRuleDraft(id),
    onSuccess: async () => {
      setSaveMessage("Taslak sürüm silindi.");
      await qc.invalidateQueries({ queryKey: ["rule-sets"] });
    },
    onError: (err) => setGlobalError(formatApiError(err)),
  });

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center text-sm text-slate-500">
        Oturum doğrulanıyor...
      </div>
    );
  }

  if (!admin && connectionError) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 p-4">
        <div className="w-full max-w-md space-y-4 rounded-xl border border-slate-200 bg-white p-6 text-center shadow-sm">
          <h2 className="text-lg font-semibold text-slate-900">Sunucuya ulaşılamıyor</h2>
          <p className="text-sm text-slate-600">{connectionError}</p>
          <Button onClick={() => void retryConnection()}>Tekrar Dene</Button>
        </div>
      </div>
    );
  }

  if (!admin) {
    return <LoginPage />;
  }

  const ruleSets = ruleSetsQuery.data ?? [];
  const activeDraft = ruleSets.find((r) => r.status === "DRAFT") ?? null;
  const activePublished = ruleSets.find((r) => r.status === "PUBLISHED") ?? ruleSets[0] ?? null;
  const previewConfig = (activeDraft ?? activePublished)?.config_json;
  const ruleMutationPending =
    saveDraftMutation.isPending || createDraftMutation.isPending || deleteDraftMutation.isPending;

  const handleSaveDraft = async (config: RuleConfigV31) => {
    if (!activeDraft) return;
    setGlobalError(null);
    setSaveMessage(null);
    try {
      await saveDraftMutation.mutateAsync({
        id: activeDraft.id,
        config,
        lockVersion: activeDraft.lock_version,
      });
    } catch {
      // handled in onError
    }
  };

  const handleCreateDraft = async () => {
    if (!activePublished) return;
    setGlobalError(null);
    setSaveMessage(null);
    try {
      await createDraftMutation.mutateAsync({
        sourceId: activePublished.id,
        versionTag: computeNextDraftVersionTag(ruleSets),
      });
    } catch {
      // handled in onError
    }
  };

  const handleDeleteDraft = async (id: string) => {
    setGlobalError(null);
    setSaveMessage(null);
    try {
      await deleteDraftMutation.mutateAsync(id);
    } catch {
      // handled in onError
    }
  };

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3">
          <div className="flex items-center gap-3">
            <span className="text-lg font-bold text-slate-900">Staj Yardımcısı Admin</span>
            <Badge variant="info">v3.1</Badge>
            {activePublished && <Badge variant="success">Aktif: {activePublished.version_tag}</Badge>}
          </div>
          <div className="flex items-center gap-3">
            <span className="text-xs text-slate-600">{admin.email}</span>
            <Button variant="outline" size="sm" onClick={logout}>
              <LogOut className="h-3.5 w-3.5" /> Çıkış
            </Button>
          </div>
        </div>
        <nav className="mx-auto flex max-w-7xl gap-0.5 overflow-x-auto px-4 pb-2 [scrollbar-width:none]">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  `inline-flex items-center gap-1.5 whitespace-nowrap rounded-md px-2 py-1.5 text-xs font-medium transition-colors ${
                    isActive
                      ? "bg-blue-600 text-white"
                      : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                  }`
                }
              >
                <Icon className="h-3.5 w-3.5" />
                {item.label}
              </NavLink>
            );
          })}
        </nav>
      </header>

      <main className="mx-auto max-w-7xl p-4 sm:p-6">
        {connectionError && (
          <Alert variant="warning" className="mb-4 flex items-center justify-between gap-4">
            <span>Sunucuya ulaşılamıyor, oturumunuz korunuyor. ({connectionError})</span>
            <Button
              variant="outline"
              size="sm"
              onClick={() => {
                void retryConnection();
                void qc.invalidateQueries();
              }}
            >
              Tekrar Dene
            </Button>
          </Alert>
        )}
        {globalError && <Alert variant="danger" className="mb-4">{globalError}</Alert>}

        <Routes>
          <Route path="/" element={<Navigate to="/matrix" replace />} />
          <Route
            path="/matrix"
            element={
              <RuleSetsGuard
                loading={ruleSetsQuery.isLoading}
                error={ruleSetsQuery.isError ? ruleSetsQuery.error : null}
                onRetry={() => void ruleSetsQuery.refetch()}
              >
                <RuleMatrixPage
                  activeDraft={activeDraft}
                  onSaveDraft={handleSaveDraft}
                  onCreateDraft={handleCreateDraft}
                  onDeleteDraft={handleDeleteDraft}
                  saving={ruleMutationPending}
                  saveMessage={saveMessage}
                />
              </RuleSetsGuard>
            }
          />
          <Route
            path="/flowchart"
            element={
              <RuleSetsGuard
                loading={ruleSetsQuery.isLoading}
                error={ruleSetsQuery.isError ? ruleSetsQuery.error : null}
                onRetry={() => void ruleSetsQuery.refetch()}
              >
                {previewConfig ? (
                  <Suspense
                    fallback={
                      <div className="rounded-lg border bg-white p-8 text-center text-sm text-slate-500">
                        Akış diyagramı yükleniyor...
                      </div>
                    }
                  >
                    <LazyFlowchartViewerPage config={previewConfig} />
                  </Suspense>
                ) : null}
              </RuleSetsGuard>
            }
          />
          <Route
            path="/versions"
            element={
              <RuleSetsGuard
                loading={ruleSetsQuery.isLoading}
                error={ruleSetsQuery.isError ? ruleSetsQuery.error : null}
                onRetry={() => void ruleSetsQuery.refetch()}
              >
                <Suspense
                  fallback={
                    <div className="rounded-lg border bg-white p-8 text-center text-sm text-slate-500">
                      Sayfa yükleniyor...
                    </div>
                  }
                >
                  <LazyVersionHistoryPage
                    ruleSets={ruleSets}
                    onRefresh={async () => {
                      await Promise.all([
                        qc.invalidateQueries({ queryKey: ["rule-sets"] }),
                        qc.invalidateQueries({ queryKey: ["audit-logs"] }),
                      ]);
                    }}
                  />
                </Suspense>
              </RuleSetsGuard>
            }
          />
          <Route
            path="/calendar"
            element={
              <Suspense
                fallback={
                  <div className="rounded-lg border bg-white p-8 text-center text-sm text-slate-500">
                    Sayfa yükleniyor...
                  </div>
                }
              >
                <LazyAcademicCalendarPage />
              </Suspense>
            }
          />
          <Route
            path="/aliases"
            element={
              <Suspense
                fallback={
                  <div className="rounded-lg border bg-white p-8 text-center text-sm text-slate-500">
                    Sayfa yükleniyor...
                  </div>
                }
              >
                <LazyCourseAliasesPage />
              </Suspense>
            }
          />
          <Route
            path="/templates"
            element={
              <Suspense
                fallback={
                  <div className="rounded-lg border bg-white p-8 text-center text-sm text-slate-500">
                    Sayfa yükleniyor...
                  </div>
                }
              >
                <LazyTemplatesPage />
              </Suspense>
            }
          />
          <Route
            path="/rag"
            element={
              <Suspense
                fallback={
                  <div className="rounded-lg border bg-white p-8 text-center text-sm text-slate-500">
                    Sayfa yükleniyor...
                  </div>
                }
              >
                <LazyRagKnowledgePage />
              </Suspense>
            }
          />
          <Route
            path="/audit"
            element={
              <Suspense
                fallback={
                  <div className="rounded-lg border bg-white p-8 text-center text-sm text-slate-500">
                    Sayfa yükleniyor...
                  </div>
                }
              >
                <LazyAuditLogsPage />
              </Suspense>
            }
          />
          <Route
            path="*"
            element={
              <div className="space-y-3 rounded-lg border bg-white p-8 text-center">
                <h2 className="text-lg font-semibold text-slate-900">Sayfa Bulunamadı (404)</h2>
                <p className="text-sm text-slate-500">Aradığınız yönetim paneli sayfası mevcut değil.</p>
                <Link to="/matrix">
                  <Button variant="outline" size="sm">
                    Kural Matrisine Dön
                  </Button>
                </Link>
              </div>
            }
          />
        </Routes>
      </main>
    </div>
  );
}

const queryClient = new QueryClient();

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <AuthProvider>
          <AdminShell />
        </AuthProvider>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
