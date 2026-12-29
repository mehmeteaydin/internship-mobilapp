import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Pencil, Plus, Trash2 } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Label, Select } from "@/components/ui/input";
import { Alert, Dialog, Switch, Table } from "@/components/ui/primitives";
import { adminApi } from "@/lib/api/client";
import type { AcademicPeriodRecord, CalendarDayRecord } from "@/lib/api/types";
import { formatApiError } from "../auth/AuthContext";

const EMPTY_PERIOD: AcademicPeriodRecord = {
  id: "",
  academic_year: "2026-2027",
  academic_year_index: 2,
  period_type: "SUM",
  start_date: "2027-06-14",
  end_date: "2027-09-10",
  internship_start_date: "2027-06-21",
  internship_end_date: "2027-09-04",
};

const EMPTY_HOLIDAY: Omit<CalendarDayRecord, "id"> = {
  date: "2027-05-01",
  name: "Emek ve Dayanışma Günü",
  day_type: "PUBLIC_HOLIDAY",
  is_half_day: false,
  is_workday_override: false,
  source: "Resmî Gazete",
};

function renderDayStatusBadge(d: CalendarDayRecord) {
  if (d.is_workday_override) {
    return <Badge variant="success">İş Günü (Özel)</Badge>;
  }
  if (d.is_half_day) {
    return <Badge variant="warning">Yarım Gün (1 İş Günü)</Badge>;
  }
  return <Badge variant="outline">Tam Tatil (0)</Badge>;
}

