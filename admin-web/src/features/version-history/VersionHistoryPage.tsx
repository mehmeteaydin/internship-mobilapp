import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { Play, CheckCircle2, RotateCcw, Plus, Trash2 } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Label } from "@/components/ui/input";
import { Alert, Dialog, Table } from "@/components/ui/primitives";
import { adminApi } from "@/lib/api/client";
import type { RuleSetRecord, SimulateDiffResponse } from "@/lib/api/types";
import { formatApiError } from "../auth/AuthContext";

export function computeNextDraftVersionTag(ruleSets: RuleSetRecord[]): string {
  const existingTags = new Set(ruleSets.map((r) => r.version_tag));
  let maxMinor = 1;
  for (const rs of ruleSets) {
    const match = /^v3\.(\d+)\./.exec(rs.version_tag);
    if (match) {
      maxMinor = Math.max(maxMinor, Number(match[1]));
    }
  }
  let candidateMinor = maxMinor + 1;
  while (existingTags.has(`v3.${candidateMinor}.0-draft`)) {
    candidateMinor += 1;
  }
  return `v3.${candidateMinor}.0-draft`;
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
  const [deleteTarget, setDeleteTarget] = useState<RuleSetRecord | null>(null);
  const [rollbackTarget, setRollbackTarget] = useState<RuleSetRecord | null>(null);
  const [draftSource, setDraftSource] = useState<RuleSetRecord | null>(null);
  const [draftTag, setDraftTag] = useState("");
  const [approvedBy, setApprovedBy] = useState("Bölüm Staj Komisyonu (Yazılı Onay)");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const simulateMutation = useMutation({
    mutationFn: (id: string) => adminApi.simulateRuleSet(id),
    onSuccess: (res) => setSimResult(res),
    onError: (err) => setErrorMsg(formatApiError(err)),
  });

  const publishMutation = useMutation({
    mutationFn: ({ id, ref }: { id: string; ref: string }) => adminApi.publishRuleSet(id, ref),
    onSuccess: async (_, vars) => {
      setStatusMsg(`${publishTarget?.version_tag ?? vars.id} sürümü yayınlandı.`);
      setPublishTarget(null);
      await onRefresh();
    },
    onError: (err) => setErrorMsg(formatApiError(err)),
  });

  const rollbackMutation = useMutation({
    mutationFn: (rs: RuleSetRecord) => adminApi.rollbackRuleSet(rs.id),
    onSuccess: async (created) => {
      setStatusMsg(`Eski sürüm silinmeden yeni rollback sürümü (${created.version_tag}) yayınlandı.`);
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

  const handleSimulate = (id: string) => {
    setErrorMsg(null);
    simulateMutation.mutate(id);
  };

  const handlePublish = () => {
    if (!publishTarget) return;
    setErrorMsg(null);
    publishMutation.mutate({ id: publishTarget.id, ref: approvedBy });
  };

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

  return (
    <div className="space-y-6">
      {statusMsg && <Alert variant="success">{statusMsg}</Alert>}
      {errorMsg && <Alert variant="danger">{errorMsg}</Alert>}

      <Card>
        <CardHeader>
          <CardTitle>Kural Sürüm Geçmişi, Simülasyon ve Rollback</CardTitle>
          <CardDescription>
            Yayınlanmış sürümler değiştirilemez veya silinemez. Rollback işlemi yeni bir sürüm kaydı oluşturur.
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
                      {rs.status}
                    </Badge>
                  </td>
                  <td className="py-2.5 pr-3 text-xs text-slate-600">
                    {rs.effective_from} → {rs.effective_until ?? "Aktif"}
                  </td>
                  <td className="py-2.5 pr-3 text-xs text-slate-600">{rs.approved_by ?? "Taslak"}</td>
                  <td className="flex justify-end gap-2 py-2.5">
                    <Button variant="outline" size="sm" disabled={anyPending} onClick={() => handleSimulate(rs.id)}>
                      <Play className="h-3.5 w-3.5" /> Simulate & Diff
                    </Button>
                    {rs.status === "DRAFT" ? (
                      <>
                        <Button size="sm" disabled={anyPending} onClick={() => setPublishTarget(rs)}>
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
                            <RotateCcw className="h-3.5 w-3.5" /> Rollback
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
              Simülasyon & Diff Sonucu ({simResult.summary.changed_profiles}/{simResult.summary.total_profiles} Profil Değişti)
            </CardTitle>
            <CardDescription>
              Baz alınan aktif sürüm: {simResult.baseline_rule_set_id} → Test edilen: {simResult.draft_rule_set_id}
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
                      <Badge variant="outline">{row.before_status}</Badge>
                    </td>
                    <td className="py-2 pr-3">
                      <Badge variant={row.changed ? "warning" : "success"}>{row.after_status}</Badge>
                    </td>
                    <td className="py-2 pr-3 text-xs text-slate-600">
                      {row.affected_periods.length === 0
                        ? "Değişiklik yok"
                        : row.affected_periods
                            .map((p) => `${p.period}: ${p.before} → ${p.after}`)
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
        onClose={() => setPublishTarget(null)}
        title={`Kural Sürümünü Yayınla (${publishTarget?.version_tag})`}
      >
        <div className="space-y-4">
          <Alert variant="warning">
            Yayınlama sonrası yeni belgeler bu sürümle doğrulanır; önceki taslak değerlendirmelerinin yenilenmesi gerekir.
          </Alert>
          <div>
            <Label>Komisyon Onay Referansı</Label>
            <Input value={approvedBy} onChange={(e) => setApprovedBy(e.target.value)} />
          </div>
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setPublishTarget(null)}>
              İptal
            </Button>
            <Button disabled={publishMutation.isPending} onClick={handlePublish}>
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
        title={`Rollback Onayı (${rollbackTarget?.version_tag})`}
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
              {rollbackMutation.isPending ? "Uygulanıyor..." : "Rollback Onayla"}
            </Button>
          </div>
        </div>
      </Dialog>
    </div>
  );
}
