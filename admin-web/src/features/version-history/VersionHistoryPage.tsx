import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { Play, CheckCircle2, RotateCcw, Plus, Trash2 } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Label } from "@/components/ui/input";
import { Alert, Dialog, Table } from "@/components/ui/primitives";
import { adminApi, ApiClientError } from "@/lib/api/client";
import type { RuleSetRecord, SimulateDiffResponse } from "@/lib/api/types";
import { periodLabel, recordStatusLabel, statusLabel } from "@/lib/labels";
import { formatApiError } from "../auth/AuthContext";
import { computeNextDraftVersionTag } from "./versionTag";

export { computeNextDraftVersionTag };

export function isValidApprovalReference(value: string): boolean {
  const trimmed = value.trim();
  if (trimmed.length < 4) return false;
  const hasDate =
    /\b\d{1,2}[./-]\d{1,2}[./-]\d{4}\b/.test(trimmed) ||
    /\b\d{4}[./-]\d{1,2}[./-]\d{1,2}\b/.test(trimmed);
  const hasDecisionNumber =
    /\b\d{4}\s*\/\s*\d+\b/.test(trimmed) ||
    /\b(?:karar|no|sayı|sayi|toplantı|toplanti)\b[^0-9]{0,12}\d+/i.test(trimmed);
  return hasDate || hasDecisionNumber;
}

