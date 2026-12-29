import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Download, Archive, Upload } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Label } from "@/components/ui/input";
import { Alert, Dialog, Switch, Table } from "@/components/ui/primitives";
import { adminApi } from "@/lib/api/client";
import type { DocumentTemplateRecord } from "@/lib/api/types";
import { formatApiError } from "../auth/AuthContext";

const TEMPLATE_KEY_OPTIONS: ReadonlyArray<{ value: string; label: string }> = [
  { value: "erciyes_mandatory_internship_form", label: "Zorunlu Staj Formu (.docx - Doldurulabilir)" },
  { value: "erciyes_control_form", label: "Staj Başvuru Kontrol Formu (.pdf - Overlay)" },
  { value: "erciyes_abroad_petition", label: "Yurtdışı Staj Dilekçesi (.pdf)" },
  { value: "erciyes_exemption_petition", label: "Staj Muafiyet Dilekçesi (.pdf)" },
  { value: "erciyes_report_writing_guide", label: "Staj Raporu Yazım Kılavuzu (.pdf)" },
  { value: "erciyes_report_sample_tr", label: "Rapor Örneği Türkçe (.docx)" },
  { value: "erciyes_cover_tr", label: "Dış Kapak Türkçe (.docx)" },
  { value: "erciyes_first_page_tr", label: "Birinci Sayfa Türkçe (.docx)" },
  { value: "erciyes_second_page_tr", label: "İkinci Sayfa Türkçe (.docx)" },
  { value: "erciyes_third_page_tr", label: "Üçüncü Sayfa Türkçe (.docx)" },
  { value: "erciyes_report_sample_en", label: "Rapor Örneği İngilizce (.docx)" },
  { value: "erciyes_cover_en", label: "Dış Kapak İngilizce (.docx)" },
  { value: "erciyes_first_page_en", label: "Birinci Sayfa İngilizce (.docx)" },
  { value: "erciyes_second_page_en", label: "İkinci Sayfa İngilizce (.docx)" },
  { value: "erciyes_third_page_en", label: "Üçüncü Sayfa İngilizce (.docx)" },
  { value: "internship_application_form", label: "Genel Başvuru Formu (.docx)" },
];

const CATEGORY_LABELS: Record<string, string> = {
  application_form: "Başvuru Formu",
  petition: "Dilekçe",
  guide: "Yazım Kılavuzu",
  report_tr: "Rapor (TR)",
  report_en: "Rapor (EN)",
  other: "Diğer",
};

