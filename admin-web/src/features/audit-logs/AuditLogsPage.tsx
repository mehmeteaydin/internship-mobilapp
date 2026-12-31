import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { RefreshCw } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Label, Select } from "@/components/ui/input";
import { Alert, Table } from "@/components/ui/primitives";
import { adminApi } from "@/lib/api/client";
import type { AuditLogRecord } from "@/lib/api/types";
import { formatApiError } from "../auth/AuthContext";

const PAGE_SIZE = 20;

// Values must equal the action codes written by the backend audit log.
export const ACTION_OPTIONS: ReadonlyArray<{ value: string; label: string }> = [
  { value: "", label: "Tümü" },
  { value: "rule_set.published", label: "Kural Yayınlandı" },
  { value: "rule_set.draft_created", label: "Taslak Oluşturuldu" },
  { value: "rule_set.draft_updated", label: "Taslak Güncellendi" },
  { value: "rule_set.draft_deleted", label: "Taslak Silindi" },
  { value: "rule_set.rolled_back", label: "Eski Sürüme Dönüldü" },
  { value: "academic_period.created", label: "Dönem Eklendi" },
  { value: "academic_period.updated", label: "Dönem Güncellendi" },
  { value: "academic_period.deleted", label: "Dönem Silindi" },
  { value: "calendar_day.created", label: "Tatil Eklendi" },
  { value: "calendar_day.updated", label: "Tatil Güncellendi" },
  { value: "calendar_day.deleted", label: "Tatil Silindi" },
  { value: "course_alias.created", label: "Ders Takma Adı Eklendi" },
  { value: "course_alias.updated", label: "Ders Takma Adı Güncellendi" },
  { value: "course_alias.deleted", label: "Ders Takma Adı Silindi" },
  { value: "template.uploaded", label: "Şablon Yüklendi" },
  { value: "template.activated", label: "Şablon Etkinleştirildi" },
  { value: "template.archived", label: "Şablon Arşivlendi" },
  { value: "rag.source_created", label: "Kaynak Eklendi" },
  { value: "rag.source_archived", label: "Kaynak Arşivlendi" },
  { value: "rag.source_synced_url", label: "Kaynak Eşitlendi" },
  { value: "rag.reindex_enqueued", label: "Yeniden İndeksleme Başlatıldı" },
  { value: "admin.login", label: "Yönetici Girişi" },
  { value: "admin.logout", label: "Yönetici Çıkışı" },
  { value: "admin.refresh_reuse_detected", label: "Şüpheli Oturum Yenileme" },
];

const ENTITY_OPTIONS: ReadonlyArray<{ value: string; label: string }> = [
  { value: "", label: "Tümü" },
  { value: "rule_sets", label: "Kural Sürümleri" },
  { value: "course_aliases", label: "Ders Takma Adları" },
  { value: "academic_periods", label: "Akademik Dönemler" },
  { value: "calendar_days", label: "Tatil Takvimi" },
  { value: "document_templates", label: "Belge Şablonları" },
  { value: "rag_sources", label: "Bilgi Tabanı Kaynakları" },
  { value: "rag_reindex_jobs", label: "İndeksleme İşleri" },
];

const ACTION_LABELS = new Map(ACTION_OPTIONS.filter((o) => o.value).map((o) => [o.value, o.label]));
const ENTITY_LABELS = new Map(ENTITY_OPTIONS.filter((o) => o.value).map((o) => [o.value, o.label]));