export function VersionHistoryPage({
  ruleSets,
  onRefresh,
}: {
  ruleSets: RuleSetRecord[];
  onRefresh: () => Promise<void>;
}) {
  const [simResult, setSimResult] = useState<SimulateDiffResponse | null>(null);
  const [publishTarget, setPublishTarget] = useState<RuleSetRecord | null>(null);
  const [publishSimResult, setPublishSimResult] = useState<SimulateDiffResponse | null>(null);
  const [publishSimLoading, setPublishSimLoading] = useState(false);
  const [publishSimError, setPublishSimError] = useState<string | null>(null);
  const [publishDialogError, setPublishDialogError] = useState<string | null>(null);
  const [publishLockConflict, setPublishLockConflict] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState<RuleSetRecord | null>(null);
  const [rollbackTarget, setRollbackTarget] = useState<RuleSetRecord | null>(null);
  const [draftSource, setDraftSource] = useState<RuleSetRecord | null>(null);
  const [draftTag, setDraftTag] = useState("");
  const [approvedBy, setApprovedBy] = useState("");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const simulateMutation = useMutation({
    mutationFn: (id: string) => adminApi.simulateRuleSet(id),
    onSuccess: (res) => setSimResult(res),
    onError: (err) => setErrorMsg(formatApiError(err)),
  });

  const publishMutation = useMutation({
    mutationFn: ({ id, ref, lockVersion }: { id: string; ref: string; lockVersion: number }) =>
      adminApi.publishRuleSet(id, ref, lockVersion),
    onSuccess: async (published) => {
      setStatusMsg(`${published.version_tag} sürümü yayınlandı.`);
      setPublishTarget(null);
      setApprovedBy("");
      setPublishDialogError(null);
      setPublishLockConflict(false);
      setPublishSimResult(null);
      await onRefresh();
    },
    onError: (err) => {
      if (err instanceof ApiClientError && err.status === 409 && err.envelope.code === "RULE_LOCK_CONFLICT") {
        setPublishLockConflict(true);
        setPublishDialogError(
          "Taslak başka bir yönetici tarafından güncellendi. Yayınlamadan önce listeyi yenileyip güncel sürümü kontrol edin."
        );
        return;
      }
      if (
        err instanceof ApiClientError &&
        err.status === 409 &&
        err.envelope.code === "RULE_VERSION_ALREADY_EXISTS"
      ) {
        setPublishDialogError(
          `Bu sürüm etiketi zaten kullanılıyor. Lütfen taslağı yeni bir etiketle oluşturun. (${err.envelope.message})`
        );
        return;
      }
      setPublishDialogError(formatApiError(err));
    },
  });

  const rollbackMutation = useMutation({
    mutationFn: (rs: RuleSetRecord) => adminApi.rollbackRuleSet(rs.id),
    onSuccess: async (created) => {
      setStatusMsg(`Eski sürüm silinmeden yeni geri dönüş sürümü (${created.version_tag}) yayınlandı.`);
      setRollbackTarget(null);
      await onRefresh();
    },
    onError: (err) => setErrorMsg(formatApiError(err)),
  });

  const deleteDraftMutation = useMutation({
    mutationFn: (target: RuleSetRecord) => adminApi.deleteRuleDraft(target.id),
    onSuccess: async (_, target) => {
      setStatusMsg(`${target.version_tag} taslağı silindi.`);
      setDeleteTarget(null);
      await onRefresh();
    },
    onError: (err) => setErrorMsg(formatApiError(err)),
  });

  const createDraftMutation = useMutation({
    mutationFn: ({ sourceId, tag }: { sourceId: string; tag: string }) =>
      adminApi.createDraftFrom(sourceId, tag),
    onSuccess: async (created) => {
      setStatusMsg(`Yeni taslak oluşturuldu: ${created.version_tag}`);
      setDraftSource(null);
      await onRefresh();
    },
    onError: (err) => setErrorMsg(formatApiError(err)),
  });

  const anyPending =
    simulateMutation.isPending ||
    publishMutation.isPending ||
    rollbackMutation.isPending ||
    deleteDraftMutation.isPending ||
    createDraftMutation.isPending;

  const runPublishSimulation = async (draftId: string) => {
    setPublishSimLoading(true);
    setPublishSimError(null);
    setPublishSimResult(null);
    try {
      const res = await adminApi.simulateRuleSet(draftId);
      setPublishSimResult(res);
      setSimResult(res);
    } catch (err) {
      setPublishSimError(formatApiError(err));
    } finally {
      setPublishSimLoading(false);
    }
  };

  const openPublishDialog = (rs: RuleSetRecord) => {
    setErrorMsg(null);
    setStatusMsg(null);
    setApprovedBy("");
    setPublishDialogError(null);
    setPublishLockConflict(false);
    setPublishTarget(rs);
    void runPublishSimulation(rs.id);
  };

  const closePublishDialog = () => {
    setPublishTarget(null);
    setApprovedBy("");
    setPublishDialogError(null);
    setPublishLockConflict(false);
    setPublishSimResult(null);
    setPublishSimError(null);
  };

  const handleSimulate = (id: string) => {
    setErrorMsg(null);
    simulateMutation.mutate(id);
  };

  const handlePublish = () => {
    if (!publishTarget || !isValidApprovalReference(approvedBy)) return;
    setPublishDialogError(null);
    setPublishLockConflict(false);
    publishMutation.mutate({
      id: publishTarget.id,
      ref: approvedBy.trim(),
      lockVersion: publishTarget.lock_version,
    });
  };

  const versionTag = (id: string | null) => ruleSets.find((r) => r.id === id)?.version_tag ?? id ?? "—";

  const handleRollback = (rs: RuleSetRecord) => {
    setErrorMsg(null);
    rollbackMutation.mutate(rs);
  };

  const handleDeleteDraft = () => {
    if (!deleteTarget) return;
    setErrorMsg(null);
    setStatusMsg(null);
    deleteDraftMutation.mutate(deleteTarget);
  };

  const handleOpenCreateDraft = (rs: RuleSetRecord) => {
    setErrorMsg(null);
    setDraftSource(rs);
    setDraftTag(computeNextDraftVersionTag(ruleSets));
  };

  const handleConfirmCreateDraft = () => {
    if (!draftSource) return;
    const cleanTag = draftTag.trim();
    if (cleanTag.length < 2) {
      setErrorMsg("Sürüm etiketi en az 2 karakter olmalıdır.");
      return;
    }
    setErrorMsg(null);
    setStatusMsg(null);
    createDraftMutation.mutate({ sourceId: draftSource.id, tag: cleanTag });
  };

  const approvalValid = isValidApprovalReference(approvedBy);
  const changedDiffRows = (publishSimResult?.profile_diffs ?? []).filter((row) => row.changed);

  return (
    <div className="space-y-6">
      {statusMsg && <Alert variant="success">{statusMsg}</Alert>}
      {errorMsg && <Alert variant="danger">{errorMsg}</Alert>}

      <Card>
        <CardHeader>
          <CardTitle>Kural Sürüm Geçmişi, Simülasyon ve Geri Dönüş</CardTitle>
          <CardDescription>
            Yayınlanmış sürümler değiştirilemez veya silinemez. Eski sürüme dönmek yeni bir sürüm kaydı oluşturur.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Table>
            <thead>
              <tr className="border-b text-left text-xs text-slate-500">
                <th className="py-2 pr-3">Sürüm</th>
                <th className="py-2 pr-3">Durum</th>
                <th className="py-2 pr-3">Geçerlilik</th>
                <th className="py-2 pr-3">Onaylayan</th>
                <th className="py-2 text-right">İşlemler</th>
              </tr>
            </thead>
            <tbody>
              {ruleSets.map((rs) => (
                <tr key={rs.id} className="border-b last:border-none">
                  <td className="py-2.5 pr-3 font-medium">{rs.version_tag}</td>
                  <td className="py-2.5 pr-3">
                    <Badge
                      variant={
                        rs.status === "PUBLISHED"
                          ? "success"
                          : rs.status === "DRAFT"
                            ? "warning"
                            : "outline"
                      }
                    >
                      {recordStatusLabel(rs.status)}
                    </Badge>
                  </td>
                  <td className="py-2.5 pr-3 text-xs text-slate-600">
                    {rs.effective_from} → {rs.effective_until ?? "Aktif"}
                  </td>
                  <td className="py-2.5 pr-3 text-xs text-slate-600">{rs.approved_by ?? "Taslak"}</td>
                  <td className="flex justify-end gap-2 py-2.5">
                    <Button variant="outline" size="sm" disabled={anyPending} onClick={() => handleSimulate(rs.id)}>
                      <Play className="h-3.5 w-3.5" /> Etkisini Simüle Et
                    </Button>
                    {rs.status === "DRAFT" ? (
                      <>
                        <Button size="sm" disabled={anyPending} onClick={() => openPublishDialog(rs)}>
                          <CheckCircle2 className="h-3.5 w-3.5" /> Yayınla
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          aria-label={`${rs.version_tag} taslağını sil`}
                          disabled={anyPending}
                          onClick={() => setDeleteTarget(rs)}
                          title="Taslağı Sil"
                        >
                          <Trash2 className="h-4 w-4 text-red-600" />
                        </Button>
                      </>
                    ) : (
                      <>
                        <Button variant="secondary" size="sm" disabled={anyPending} onClick={() => handleOpenCreateDraft(rs)}>
                          <Plus className="h-3.5 w-3.5" /> Taslak Türet
                        </Button>
                        {rs.status === "ARCHIVED" && (
                          <Button
                            variant="outline"
                            size="sm"
                            disabled={anyPending}
                            onClick={() => setRollbackTarget(rs)}
                          >
                            <RotateCcw className="h-3.5 w-3.5" /> Bu Sürüme Dön
                          </Button>
                        )}
                      </>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </Table>
        </CardContent>
      </Card>

      {simResult && (
        <Card>
          <CardHeader>
            <CardTitle>
              Simülasyon Sonucu ({simResult.summary.changed_profiles}/{simResult.summary.total_profiles} Profil Değişti)
            </CardTitle>
            <CardDescription>
              Baz alınan aktif sürüm: {versionTag(simResult.baseline_rule_set_id)} → Test edilen: {versionTag(simResult.draft_rule_set_id)}
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Table>
              <thead>
                <tr className="border-b text-left text-xs text-slate-500">
                  <th className="py-2 pr-3">Profil</th>
                  <th className="py-2 pr-3">Önceki</th>
                  <th className="py-2 pr-3">Sonraki</th>
                  <th className="py-2 pr-3">Etkilenen Dönemler</th>
                </tr>
              </thead>
              <tbody>
                {simResult.profile_diffs.map((row) => (
                  <tr key={row.profile_id} className="border-b last:border-none">
                    <td className="py-2 pr-3 text-xs font-medium">{row.profile_label}</td>
                    <td className="py-2 pr-3">
                      <Badge variant="outline">{statusLabel(row.before_status)}</Badge>
                    </td>
                    <td className="py-2 pr-3">
                      <Badge variant={row.changed ? "warning" : "outline"}>{statusLabel(row.after_status)}</Badge>
                    </td>
                    <td className="py-2 pr-3 text-xs text-slate-600">
                      {row.affected_periods.length === 0
                        ? "Değişiklik yok"
                        : row.affected_periods
                            .map((p) => `${periodLabel(p.period)}: ${statusLabel(p.before)} → ${statusLabel(p.after)}`)
                            .join(", ")}
                    </td>
                  </tr>
                ))}
              </tbody>
            </Table>
          </CardContent>
        </Card>
      )}

      <Dialog
        open={Boolean(publishTarget)}
        onClose={closePublishDialog}
        title={`Kural Sürümünü Yayınla (${publishTarget?.version_tag})`}
      >
        <div className="space-y-4">
          <Alert variant="warning">
            Yayınlama sonrası yeni belgeler bu sürümle doğrulanır; önceki taslak değerlendirmelerinin yenilenmesi gerekir.
          </Alert>

          <div className="space-y-2 rounded-lg border border-slate-200 bg-slate-50 p-3">
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs font-semibold text-slate-700">Yayın Öncesi Simülasyon Farkı</span>
              {publishSimResult && (
                <Badge variant={publishSimResult.summary.changed_profiles > 0 ? "warning" : "success"}>
                  {publishSimResult.summary.changed_profiles}/{publishSimResult.summary.total_profiles} Profil Değişti
                </Badge>
              )}
            </div>
            {publishSimLoading && (
              <p className="text-xs text-slate-500">Simülasyon farkı hesaplanıyor...</p>
            )}
            {publishSimError && (
              <div className="flex items-center justify-between gap-2 text-xs text-red-700">
                <span>Simülasyon alınamadı: {publishSimError}</span>
                {publishTarget && (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => void runPublishSimulation(publishTarget.id)}
                  >
                    Tekrar Dene
                  </Button>
                )}
              </div>
            )}
            {!publishSimLoading && !publishSimError && publishSimResult && (
              changedDiffRows.length === 0 ? (
                <p className="text-xs text-slate-600">
                  Mevcut yayındaki sürüme göre değişen öğrenci profili bulunmuyor.
                </p>
              ) : (
                <ul className="max-h-36 space-y-1 overflow-auto text-xs text-slate-700">
                  {changedDiffRows.map((row) => (
                    <li key={row.profile_id} className="rounded border bg-white px-2.5 py-1.5">
                      <strong>{row.profile_label}:</strong>{" "}
                      {row.affected_periods.length > 0
                        ? row.affected_periods
                            .map((p) => `${periodLabel(p.period)} (${statusLabel(p.before)} → ${statusLabel(p.after)})`)
                            .join(", ")
                        : `${statusLabel(row.before_status)} → ${statusLabel(row.after_status)}`}
                    </li>
                  ))}
                </ul>
              )
            )}
          </div>

          {publishDialogError && (
            <Alert variant="danger" className="space-y-2">
              <p>{publishDialogError}</p>
              {publishLockConflict && (
                <Button
                  variant="outline"
                  size="sm"
                  onClick={async () => {
                    closePublishDialog();
                    await onRefresh();
                  }}
                >
                  Listeyi Yenile
                </Button>
              )}
            </Alert>
          )}

          <div className="space-y-1">
            <Label htmlFor="publish-approval-ref">
              Komisyon Onay Referansı (Karar No veya Tarih)
            </Label>
            <Input
              id="publish-approval-ref"
              placeholder="Örn: Karar No: 2026/12 veya 29.12.2026"
              value={approvedBy}
              onChange={(e) => setApprovedBy(e.target.value)}
            />
            {approvedBy.trim().length > 0 && !approvalValid && (
              <p className="text-xs text-amber-700">
                Lütfen karar numarası (ör. 2026/12) veya tarih (ör. 29.12.2026) içeren bir onay referansı yazın.
              </p>
            )}
          </div>

          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={closePublishDialog}>
              İptal
            </Button>
            <Button
              disabled={!approvalValid || publishSimLoading || publishMutation.isPending}
              onClick={handlePublish}
            >
              {publishMutation.isPending ? "Yayınlanıyor..." : "Onayla ve Yayınla"}
            </Button>
          </div>
        </div>
      </Dialog>

      <Dialog
        open={Boolean(draftSource)}
        onClose={() => setDraftSource(null)}
        title={`Yeni Taslak Türet (${draftSource?.version_tag})`}
      >
        <div className="space-y-4">
          <div>
            <Label>Yeni Taslak Sürüm Etiketi</Label>
            <Input value={draftTag} onChange={(e) => setDraftTag(e.target.value)} />
          </div>
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setDraftSource(null)}>
              İptal
            </Button>
            <Button disabled={createDraftMutation.isPending} onClick={handleConfirmCreateDraft}>
              {createDraftMutation.isPending ? "Oluşturuluyor..." : "Taslağı Oluştur"}
            </Button>
          </div>
        </div>
      </Dialog>

      <Dialog
        open={Boolean(deleteTarget)}
        onClose={() => setDeleteTarget(null)}
        title={`Taslağı Sil (${deleteTarget?.version_tag})`}
      >
        <div className="space-y-4">
          <Alert variant="danger">
            Bu DRAFT sürümü kalıcı olarak silinecektir. Yayınlanmış ve arşivlenmiş sürümler etkilenmez.
          </Alert>
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setDeleteTarget(null)}>
              İptal
            </Button>
            <Button
              variant="destructive"
              disabled={deleteDraftMutation.isPending}
              onClick={handleDeleteDraft}
            >
              {deleteDraftMutation.isPending ? "Siliniyor..." : "Silmeyi Onayla"}
            </Button>
          </div>
        </div>
      </Dialog>

      <Dialog
        open={Boolean(rollbackTarget)}
        onClose={() => setRollbackTarget(null)}
        title={`Geri Dönüş Onayı (${rollbackTarget?.version_tag})`}
      >
        <div className="space-y-4">
          <Alert variant="warning">
            Eski sürüm silinmeden <strong>{rollbackTarget?.version_tag}</strong> yapılandırmasından yeni bir aktif sürüm yayınlanacaktır. Önceki değerlendirme onaylarının yenilenmesi gerekir.
          </Alert>
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setRollbackTarget(null)}>
              İptal
            </Button>
            <Button
              disabled={rollbackMutation.isPending}
              onClick={() => {
                if (!rollbackTarget) return;
                handleRollback(rollbackTarget);
              }}
            >
              {rollbackMutation.isPending ? "Uygulanıyor..." : "Geri Dönüşü Onayla"}
            </Button>
          </div>
        </div>
      </Dialog>
    </div>
  );
}
