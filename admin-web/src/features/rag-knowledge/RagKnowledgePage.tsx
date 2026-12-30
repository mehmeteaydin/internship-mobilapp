import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Archive, Eye, MessageSquare, Plus, RefreshCw, Send } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Label, Select, Textarea } from "@/components/ui/input";
import { Alert, Dialog, Switch, Table } from "@/components/ui/primitives";
import { recordStatusLabel } from "@/lib/labels";
import { adminApi } from "@/lib/api/client";
import type { AssistantAskResponse, RagSourceRecord } from "@/lib/api/types";
import { formatApiError } from "../auth/AuthContext";

export function RagKnowledgePage() {
  const qc = useQueryClient();
  const [includeArchived, setIncludeArchived] = useState(false);
  const [detailSource, setDetailSource] = useState<RagSourceRecord | null>(null);
  const [archiveTarget, setArchiveTarget] = useState<{ id: string; source_title: string } | null>(
    null
  );
  const sourcesQuery = useQuery({
    queryKey: ["rag-sources", includeArchived],
    queryFn: () => adminApi.listRagSources(includeArchived),
  });
  const jobsQuery = useQuery({
    queryKey: ["rag-jobs"],
    queryFn: () => adminApi.listRagJobs(),
    refetchInterval: (query) => {
      const jobs = query.state.data ?? [];
      return jobs.some((j) => j.status === "QUEUED" || j.status === "RUNNING") ? 2500 : false;
    },
  });

  const [sourceTitle, setSourceTitle] = useState("");
  const [sourceUrl, setSourceUrl] = useState("https://ym.erciyes.edu.tr/tr/duyuru");
  const [sourceType, setSourceType] = useState<"DIRECTIVE" | "COMMITTEE_RULE" | "FAQ">("COMMITTEE_RULE");
  const [priority, setPriority] = useState<1 | 2 | 3>(2);
  const [sourceVersion, setSourceVersion] = useState("2026.3");
  const [rawContent, setRawContent] = useState("");

  const [question, setQuestion] = useState("Cumartesi günleri staj iş günü sayılır mı?");
  const [askResult, setAskResult] = useState<AssistantAskResponse | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const createSourceMutation = useMutation({
    mutationFn: () =>
      adminApi.createRagSource({
        source_title: sourceTitle,
        source_url: sourceUrl,
        source_type: sourceType,
        priority,
        published_at: new Date().toISOString(),
        source_version: sourceVersion,
        raw_content: rawContent,
      }),
    onSuccess: async () => {
      setSourceTitle("");
      setRawContent("");
      setMsg("Yeni resmî RAG kaynağı eklendi. Değişikliklerin yansıması için Reindex başlatın.");
      await qc.invalidateQueries({ queryKey: ["rag-sources"] });
    },
    onError: (e) => setErr(formatApiError(e)),
  });

  const archiveSourceMutation = useMutation({
    mutationFn: (src: { id: string; source_title: string }) => adminApi.archiveRagSource(src.id),
    onSuccess: async (_, src) => {
      setMsg(`${src.source_title} arşivlendi.`);
      setArchiveTarget(null);
      await qc.invalidateQueries({ queryKey: ["rag-sources"] });
    },
    onError: (e) => setErr(formatApiError(e)),
  });

  const handleOpenDetail = async (id: string) => {
    setErr(null);
    try {
      const detail = await adminApi.getRagSourceDetail(id);
      setDetailSource(detail);
    } catch (e) {
      setErr(formatApiError(e));
    }
  };

  const reindexMutation = useMutation({
    mutationFn: () => adminApi.enqueueRagReindex(),
    onSuccess: async (job) => {
      setMsg(`Yeniden indeksleme işi kuyruğa alındı: ${job.id}`);
      await qc.invalidateQueries({ queryKey: ["rag-jobs"] });
    },
    onError: (e) => setErr(formatApiError(e)),
  });

  const syncMutation = useMutation({
    mutationFn: (preset: "staj_sss" | "staj_ilkeleri") => adminApi.syncRagSourceUrl(preset),
    onSuccess: async (res, preset) => {
      const label = preset === "staj_sss" ? "Erciyes Staj SSS" : "Erciyes Staj İlkeleri";
      setMsg(
        res.changed
          ? `${label} güncellendi (${res.parsed_items} başlık). Reindex kuyruğa alındı.`
          : `${label} kontrol edildi (${res.parsed_items} başlık); içerik zaten güncel.`
      );
      await Promise.all([
        qc.invalidateQueries({ queryKey: ["rag-sources"] }),
        qc.invalidateQueries({ queryKey: ["rag-jobs"] }),
      ]);
    },
    onError: (e) => setErr(formatApiError(e)),
  });

  const askMutation = useMutation({
    mutationFn: (q: string) => adminApi.askAssistant(q),
    onSuccess: (res) => setAskResult(res),
    onError: (e) => setErr(formatApiError(e)),
  });

  const handleCreateSource = () => {
    setErr(null);
    setMsg(null);
    if (!sourceTitle.trim() || rawContent.trim().length < 10) {
      setErr("Kaynak başlığı ve en az 10 karakter içerik zorunludur.");
      return;
    }
    createSourceMutation.mutate();
  };

  const handleTriggerReindex = () => {
    setErr(null);
    setMsg(null);
    reindexMutation.mutate();
  };

  const handleOfficialSync = (preset: "staj_sss" | "staj_ilkeleri") => {
    setErr(null);
    setMsg(null);
    syncMutation.mutate(preset);
  };

  const handleAsk = () => {
    setErr(null);
    askMutation.mutate(question);
  };

  return (
    <div className="space-y-6">
      {msg && <Alert variant="success">{msg}</Alert>}
      {err && <Alert variant="danger">{err}</Alert>}

      <Card>
        <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-2">
          <div>
            <CardTitle>Resmî Bilgi Tabanı Kaynakları</CardTitle>
            <CardDescription>
              Öncelik sırası: 1 = Yönerge, 2 = Komisyon Esasları / Erciyes İlkeleri, 3 = Erciyes Staj SSS.
            </CardDescription>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <Button
              variant="outline"
              disabled={syncMutation.isPending}
              onClick={() => handleOfficialSync("staj_sss")}
            >
              <RefreshCw className="h-4 w-4" /> Erciyes Staj SSS Senkronize Et
            </Button>
            <Button
              variant="outline"
              disabled={syncMutation.isPending}
              onClick={() => handleOfficialSync("staj_ilkeleri")}
            >
              <RefreshCw className="h-4 w-4" /> Staj İlkeleri Senkronize Et
            </Button>
            <Button disabled={reindexMutation.isPending} onClick={handleTriggerReindex}>
              <RefreshCw className="h-4 w-4" />
              {reindexMutation.isPending ? "Başlatılıyor..." : "Yeniden İndekslemeyi Başlat"}
            </Button>
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid gap-3 rounded-lg border bg-slate-50 p-4 md:grid-cols-3">
            <div>
              <Label>Kaynak Başlığı</Label>
              <Input
                placeholder="Örn: 2026 Yaz Stajı Komisyon Duyurusu"
                value={sourceTitle}
                onChange={(e) => setSourceTitle(e.target.value)}
              />
            </div>
            <div>
              <Label>Resmî URL</Label>
              <Input value={sourceUrl} onChange={(e) => setSourceUrl(e.target.value)} />
            </div>
            <div className="grid grid-cols-3 gap-2">
              <div>
                <Label>Tür</Label>
                <Select
                  value={sourceType}
                  onChange={(e) => setSourceType(e.target.value as typeof sourceType)}
                >
                  <option value="DIRECTIVE">Yönerge</option>
                  <option value="COMMITTEE_RULE">Komisyon</option>
                  <option value="FAQ">SSS</option>
                </Select>
              </div>
              <div>
                <Label>Öncelik</Label>
                <Select
                  value={priority}
                  onChange={(e) => setPriority(Number(e.target.value) as 1 | 2 | 3)}
                >
                  <option value={1}>1</option>
                  <option value={2}>2</option>
                  <option value={3}>3</option>
                </Select>
              </div>
              <div>
                <Label>Sürüm</Label>
                <Input value={sourceVersion} onChange={(e) => setSourceVersion(e.target.value)} />
              </div>
            </div>
            <div className="md:col-span-3">
              <Label>Madde / Karar Metni (Markdown)</Label>
              <Textarea
                placeholder="## Madde 1 — Başlık&#10;İçerik metni..."
                value={rawContent}
                onChange={(e) => setRawContent(e.target.value)}
              />
            </div>
            <div className="md:col-span-3 flex justify-end">
              <Button disabled={createSourceMutation.isPending} onClick={handleCreateSource}>
                <Plus className="h-4 w-4" />
                {createSourceMutation.isPending ? "Ekleniyor..." : "Kaynak Ekle"}
              </Button>
            </div>
          </div>

          <div className="flex items-center justify-end gap-2">
            <Switch checked={includeArchived} onCheckedChange={setIncludeArchived} />
            <Label>Arşivlenenleri Göster</Label>
          </div>

          <Table>
            <thead>
              <tr className="border-b text-left text-xs text-slate-500">
                <th className="py-2 pr-3">Öncelik</th>
                <th className="py-2 pr-3">Kaynak Adı & URL</th>
                <th className="py-2 pr-3">Sürüm</th>
                <th className="py-2 pr-3">Durum</th>
                <th className="py-2 text-right">İşlemler</th>
              </tr>
            </thead>
            <tbody>
              {(sourcesQuery.data ?? []).map((src) => (
                <tr key={src.id} className="border-b last:border-none">
                  <td className="py-2.5 pr-3">
                    <Badge variant={src.priority === 1 ? "default" : src.priority === 2 ? "info" : "outline"}>
                      Öncelik {src.priority}
                    </Badge>
                  </td>
                  <td className="py-2.5 pr-3">
                    <div className="font-medium">{src.source_title}</div>
                    <div className="text-xs text-blue-600">{src.source_url}</div>
                  </td>
                  <td className="py-2.5 pr-3 font-mono text-xs">{src.source_version}</td>
                  <td className="py-2.5 pr-3">
                    <Badge variant={src.status === "ACTIVE" ? "success" : "outline"}>{recordStatusLabel(src.status)}</Badge>
                  </td>
                  <td className="flex justify-end gap-1 py-2.5">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => void handleOpenDetail(src.id)}
                      title="İçeriği Gör"
                    >
                      <Eye className="h-3.5 w-3.5" /> Detay
                    </Button>
                    {src.status === "ACTIVE" && (
                      <Button
                        variant="ghost"
                        size="sm"
                        aria-label={`${src.source_title} kaynağını arşivle`}
                        disabled={archiveSourceMutation.isPending}
                        onClick={() =>
                          setArchiveTarget({
                            id: src.id,
                            source_title: src.source_title,
                          })
                        }
                        title="Kaynağı Arşivle"
                      >
                        <Archive className="h-4 w-4 text-red-600" />
                      </Button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </Table>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Yeniden İndeksleme İş Geçmişi</CardTitle>
          <CardDescription>
            Arka plan indeksleme işlemlerinin durumunu ve ilerlemesini canlı izleyin.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Table>
            <thead>
              <tr className="border-b text-left text-xs text-slate-500">
                <th className="py-2 pr-3">Job ID</th>
                <th className="py-2 pr-3">Durum</th>
                <th className="py-2 pr-3">İlerleme</th>
                <th className="py-2 pr-3">Worker & Deneme</th>
                <th className="py-2 pr-3">Sonuç / Hata Özeti</th>
              </tr>
            </thead>
            <tbody>
              {(jobsQuery.data ?? []).map((job) => (
                <tr key={job.id} className="border-b last:border-none">
                  <td className="py-2 pr-3 font-mono text-xs">{job.id}</td>
                  <td className="py-2 pr-3">
                    <Badge
                      variant={
                        job.status === "SUCCEEDED"
                          ? "success"
                          : job.status === "FAILED"
                            ? "danger"
                            : "warning"
                      }
                    >
                      {recordStatusLabel(job.status)}
                    </Badge>
                  </td>
                  <td className="py-2 pr-3 text-xs">
                    {job.processed_items} / {job.total_items} kaynak
                  </td>
                  <td className="py-2 pr-3 text-xs text-slate-600">
                    {job.worker_id ?? "-"} (deneme: {job.attempt_count})
                  </td>
                  <td className="py-2 pr-3 text-xs">
                    {job.error_summary
                      ? job.error_summary
                      : job.result_summary
                        ? JSON.stringify(job.result_summary)
                        : "İşleniyor..."}
                  </td>
                </tr>
              ))}
            </tbody>
          </Table>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <MessageSquare className="h-4 w-4" /> Asistan Test Konsolu
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex gap-2">
            <Input
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Örn: Cumartesi günleri staj iş günü sayılır mı?"
            />
            <Button disabled={askMutation.isPending} onClick={handleAsk}>
              <Send className="h-4 w-4" /> {askMutation.isPending ? "Sorgulanıyor..." : "Test Et"}
            </Button>
          </div>
          {askResult && (
            <div className="space-y-2 rounded-lg border bg-slate-50 p-4 text-sm">
              <div className="flex flex-wrap items-center gap-2">
                <Badge variant={askResult.conflict_detected ? "warning" : "info"}>{recordStatusLabel(askResult.status)}</Badge>
                {askResult.match_score != null && (
                  <Badge variant="outline">Skor: {(askResult.match_score * 100).toFixed(0)}%</Badge>
                )}
                {askResult.pii_masked && <Badge variant="warning">PII Maskelendi</Badge>}
                {askResult.redirect_target && (
                  <Badge variant="outline">Yönlendirme: {askResult.redirect_target}</Badge>
                )}
              </div>
              {askResult.matched_question && (
                <div className="rounded border border-blue-200 bg-blue-50 px-3 py-1.5 text-xs text-blue-900">
                  <strong>Eşleşen Resmî SSS Sorusu:</strong> {askResult.matched_question}
                </div>
              )}
              <p className="whitespace-pre-line text-slate-800">{askResult.answer}</p>
              {askResult.citations.length > 0 && (
                <div className="space-y-1 pt-2">
                  <div className="text-xs font-semibold text-slate-500">Kaynak Atıfları:</div>
                  {askResult.citations.map((c, idx) => (
                    <div key={idx} className="rounded border bg-white px-3 py-1.5 text-xs">
                      <strong>{c.source_title}</strong> — {c.article_no} (Öncelik {c.priority}) |{" "}
                      <a href={c.source_url} target="_blank" rel="noreferrer" className="text-blue-600 underline">
                        {c.source_url}
                      </a>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </CardContent>
      </Card>

      <Dialog
        open={Boolean(detailSource)}
        onClose={() => setDetailSource(null)}
        title={detailSource?.source_title ?? "Kaynak Detayı"}
      >
        {detailSource && (
          <div className="space-y-3 text-sm">
            <div className="flex flex-wrap gap-2">
              <Badge variant="info">{detailSource.source_type}</Badge>
              <Badge variant="outline">Öncelik {detailSource.priority}</Badge>
              <Badge variant="outline">Sürüm {detailSource.source_version}</Badge>
              <Badge variant={detailSource.status === "ACTIVE" ? "success" : "outline"}>
                {recordStatusLabel(detailSource.status)}
              </Badge>
            </div>
            <div className="text-xs text-blue-600">{detailSource.source_url}</div>
            <div className="font-mono text-[11px] text-slate-500">
              SHA-256: {detailSource.content_hash}
            </div>
            <pre className="max-h-96 overflow-auto whitespace-pre-wrap rounded-md border bg-slate-50 p-3 text-xs text-slate-800">
              {detailSource.raw_content || "İçerik özeti mevcut değil (mock modunda ham Markdown backend'den gelir)."}
            </pre>
            <div className="flex justify-end">
              <Button variant="outline" onClick={() => setDetailSource(null)}>
                Kapat
              </Button>
            </div>
          </div>
        )}
      </Dialog>

      <Dialog
        open={Boolean(archiveTarget)}
        onClose={() => setArchiveTarget(null)}
        title="RAG Kaynağını Arşivle"
      >
        <div className="space-y-4">
          <Alert variant="warning">
            <strong>{archiveTarget?.source_title}</strong> arşivlenecek ve ilişkili parçalar asistan aramasından çıkarılacaktır.
          </Alert>
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setArchiveTarget(null)}>
              İptal
            </Button>
            <Button
              variant="destructive"
              disabled={archiveSourceMutation.isPending}
              onClick={() => {
                if (!archiveTarget) return;
                setErr(null);
                setMsg(null);
                archiveSourceMutation.mutate(archiveTarget);
              }}
            >
              {archiveSourceMutation.isPending ? "Arşivleniyor..." : "Arşivlemeyi Onayla"}
            </Button>
          </div>
        </div>
      </Dialog>
    </div>
  );
}