export function TemplatesPage() {
  const qc = useQueryClient();
  const [includeArchived, setIncludeArchived] = useState(false);
  const [archiveTarget, setArchiveTarget] = useState<DocumentTemplateRecord | null>(null);
  const query = useQuery({
    queryKey: ["document-templates", includeArchived],
    queryFn: () => adminApi.listTemplates(includeArchived),
  });

  const [templateKey, setTemplateKey] = useState("erciyes_mandatory_internship_form");
  const [name, setName] = useState("Erciyes Zorunlu Staj Formu (Resmî Şablon)");
  const [version, setVersion] = useState("3.2.0");
  const [file, setFile] = useState<File | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const uploadMutation = useMutation({
    mutationFn: (fd: FormData) => adminApi.uploadTemplate(fd),
    onSuccess: async () => {
      setMessage("Yeni şablon sürümü doğrulandı ve yüklendi.");
      setFile(null);
      await qc.invalidateQueries({ queryKey: ["document-templates"] });
    },
    onError: (err) => setError(formatApiError(err)),
  });

  const activateMutation = useMutation({
    mutationFn: (tpl: DocumentTemplateRecord) => adminApi.activateTemplate(tpl.id),
    onSuccess: async (_, tpl) => {
      setMessage(`${tpl.name} (v${tpl.version}) aktif şablon yapıldı.`);
      await qc.invalidateQueries({ queryKey: ["document-templates"] });
    },
    onError: (err) => setError(formatApiError(err)),
  });

  const archiveMutation = useMutation({
    mutationFn: (id: string) => adminApi.archiveTemplate(id),
    onSuccess: async () => {
      setMessage("Şablon arşivlendi.");
      setArchiveTarget(null);
      await qc.invalidateQueries({ queryKey: ["document-templates"] });
    },
    onError: (err) => setError(formatApiError(err)),
  });

  const handleUpload = () => {
    setError(null);
    setMessage(null);
    if (!name.trim() || !version.trim()) {
      setError("Şablon adı ve sürüm alanları boş bırakılamaz.");
      return;
    }
    if (!file) {
      setError("Yüklemek için lütfen bir .docx veya .pdf şablon dosyası seçin.");
      return;
    }
    const fd = new FormData();
    fd.append("template_key", templateKey);
    fd.append("name", name.trim());
    fd.append("version", version.trim());
    fd.append("file", file);
    uploadMutation.mutate(fd);
  };

  const handleDownload = async (tpl: DocumentTemplateRecord) => {
    setError(null);
    const ext = tpl.file_format === "pdf" || tpl.file_path.toLowerCase().endsWith(".pdf") ? "pdf" : "docx";
    try {
      await adminApi.downloadTemplate(tpl.id, `${tpl.template_key}_v${tpl.version}.${ext}`);
    } catch (err) {
      setError(formatApiError(err));
    }
  };

  return (
    <div className="space-y-6">
      {message && <Alert variant="success">{message}</Alert>}
      {error && <Alert variant="danger">{error}</Alert>}

      <Card>
        <CardHeader>
          <CardTitle>Resmî `.docx` / `.pdf` Belge ve Şablon Yönetimi (`document_templates`)</CardTitle>
          <CardDescription>
            Her `template_key` için aynı anda yalnızca 1 aktif şablon bulunabilir (`PATCH /activate`). Aktif sürüm arşivlenemez.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid gap-3 rounded-lg border bg-slate-50 p-3 md:grid-cols-5">
            <div>
              <Label>Şablon Anahtarı (`template_key`)</Label>
              <select
                aria-label="Şablon Anahtarı"
                className="flex h-9 w-full rounded-md border border-slate-300 bg-white px-2.5 py-1 text-sm shadow-sm focus:border-slate-500 focus:outline-none"
                value={templateKey}
                onChange={(e) => setTemplateKey(e.target.value)}
              >
                {TEMPLATE_KEY_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <Label>Şablon Adı</Label>
              <Input value={name} onChange={(e) => setName(e.target.value)} />
            </div>
            <div>
              <Label>Sürüm</Label>
              <Input value={version} onChange={(e) => setVersion(e.target.value)} />
            </div>
            <div>
              <Label>`.docx` / `.pdf` Dosyası</Label>
              <Input
                type="file"
                accept=".docx,.pdf"
                onChange={(e) => setFile(e.target.files?.[0] ?? null)}
              />
            </div>
            <div className="flex items-end">
              <Button className="w-full" onClick={handleUpload} disabled={uploadMutation.isPending}>
                <Upload className="h-4 w-4" />
                {uploadMutation.isPending ? "Yükleniyor..." : "Şablon Yükle"}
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
                <th className="py-2 pr-3">Ad / Sürüm</th>
                <th className="py-2 pr-3">Tür / Biçim</th>
                <th className="py-2 pr-3">Durum</th>
                <th className="py-2 pr-3">Alan / Overlay</th>
                <th className="py-2 pr-3">Checksum</th>
                <th className="py-2 text-right">İşlemler</th>
              </tr>
            </thead>
            <tbody>
              {(query.data ?? [])
                .filter((t) => includeArchived || !t.archived_at)
                .map((tpl) => {
                  const fmt = (
                    tpl.file_format ?? (tpl.file_path.toLowerCase().endsWith(".pdf") ? "pdf" : "docx")
                  ).toUpperCase();
                  const catLabel = CATEGORY_LABELS[tpl.category ?? "other"] ?? "Belge";
                  return (
                    <tr key={tpl.id} className="border-b last:border-none">
                      <td className="py-2.5 pr-3">
                        <div className="font-medium">{tpl.name}</div>
                        <div className="font-mono text-xs text-slate-500">
                          {tpl.template_key} v{tpl.version}
                        </div>
                      </td>
                      <td className="py-2.5 pr-3">
                        <div className="flex flex-wrap gap-1.5">
                          <Badge variant="outline">{fmt}</Badge>
                          <Badge variant="outline">{catLabel}</Badge>
                        </div>
                      </td>
                      <td className="py-2.5 pr-3">
                        <Badge
                          variant={
                            tpl.archived_at
                              ? "outline"
                              : tpl.is_active
                                ? "success"
                                : "outline"
                          }
                        >
                          {tpl.archived_at
                            ? "ARŞİVLİ"
                            : tpl.is_active
                              ? "AKTİF ŞABLON"
                              : "Pasif"}
                        </Badge>
                      </td>
                      <td className="py-2.5 pr-3 text-xs">
                        {tpl.supports_pdf_overlay
                          ? `PDF Overlay (${tpl.placeholders_json.length} alan)`
                          : tpl.is_fillable === false
                            ? "Statik Resmî Belge"
                            : `${tpl.placeholders_json.length} alan`}
                      </td>
                      <td className="py-2.5 pr-3 font-mono text-xs text-slate-500">
                        {tpl.checksum.slice(0, 22)}...
                      </td>
                      <td className="flex justify-end gap-2 py-2.5">
                        <Button variant="outline" size="sm" onClick={() => void handleDownload(tpl)}>
                          <Download className="h-3.5 w-3.5" /> İndir
                        </Button>
                      {!tpl.is_active && !tpl.archived_at && (
                        <>
                          <Button
                            size="sm"
                            disabled={activateMutation.isPending || archiveMutation.isPending}
                            onClick={() => {
                              setError(null);
                              setMessage(null);
                              activateMutation.mutate(tpl);
                            }}
                          >
                            <CheckCircle2 className="h-3.5 w-3.5" /> Aktifleştir
                          </Button>
                          <Button
                            variant="ghost"
                            size="sm"
                            disabled={activateMutation.isPending || archiveMutation.isPending}
                            onClick={() => setArchiveTarget(tpl)}
                            title="Şablonu Arşivle"
                          >
                            <Archive className="h-4 w-4 text-red-600" />
                          </Button>
                        </>
                      )}
                    </td>
                  </tr>
                  );
                })}
            </tbody>
          </Table>
        </CardContent>
      </Card>

      <Dialog
        open={Boolean(archiveTarget)}
        onClose={() => setArchiveTarget(null)}
        title="Şablonu Arşivle"
      >
        <div className="space-y-4">
          <Alert variant="warning">
            <strong>{archiveTarget?.name}</strong> (v{archiveTarget?.version}) arşivlenecek ve aktif listeden çıkarılacaktır.
          </Alert>
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setArchiveTarget(null)}>
              İptal
            </Button>
            <Button
              variant="destructive"
              disabled={archiveMutation.isPending}
              onClick={() => {
                if (!archiveTarget) return;
                setError(null);
                setMessage(null);
                archiveMutation.mutate(archiveTarget.id);
              }}
            >
              {archiveMutation.isPending ? "Arşivleniyor..." : "Arşivlemeyi Onayla"}
            </Button>
          </div>
        </div>
      </Dialog>
    </div>
  );
}