function formatTurkishDateTime(iso: string): string {
  const dt = new Date(iso);
  if (Number.isNaN(dt.getTime())) return iso;
  return dt.toLocaleString("tr-TR", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function formatSummary(entry: AuditLogRecord): string {
  const s = entry.payload_summary;
  if (!s) return entry.entity_id;
  const parts: string[] = [];
  if (typeof s.version_tag === "string") parts.push(`Sürüm: ${s.version_tag}`);
  if (typeof s.approved_by === "string") parts.push(`Onay: ${s.approved_by}`);
  if (typeof s.source_title === "string") parts.push(s.source_title);
  if (typeof s.name === "string") parts.push(s.name);
  if (typeof s.course_code === "string") parts.push(`Ders: ${s.course_code}`);
  if (parts.length > 0) return parts.join(" · ");
  const fallback = Object.entries(s)
    .slice(0, 3)
    .map(([k, v]) => `${k}: ${String(v)}`)
    .join(" · ");
  return fallback || entry.entity_id;
}

export function AuditLogsPage() {
  const [action, setAction] = useState("");
  const [entityType, setEntityType] = useState("");
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");
  const [page, setPage] = useState(0);

  const query = useQuery({
    queryKey: ["audit-logs", action, entityType, fromDate, toDate, page],
    queryFn: () =>
      adminApi.listAuditLogs({
        ...(action ? { action } : {}),
        ...(entityType ? { entity_type: entityType } : {}),
        ...(fromDate ? { from_date: fromDate } : {}),
        ...(toDate ? { to_date: toDate } : {}),
        limit: PAGE_SIZE,
        offset: page * PAGE_SIZE,
      }),
  });

  const items = query.data?.items ?? [];
  const total = query.data?.total ?? null;
  const hasPrev = page > 0;
  const hasNext = total !== null ? (page + 1) * PAGE_SIZE < total : items.length === PAGE_SIZE;

  const handleClearFilters = () => {
    setAction("");
    setEntityType("");
    setFromDate("");
    setToDate("");
    setPage(0);
  };

  return (
    <div className="space-y-6">
      {query.isError && (
        <Alert variant="danger">Denetim kayıtları yüklenemedi: {formatApiError(query.error)}</Alert>
      )}

      <Card>
        <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-2">
          <div>
            <CardTitle>Denetim Kayıtları</CardTitle>
            <CardDescription>
              Yayınlanan kural sürümleri, onay referansları ve yönetim işlemlerinin tarihçesini inceleyin.
            </CardDescription>
          </div>
          <Button
            variant="outline"
            size="sm"
            disabled={query.isFetching}
            onClick={() => void query.refetch()}
          >
            <RefreshCw className="h-4 w-4" /> Yenile
          </Button>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid gap-3 rounded-lg border bg-slate-50 p-3 md:grid-cols-5">
            <div>
              <Label htmlFor="audit-action-filter">İşlem Türü</Label>
              <Select
                id="audit-action-filter"
                value={action}
                onChange={(e) => {
                  setAction(e.target.value);
                  setPage(0);
                }}
              >
                {ACTION_OPTIONS.map((opt) => (
                  <option key={opt.value || "all"} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </Select>
            </div>
            <div>
              <Label htmlFor="audit-entity-filter">Alan</Label>
              <Select
                id="audit-entity-filter"
                value={entityType}
                onChange={(e) => {
                  setEntityType(e.target.value);
                  setPage(0);
                }}
              >
                {ENTITY_OPTIONS.map((opt) => (
                  <option key={opt.value || "all"} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </Select>
            </div>
            <div>
              <Label htmlFor="audit-from-date">Başlangıç Tarihi</Label>
              <Input
                id="audit-from-date"
                type="date"
                value={fromDate}
                onChange={(e) => {
                  setFromDate(e.target.value);
                  setPage(0);
                }}
              />
            </div>
            <div>
              <Label htmlFor="audit-to-date">Bitiş Tarihi</Label>
              <Input
                id="audit-to-date"
                type="date"
                value={toDate}
                onChange={(e) => {
                  setToDate(e.target.value);
                  setPage(0);
                }}
              />
            </div>
            <div className="flex items-end">
              <Button variant="outline" className="w-full" onClick={handleClearFilters}>
                Filtreleri Temizle
              </Button>
            </div>
          </div>

          <Table>
            <thead>
              <tr className="border-b text-left text-xs text-slate-500">
                <th className="py-2 pr-3">Tarih / Saat</th>
                <th className="py-2 pr-3">Yönetici</th>
                <th className="py-2 pr-3">İşlem</th>
                <th className="py-2 pr-3">Alan</th>
                <th className="py-2">Özet</th>
              </tr>
            </thead>
            <tbody>
              {query.isLoading ? (
                <tr>
                  <td colSpan={5} className="py-6 text-center text-sm text-slate-500">
                    Kayıtlar yükleniyor...
                  </td>
                </tr>
              ) : items.length === 0 ? (
                <tr>
                  <td colSpan={5} className="py-6 text-center text-sm text-slate-400">
                    Seçilen ölçütlere uygun denetim kaydı bulunamadı.
                  </td>
                </tr>
              ) : (
                items.map((entry) => (
                  <tr key={entry.id} className="border-b last:border-none">
                    <td className="whitespace-nowrap py-2.5 pr-3 text-xs text-slate-600">
                      {formatTurkishDateTime(entry.created_at)}
                    </td>
                    <td className="py-2.5 pr-3 text-xs font-medium text-slate-800">
                      {entry.admin_id}
                    </td>
                    <td className="py-2.5 pr-3">
                      <Badge variant={entry.action.includes("published") ? "success" : "info"}>
                        {ACTION_LABELS.get(entry.action) ?? entry.action}
                      </Badge>
                    </td>
                    <td className="py-2.5 pr-3 text-xs text-slate-600">
                      {ENTITY_LABELS.get(entry.entity_type) ?? entry.entity_type}
                    </td>
                    <td className="py-2.5 text-xs text-slate-700">{formatSummary(entry)}</td>
                  </tr>
                ))
              )}
            </tbody>
          </Table>

          <div className="flex flex-wrap items-center justify-between gap-2 pt-2 text-xs text-slate-600">
            <span>
              {total !== null ? `Toplam ${total} kayıt` : `Sayfa ${page + 1}`}
            </span>
            <div className="flex items-center gap-2">
              <Button
                variant="outline"
                size="sm"
                disabled={!hasPrev || query.isFetching}
                onClick={() => setPage((p) => Math.max(0, p - 1))}
              >
                Önceki
              </Button>
              <Button
                variant="outline"
                size="sm"
                disabled={!hasNext || query.isFetching}
                onClick={() => setPage((p) => p + 1)}
              >
                Sonraki
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