export function AcademicCalendarPage() {
  const qc = useQueryClient();
  const periodsQuery = useQuery({
    queryKey: ["academic-periods"],
    queryFn: () => adminApi.listAcademicPeriods(),
  });
  const daysQuery = useQuery({
    queryKey: ["calendar-days"],
    queryFn: () => adminApi.listCalendarDays(),
  });

  const [newPeriod, setNewPeriod] = useState<AcademicPeriodRecord>(EMPTY_PERIOD);
  const [editingPeriod, setEditingPeriod] = useState<AcademicPeriodRecord | null>(null);
  const [deletePeriodTarget, setDeletePeriodTarget] = useState<AcademicPeriodRecord | null>(null);

  const [newHoliday, setNewHoliday] = useState<Omit<CalendarDayRecord, "id">>(EMPTY_HOLIDAY);
  const [editingDay, setEditingDay] = useState<CalendarDayRecord | null>(null);
  const [deleteDayTarget, setDeleteDayTarget] = useState<CalendarDayRecord | null>(null);

  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const createPeriodMutation = useMutation({
    mutationFn: (payload: AcademicPeriodRecord) => adminApi.createAcademicPeriod(payload),
    onSuccess: async (_, payload) => {
      setNewPeriod(EMPTY_PERIOD);
      setMsg(`${payload.id} akademik dönemi eklendi.`);
      await qc.invalidateQueries({ queryKey: ["academic-periods"] });
    },
    onError: (e) => setErr(formatApiError(e)),
  });

  const updatePeriodMutation = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<Omit<AcademicPeriodRecord, "id">> }) =>
      adminApi.updateAcademicPeriod(id, data),
    onSuccess: async (_, vars) => {
      setMsg(`${vars.id} akademik dönemi güncellendi.`);
      setEditingPeriod(null);
      await qc.invalidateQueries({ queryKey: ["academic-periods"] });
    },
    onError: (e) => setErr(formatApiError(e)),
  });

  const deletePeriodMutation = useMutation({
    mutationFn: (id: string) => adminApi.deleteAcademicPeriod(id),
    onSuccess: async (_, id) => {
      setMsg(`${id} dönemi silindi.`);
      setDeletePeriodTarget(null);
      await qc.invalidateQueries({ queryKey: ["academic-periods"] });
    },
    onError: (e) => setErr(formatApiError(e)),
  });

  const createDayMutation = useMutation({
    mutationFn: (payload: Omit<CalendarDayRecord, "id">) => adminApi.createCalendarDay(payload),
    onSuccess: async (_, payload) => {
      setMsg(`${payload.date} tatil kaydı eklendi.`);
      await qc.invalidateQueries({ queryKey: ["calendar-days"] });
    },
    onError: (e) => setErr(formatApiError(e)),
  });

  const updateDayMutation = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<Omit<CalendarDayRecord, "id">> }) =>
      adminApi.updateCalendarDay(id, data),
    onSuccess: async (_, vars) => {
      setMsg(`${vars.data.date ?? ""} tatil kaydı güncellendi.`.trim());
      setEditingDay(null);
      await qc.invalidateQueries({ queryKey: ["calendar-days"] });
    },
    onError: (e) => setErr(formatApiError(e)),
  });

  const deleteDayMutation = useMutation({
    mutationFn: (day: CalendarDayRecord) => adminApi.deleteCalendarDay(day.id),
    onSuccess: async (_, day) => {
      setMsg(`${day.date} tatil kaydı silindi.`);
      setDeleteDayTarget(null);
      await qc.invalidateQueries({ queryKey: ["calendar-days"] });
    },
    onError: (e) => setErr(formatApiError(e)),
  });

  const handleAddPeriod = () => {
    setErr(null);
    setMsg(null);
    const id =
      newPeriod.id.trim() || `Y${newPeriod.academic_year_index}_${newPeriod.period_type}`;
    if (!newPeriod.academic_year.trim()) {
      setErr("Akademik yıl alanı zorunludur.");
      return;
    }
    createPeriodMutation.mutate({ ...newPeriod, id });
  };

  const handleSavePeriodEdit = () => {
    if (!editingPeriod) return;
    setErr(null);
    setMsg(null);
    const { id, ...rest } = editingPeriod;
    updatePeriodMutation.mutate({ id, data: rest });
  };

  const handleAddHoliday = () => {
    setErr(null);
    setMsg(null);
    if (!newHoliday.date.trim() || !newHoliday.name.trim() || !newHoliday.source.trim()) {
      setErr("Tarih, tatil adı ve kaynak alanları zorunludur.");
      return;
    }
    createDayMutation.mutate({
      ...newHoliday,
      name: newHoliday.name.trim(),
      source: newHoliday.source.trim(),
    });
  };

  const handleSaveDayEdit = () => {
    if (!editingDay) return;
    setErr(null);
    setMsg(null);
    const { id, ...rest } = editingDay;
    updateDayMutation.mutate({ id, data: rest });
  };

  return (
    <div className="space-y-6">
      {msg && <Alert variant="success">{msg}</Alert>}
      {err && <Alert variant="danger">{err}</Alert>}

      <Card>
        <CardHeader>
          <CardTitle>Akademik Staj Dönem Pencereleri</CardTitle>
          <CardDescription>
            Öğrenci tarih doğrulama ve uygun dönem eşleşmeleri bu dönem kayıtlarını kullanır.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid gap-3 rounded-lg border bg-slate-50 p-3 md:grid-cols-4">
            <div>
              <Label>Dönem ID (opsiyonel)</Label>
              <Input
                placeholder="Örn: Y2_SUM"
                value={newPeriod.id}
                onChange={(e) => setNewPeriod({ ...newPeriod, id: e.target.value })}
              />
            </div>
            <div>
              <Label>Akademik Yıl</Label>
              <Input
                value={newPeriod.academic_year}
                onChange={(e) => setNewPeriod({ ...newPeriod, academic_year: e.target.value })}
              />
            </div>
            <div>
              <Label>Sınıf / Yıl İndeksi</Label>
              <Input
                type="number"
                min={1}
                max={10}
                value={newPeriod.academic_year_index}
                onChange={(e) =>
                  setNewPeriod({ ...newPeriod, academic_year_index: Number(e.target.value) })
                }
              />
            </div>
            <div>
              <Label>Dönem Tipi</Label>
              <Select
                value={newPeriod.period_type}
                onChange={(e) =>
                  setNewPeriod({
                    ...newPeriod,
                    period_type: e.target.value as AcademicPeriodRecord["period_type"],
                  })
                }
              >
                <option value="SEM">SEM (Sömestr)</option>
                <option value="SUM">SUM (Yaz)</option>
              </Select>
            </div>
            <div>
              <Label>Dönem Başlangıç</Label>
              <Input
                type="date"
                value={newPeriod.start_date}
                onChange={(e) => setNewPeriod({ ...newPeriod, start_date: e.target.value })}
              />
            </div>
            <div>
              <Label>Dönem Bitiş</Label>
              <Input
                type="date"
                value={newPeriod.end_date}
                onChange={(e) => setNewPeriod({ ...newPeriod, end_date: e.target.value })}
              />
            </div>
            <div>
              <Label>Staj Başlangıç</Label>
              <Input
                type="date"
                value={newPeriod.internship_start_date}
                onChange={(e) =>
                  setNewPeriod({ ...newPeriod, internship_start_date: e.target.value })
                }
              />
            </div>
            <div>
              <Label>Staj Bitiş</Label>
              <Input
                type="date"
                value={newPeriod.internship_end_date}
                onChange={(e) =>
                  setNewPeriod({ ...newPeriod, internship_end_date: e.target.value })
                }
              />
            </div>
            <div className="md:col-span-4 flex justify-end">
              <Button disabled={createPeriodMutation.isPending} onClick={handleAddPeriod}>
                <Plus className="h-4 w-4" />
                {createPeriodMutation.isPending ? "Ekleniyor..." : "Dönem Ekle"}
              </Button>
            </div>
          </div>

          <Table>
            <thead>
              <tr className="border-b text-left text-xs text-slate-500">
                <th className="py-2 pr-3">Dönem ID</th>
                <th className="py-2 pr-3">Akademik Yıl</th>
                <th className="py-2 pr-3">Tip</th>
                <th className="py-2 pr-3">Resmî Staj Aralığı</th>
                <th className="py-2 text-right">İşlemler</th>
              </tr>
            </thead>
            <tbody>
              {(periodsQuery.data ?? []).map((p) => (
                <tr key={p.id} className="border-b last:border-none">
                  <td className="py-2 pr-3 font-mono text-xs font-semibold">{p.id}</td>
                  <td className="py-2 pr-3 text-xs">
                    {p.academic_year} (Y{p.academic_year_index})
                  </td>
                  <td className="py-2 pr-3">
                    <Badge variant={p.period_type === "SUM" ? "success" : "info"}>
                      {p.period_type}
                    </Badge>
                  </td>
                  <td className="py-2 pr-3 text-xs">
                    {p.internship_start_date} → {p.internship_end_date}
                  </td>
                  <td className="flex justify-end gap-1 py-2">
                    <Button
                      variant="ghost"
                      size="sm"
                      aria-label={`${p.id} dönemini düzenle`}
                      title="Dönemi düzenle"
                      onClick={() => setEditingPeriod({ ...p })}
                    >
                      <Pencil className="h-3.5 w-3.5 text-slate-600" />
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      aria-label={`${p.id} dönemini sil`}
                      title="Dönemi sil"
                      disabled={deletePeriodMutation.isPending}
                      onClick={() => setDeletePeriodTarget(p)}
                    >
                      <Trash2 className="h-4 w-4 text-red-600" />
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </Table>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Resmî / Dinî / İdari Tatil Takvimi</CardTitle>
          <CardDescription>
            Arefe ve 28 Ekim gibi yarım gün tatillerin veya özel olarak işaretlenen günlerin iş günü sayılıp sayılmayacağı buradan yönetilir.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid gap-3 rounded-lg border bg-slate-50 p-3 md:grid-cols-6">
            <div>
              <Label>Tarih</Label>
              <Input
                type="date"
                value={newHoliday.date}
                onChange={(e) => setNewHoliday({ ...newHoliday, date: e.target.value })}
              />
            </div>
            <div>
              <Label>Tatil Adı</Label>
              <Input
                value={newHoliday.name}
                onChange={(e) => setNewHoliday({ ...newHoliday, name: e.target.value })}
              />
            </div>
            <div>
              <Label>Tür</Label>
              <Select
                value={newHoliday.day_type}
                onChange={(e) =>
                  setNewHoliday({
                    ...newHoliday,
                    day_type: e.target.value as CalendarDayRecord["day_type"],
                  })
                }
              >
                <option value="PUBLIC_HOLIDAY">Resmî Tatil</option>
                <option value="RELIGIOUS_HOLIDAY">Dinî Bayram</option>
                <option value="UNIVERSITY_ADMIN_HOLIDAY">Üniversite İdari Tatili</option>
              </Select>
            </div>
            <div>
              <Label>Kaynak</Label>
              <Input
                value={newHoliday.source}
                onChange={(e) => setNewHoliday({ ...newHoliday, source: e.target.value })}
              />
            </div>
            <div className="flex flex-col justify-center gap-2">
              <div className="flex items-center gap-2">
                <Switch
                  checked={newHoliday.is_half_day}
                  onCheckedChange={(v) => setNewHoliday({ ...newHoliday, is_half_day: v })}
                />
                <Label>Yarım Gün</Label>
              </div>
              <div className="flex items-center gap-2">
                <Switch
                  checked={newHoliday.is_workday_override}
                  onCheckedChange={(v) => setNewHoliday({ ...newHoliday, is_workday_override: v })}
                />
                <Label>İş Günü Olarak Say</Label>
              </div>
            </div>
            <div className="flex items-end">
              <Button
                className="w-full"
                disabled={createDayMutation.isPending}
                onClick={handleAddHoliday}
              >
                <Plus className="h-4 w-4" />
                {createDayMutation.isPending ? "Ekleniyor..." : "Tatil Ekle"}
              </Button>
            </div>
          </div>

          <Table>
            <thead>
              <tr className="border-b text-left text-xs text-slate-500">
                <th className="py-2 pr-3">Tarih</th>
                <th className="py-2 pr-3">Tatil</th>
                <th className="py-2 pr-3">Tür</th>
                <th className="py-2 pr-3">Yarım Gün / İş Günü</th>
                <th className="py-2 pr-3">Kaynak</th>
                <th className="py-2 text-right">İşlemler</th>
              </tr>
            </thead>
            <tbody>
              {(daysQuery.data ?? []).map((d) => (
                <tr key={d.id} className="border-b last:border-none">
                  <td className="py-2 pr-3 font-mono text-xs">{d.date}</td>
                  <td className="py-2 pr-3 font-medium">{d.name}</td>
                  <td className="py-2 pr-3 text-xs">{d.day_type}</td>
                  <td className="py-2 pr-3">{renderDayStatusBadge(d)}</td>
                  <td className="py-2 pr-3 text-xs text-slate-600">{d.source}</td>
                  <td className="flex justify-end gap-1 py-2">
                    <Button
                      variant="ghost"
                      size="sm"
                      aria-label={`${d.date} tatil kaydını düzenle`}
                      title="Tatil kaydını düzenle"
                      onClick={() => setEditingDay({ ...d })}
                    >
                      <Pencil className="h-3.5 w-3.5 text-slate-600" />
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      aria-label={`${d.date} tatil kaydını sil`}
                      title="Tatil kaydını sil"
                      disabled={deleteDayMutation.isPending}
                      onClick={() => setDeleteDayTarget(d)}
                    >
                      <Trash2 className="h-4 w-4 text-red-600" />
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </Table>
        </CardContent>
      </Card>

      <Dialog
        open={Boolean(editingPeriod)}
        onClose={() => setEditingPeriod(null)}
        title={`Dönem Düzenle (${editingPeriod?.id ?? ""})`}
      >
        {editingPeriod && (
          <div className="space-y-3">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <Label>Akademik Yıl</Label>
                <Input
                  value={editingPeriod.academic_year}
                  onChange={(e) =>
                    setEditingPeriod({ ...editingPeriod, academic_year: e.target.value })
                  }
                />
              </div>
              <div>
                <Label>Sınıf / Yıl İndeksi</Label>
                <Input
                  type="number"
                  min={1}
                  max={10}
                  value={editingPeriod.academic_year_index}
                  onChange={(e) =>
                    setEditingPeriod({
                      ...editingPeriod,
                      academic_year_index: Number(e.target.value),
                    })
                  }
                />
              </div>
              <div>
                <Label>Dönem Tipi</Label>
                <Select
                  value={editingPeriod.period_type}
                  onChange={(e) =>
                    setEditingPeriod({
                      ...editingPeriod,
                      period_type: e.target.value as AcademicPeriodRecord["period_type"],
                    })
                  }
                >
                  <option value="SEM">SEM</option>
                  <option value="SUM">SUM</option>
                </Select>
              </div>
              <div />
              <div>
                <Label>Dönem Başlangıç</Label>
                <Input
                  type="date"
                  value={editingPeriod.start_date}
                  onChange={(e) =>
                    setEditingPeriod({ ...editingPeriod, start_date: e.target.value })
                  }
                />
              </div>
              <div>
                <Label>Dönem Bitiş</Label>
                <Input
                  type="date"
                  value={editingPeriod.end_date}
                  onChange={(e) => setEditingPeriod({ ...editingPeriod, end_date: e.target.value })}
                />
              </div>
              <div>
                <Label>Staj Başlangıç</Label>
                <Input
                  type="date"
                  value={editingPeriod.internship_start_date}
                  onChange={(e) =>
                    setEditingPeriod({ ...editingPeriod, internship_start_date: e.target.value })
                  }
                />
              </div>
              <div>
                <Label>Staj Bitiş</Label>
                <Input
                  type="date"
                  value={editingPeriod.internship_end_date}
                  onChange={(e) =>
                    setEditingPeriod({ ...editingPeriod, internship_end_date: e.target.value })
                  }
                />
              </div>
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <Button variant="outline" onClick={() => setEditingPeriod(null)}>
                İptal
              </Button>
              <Button disabled={updatePeriodMutation.isPending} onClick={handleSavePeriodEdit}>
                {updatePeriodMutation.isPending ? "Kaydediliyor..." : "Kaydet"}
              </Button>
            </div>
          </div>
        )}
      </Dialog>

      <Dialog
        open={Boolean(editingDay)}
        onClose={() => setEditingDay(null)}
        title={`Tatil Günü Düzenle (${editingDay?.date ?? ""})`}
      >
        {editingDay && (
          <div className="space-y-3">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <Label>Tarih</Label>
                <Input
                  type="date"
                  value={editingDay.date}
                  onChange={(e) => setEditingDay({ ...editingDay, date: e.target.value })}
                />
              </div>
              <div>
                <Label>Tür</Label>
                <Select
                  value={editingDay.day_type}
                  onChange={(e) =>
                    setEditingDay({
                      ...editingDay,
                      day_type: e.target.value as CalendarDayRecord["day_type"],
                    })
                  }
                >
                  <option value="PUBLIC_HOLIDAY">Resmî Tatil</option>
                  <option value="RELIGIOUS_HOLIDAY">Dinî Bayram</option>
                  <option value="UNIVERSITY_ADMIN_HOLIDAY">Üniversite İdari Tatili</option>
                </Select>
              </div>
            </div>
            <div>
              <Label>Tatil Adı</Label>
              <Input
                value={editingDay.name}
                onChange={(e) => setEditingDay({ ...editingDay, name: e.target.value })}
              />
            </div>
            <div>
              <Label>Kaynak</Label>
              <Input
                value={editingDay.source}
                onChange={(e) => setEditingDay({ ...editingDay, source: e.target.value })}
              />
            </div>
            <div className="flex gap-6 pt-1">
              <div className="flex items-center gap-2">
                <Switch
                  checked={editingDay.is_half_day}
                  onCheckedChange={(v) => setEditingDay({ ...editingDay, is_half_day: v })}
                />
                <Label>Yarım Gün</Label>
              </div>
              <div className="flex items-center gap-2">
                <Switch
                  checked={editingDay.is_workday_override}
                  onCheckedChange={(v) => setEditingDay({ ...editingDay, is_workday_override: v })}
                />
                <Label>İş Günü Olarak Say</Label>
              </div>
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <Button variant="outline" onClick={() => setEditingDay(null)}>
                İptal
              </Button>
              <Button disabled={updateDayMutation.isPending} onClick={handleSaveDayEdit}>
                {updateDayMutation.isPending ? "Kaydediliyor..." : "Kaydet"}
              </Button>
            </div>
          </div>
        )}
      </Dialog>

      <Dialog
        open={Boolean(deletePeriodTarget)}
        onClose={() => setDeletePeriodTarget(null)}
        title={`Akademik Dönemi Sil (${deletePeriodTarget?.id ?? ""})`}
      >
        <div className="space-y-4">
          <Alert variant="danger">
            <strong>{deletePeriodTarget?.id}</strong> ({deletePeriodTarget?.academic_year}) dönemi kalıcı olarak silinecektir.
          </Alert>
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setDeletePeriodTarget(null)}>
              İptal
            </Button>
            <Button
              variant="destructive"
              disabled={deletePeriodMutation.isPending}
              onClick={() => {
                if (!deletePeriodTarget) return;
                setErr(null);
                setMsg(null);
                deletePeriodMutation.mutate(deletePeriodTarget.id);
              }}
            >
              {deletePeriodMutation.isPending ? "Siliniyor..." : "Silmeyi Onayla"}
            </Button>
          </div>
        </div>
      </Dialog>

      <Dialog
        open={Boolean(deleteDayTarget)}
        onClose={() => setDeleteDayTarget(null)}
        title={`Tatil Kaydını Sil (${deleteDayTarget?.date ?? ""})`}
      >
        <div className="space-y-4">
          <Alert variant="danger">
            <strong>{deleteDayTarget?.name}</strong> ({deleteDayTarget?.date}) kaydı kalıcı olarak silinecektir.
          </Alert>
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setDeleteDayTarget(null)}>
              İptal
            </Button>
            <Button
              variant="destructive"
              disabled={deleteDayMutation.isPending}
              onClick={() => {
                if (!deleteDayTarget) return;
                setErr(null);
                setMsg(null);
                deleteDayMutation.mutate(deleteDayTarget);
              }}
            >
              {deleteDayMutation.isPending ? "Siliniyor..." : "Silmeyi Onayla"}
            </Button>
          </div>
        </div>
      </Dialog>
    </div>
  );
}
