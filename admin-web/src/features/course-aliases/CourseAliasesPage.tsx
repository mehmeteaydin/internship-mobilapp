import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Pencil, Plus, Trash2 } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Label, Select } from "@/components/ui/input";
import { Alert, Dialog, Switch, Table } from "@/components/ui/primitives";
import { adminApi } from "@/lib/api/client";
import type { CourseAliasRecord } from "@/lib/api/types";
import { formatApiError } from "../auth/AuthContext";

export function CourseAliasesPage() {
  const qc = useQueryClient();
  const query = useQuery({
    queryKey: ["course-aliases"],
    queryFn: () => adminApi.listCourseAliases(true),
  });

  const [courseType, setCourseType] = useState<"ISG1" | "ISG2">("ISG1");
  const [courseCode, setCourseCode] = useState("");
  const [courseNameAlias, setCourseNameAlias] = useState("");
  const [editing, setEditing] = useState<CourseAliasRecord | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<CourseAliasRecord | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const createMutation = useMutation({
    mutationFn: (payload: Omit<CourseAliasRecord, "id" | "updated_by" | "updated_at">) =>
      adminApi.createCourseAlias(payload),
    onSuccess: async () => {
      setCourseCode("");
      setCourseNameAlias("");
      setMsg("Ders kodu takma adı eklendi.");
      await qc.invalidateQueries({ queryKey: ["course-aliases"] });
    },
    onError: (e) => setErr(formatApiError(e)),
  });

  const updateMutation = useMutation({
    mutationFn: ({
      id,
      data,
      successText,
      closeModal,
    }: {
      id: string;
      data: Partial<Omit<CourseAliasRecord, "id" | "updated_by" | "updated_at">>;
      successText: string;
      closeModal?: boolean;
    }) => adminApi.updateCourseAlias(id, data).then(() => ({ successText, closeModal })),
    onSuccess: async (res) => {
      setMsg(res.successText);
      if (res.closeModal) setEditing(null);
      await qc.invalidateQueries({ queryKey: ["course-aliases"] });
    },
    onError: (e) => setErr(formatApiError(e)),
  });

  const deleteMutation = useMutation({
    mutationFn: (item: CourseAliasRecord) => adminApi.deleteCourseAlias(item.id),
    onSuccess: async (_, item) => {
      setMsg(`${item.course_code} takma adı silindi.`);
      setDeleteTarget(null);
      await qc.invalidateQueries({ queryKey: ["course-aliases"] });
    },
    onError: (e) => setErr(formatApiError(e)),
  });

  const handleAdd = () => {
    setErr(null);
    setMsg(null);
    if (!courseCode.trim() || !courseNameAlias.trim()) {
      setErr("Ders kodu ve transkript ders adı alanları zorunludur.");
      return;
    }
    createMutation.mutate({
      course_type: courseType,
      course_code: courseCode.trim().toUpperCase(),
      course_name_alias: courseNameAlias.trim(),
      is_active: true,
    });
  };

  const handleSaveEdit = () => {
    if (!editing) return;
    setErr(null);
    setMsg(null);
    if (!editing.course_code.trim() || !editing.course_name_alias.trim()) {
      setErr("Ders kodu ve transkript ders adı alanları zorunludur.");
      return;
    }
    updateMutation.mutate({
      id: editing.id,
      data: {
        course_type: editing.course_type,
        course_code: editing.course_code.trim().toUpperCase(),
        course_name_alias: editing.course_name_alias.trim(),
        is_active: editing.is_active,
      },
      successText: `${editing.course_code} güncellendi.`,
      closeModal: true,
    });
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle>İSG Ders Kodu Takma Adları</CardTitle>
        <CardDescription>
          Transkript parser’ın eşleştireceği alternatif İSG 1 ve İSG 2 ders kodlarını yönetin.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {msg && <Alert variant="success">{msg}</Alert>}
        {err && <Alert variant="danger">{err}</Alert>}

        <div className="grid gap-3 rounded-lg border bg-slate-50 p-3 md:grid-cols-4">
          <div>
            <Label>Ders Tipi</Label>
            <Select
              value={courseType}
              onChange={(e) => setCourseType(e.target.value as "ISG1" | "ISG2")}
            >
              <option value="ISG1">İSG 1</option>
              <option value="ISG2">İSG 2</option>
            </Select>
          </div>
          <div>
            <Label>Ders Kodu</Label>
            <Input
              placeholder="Örn: YZ 108"
              value={courseCode}
              onChange={(e) => setCourseCode(e.target.value)}
            />
          </div>
          <div>
            <Label>Transkript Ders Adı</Label>
            <Input
              placeholder="Örn: İş Sağlığı ve Güvenliği I"
              value={courseNameAlias}
              onChange={(e) => setCourseNameAlias(e.target.value)}
            />
          </div>
          <div className="flex items-end">
            <Button className="w-full" disabled={createMutation.isPending} onClick={handleAdd}>
              <Plus className="h-4 w-4" />
              {createMutation.isPending ? "Ekleniyor..." : "Takma Ad Ekle"}
            </Button>
          </div>
        </div>

        <Table>
          <thead>
            <tr className="border-b text-left text-xs text-slate-500">
              <th className="py-2 pr-3">Tip</th>
              <th className="py-2 pr-3">Kod</th>
              <th className="py-2 pr-3">Ders Adı</th>
              <th className="py-2 pr-3">Durum</th>
              <th className="py-2 pr-3">Güncelleyen</th>
              <th className="py-2 text-right">İşlemler</th>
            </tr>
          </thead>
          <tbody>
            {(query.data ?? []).map((item) => (
              <tr key={item.id} className="border-b last:border-none">
                <td className="py-2 pr-3">
                  <Badge variant={item.course_type === "ISG1" ? "info" : "success"}>
                    {item.course_type}
                  </Badge>
                </td>
                <td className="py-2 pr-3 font-mono text-xs font-semibold">{item.course_code}</td>
                <td className="py-2 pr-3">{item.course_name_alias}</td>
                <td className="py-2 pr-3">
                  <div className="flex items-center gap-2">
                    <Switch
                      checked={item.is_active}
                      disabled={updateMutation.isPending}
                      onCheckedChange={(checked) => {
                        setErr(null);
                        setMsg(null);
                        updateMutation.mutate({
                          id: item.id,
                          data: { is_active: checked },
                          successText: `${item.course_code} ${checked ? "aktif" : "pasif"} duruma alındı.`,
                        });
                      }}
                    />
                    <span className="text-xs text-slate-500">
                      {item.is_active ? "Aktif" : "Pasif"}
                    </span>
                  </div>
                </td>
                <td className="py-2 pr-3 text-xs text-slate-500">{item.updated_by}</td>
                <td className="flex justify-end gap-1 py-2">
                  <Button
                    variant="ghost"
                    size="sm"
                    aria-label={`${item.course_code} takma adını düzenle`}
                    title="Takma adı düzenle"
                    onClick={() => setEditing({ ...item })}
                  >
                    <Pencil className="h-3.5 w-3.5 text-slate-600" />
                  </Button>
                  <Button
                    variant="ghost"
                    size="sm"
                    aria-label={`${item.course_code} takma adını sil`}
                    title="Takma adı sil"
                    disabled={deleteMutation.isPending}
                    onClick={() => setDeleteTarget(item)}
                  >
                    <Trash2 className="h-4 w-4 text-red-600" />
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
        </Table>
      </CardContent>

      <Dialog
        open={Boolean(editing)}
        onClose={() => setEditing(null)}
        title={`Takma Ad Düzenle (${editing?.course_code ?? ""})`}
      >
        {editing && (
          <div className="space-y-3">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <Label>Ders Tipi</Label>
                <Select
                  value={editing.course_type}
                  onChange={(e) =>
                    setEditing({
                      ...editing,
                      course_type: e.target.value as "ISG1" | "ISG2",
                    })
                  }
                >
                  <option value="ISG1">İSG 1</option>
                  <option value="ISG2">İSG 2</option>
                </Select>
              </div>
              <div>
                <Label>Ders Kodu</Label>
                <Input
                  value={editing.course_code}
                  onChange={(e) => setEditing({ ...editing, course_code: e.target.value })}
                />
              </div>
            </div>
            <div>
              <Label>Transkript Ders Adı</Label>
              <Input
                value={editing.course_name_alias}
                onChange={(e) => setEditing({ ...editing, course_name_alias: e.target.value })}
              />
            </div>
            <div className="flex items-center gap-2">
              <Switch
                checked={editing.is_active}
                onCheckedChange={(v) => setEditing({ ...editing, is_active: v })}
              />
              <Label>Aktif</Label>
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <Button variant="outline" onClick={() => setEditing(null)}>
                İptal
              </Button>
              <Button disabled={updateMutation.isPending} onClick={handleSaveEdit}>
                {updateMutation.isPending ? "Kaydediliyor..." : "Kaydet"}
              </Button>
            </div>
          </div>
        )}
      </Dialog>

      <Dialog
        open={Boolean(deleteTarget)}
        onClose={() => setDeleteTarget(null)}
        title={`Takma Adı Sil (${deleteTarget?.course_code ?? ""})`}
      >
        <div className="space-y-4">
          <Alert variant="danger">
            <strong>{deleteTarget?.course_code}</strong> ({deleteTarget?.course_name_alias}) kaydı kalıcı olarak silinecektir.
          </Alert>
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setDeleteTarget(null)}>
              İptal
            </Button>
            <Button
              variant="destructive"
              disabled={deleteMutation.isPending}
              onClick={() => {
                if (!deleteTarget) return;
                setErr(null);
                setMsg(null);
                deleteMutation.mutate(deleteTarget);
              }}
            >
              {deleteMutation.isPending ? "Siliniyor..." : "Silmeyi Onayla"}
            </Button>
          </div>
        </div>
      </Dialog>
    </Card>
  );
}
