import { fmtAccounting as fmtNum } from '../../utils/formatters';
import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { CheckCircle2, ClipboardList, Info, RotateCcw, Trash2, Upload } from 'lucide-react';
import apiClient from '../../api/client';
import { useAuth } from '../../context/AuthContext';

interface ActiveSession {
  id: number;
  publish_date: string;
  region: string;
  periode_spd_monthly: string;
  periode_pnl: string;
}

interface WarRoomStoreItem {
  id: number;
  cabang: string;
  kdtk: string;
  nama_toko: string;
  tgl_go: string | null;
  spdrab: number | null;
  spd: number | null;
  pnl: number | null;
  status: 'NOT_SUBMITTED' | 'SUBMITTED';
}


export const WarRoomStoreListPage: React.FC = () => {
  const navigate = useNavigate();
  const { user } = useAuth();
  const isSuperadmin = Boolean(user?.is_superadmin);
  const [deletingId, setDeletingId] = useState<number | null>(null);
  const [session, setSession] = useState<ActiveSession | null>(null);
  const [stores, setStores] = useState<WarRoomStoreItem[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchActive = async () => {
      try {
        const { data } = await apiClient.get('/war-room/active-stores/');
        setSession(data.session || null);
        setStores(data.stores || []);
      } finally {
        setLoading(false);
      }
    };
    fetchActive();
  }, []);


  const handleResetStore = async (store: WarRoomStoreItem) => {
    if (!window.confirm(`Reset seluruh inputan upload untuk toko ${store.kdtk}?`)) return;
    try {
      await apiClient.post(`/war-room/stores/${store.id}/reset/`);
      window.location.reload();
    } catch (err) {
      console.error('Gagal mereset toko:', err);
      alert('Gagal mereset data toko.');
    }
  };

  const handleDeleteStore = async (store: WarRoomStoreItem) => {
    const ok = window.confirm(
      `Hapus toko ${store.kdtk} - ${store.nama_toko} dari daftar War Room ini?`
    );
    if (!ok) return;

    setDeletingId(store.id);
    try {
      await apiClient.delete(`/war-room/stores/${store.id}/`);
      setStores((prev) => prev.filter((item) => item.id !== store.id));
    } catch {
      window.alert('Gagal menghapus toko dari sesi War Room.');
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <div className="space-y-5">
      <div className="bg-white rounded-xl border border-slate-200 p-4 md:p-5 shadow-xs flex items-start gap-3">
        <div className="p-2.5 rounded-xl bg-brand-blue/10 text-brand-blue shrink-0">
          <ClipboardList className="w-5 h-5" />
        </div>
        <div>
          <h1 className="text-lg md:text-xl font-extrabold text-slate-900 tracking-tight">
            War Room Store List
          </h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Daftar toko terpilih untuk sesi War Room aktif yang memerlukan input foto dan evaluasi cabang.
          </p>
        </div>
      </div>

      {loading ? (
        <div className="bg-white rounded-xl border border-slate-200 p-8 text-center text-xs text-slate-500">
          Memuat daftar toko War Room...
        </div>
      ) : !session ? (
        <div className="bg-blue-50 border border-blue-200 rounded-xl p-5 flex items-start gap-3 text-blue-900">
          <Info className="w-5 h-5 shrink-0 mt-0.5" />
          <div className="text-xs">
            <p className="font-bold">Belum ada sesi War Room aktif.</p>
            <p className="mt-0.5 text-blue-800">
              Admin/Superadmin belum mempublikasikan sesi War Room minggu ini.
            </p>
          </div>
        </div>
      ) : stores.length === 0 ? (
        <div className="bg-blue-50 border border-blue-200 rounded-xl p-5 flex items-start gap-3 text-blue-900">
          <Info className="w-5 h-5 shrink-0 mt-0.5" />
          <div className="text-xs">
            <p className="font-bold">
              Sesi War Room Aktif: {session.publish_date} ({session.region})
            </p>
            <p className="mt-0.5 text-blue-800">
              Cabang Anda tidak termasuk dalam daftar input minggu ini.
            </p>
          </div>
        </div>
      ) : (
        <div className="bg-white rounded-xl border border-slate-200 p-4 md:p-5 shadow-xs space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-bold text-slate-800">
              Sesi Aktif: {session.publish_date} ({session.region})
            </h2>
            <span className="px-2.5 py-1 rounded-full bg-emerald-50 text-emerald-700 font-bold text-[11px]">
              {stores.filter((s) => s.status === 'SUBMITTED').length} / {stores.length} DONE
            </span>
          </div>

          <div className="overflow-x-auto border border-slate-200 rounded-lg">
            <table className="w-full text-xs border-collapse">
              <thead className="bg-slate-50">
                <tr className="text-left text-slate-600 border-b border-slate-200">
                  <th className="px-3 py-2 font-bold">CAB</th>
                  <th className="px-3 py-2 font-bold">KDTK</th>
                  <th className="px-3 py-2 font-bold">NAMA TOKO</th>
                  <th className="px-3 py-2 font-bold">TGL GO</th>
                  <th className="px-3 py-2 font-bold text-right">SPDRAB</th>
                  <th className="px-3 py-2 font-bold text-right">SPD</th>
                  <th className="px-3 py-2 font-bold text-right">PNL</th>
                  <th className="px-3 py-2 font-bold text-center">ACTION</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {stores.map((s) => (
                  <tr key={s.id} className="hover:bg-slate-50">
                    <td className="px-3 py-2 font-semibold">{s.cabang}</td>
                    <td className="px-3 py-2 font-bold text-brand-blue">{s.kdtk}</td>
                    <td className="px-3 py-2">{s.nama_toko}</td>
                    <td className="px-3 py-2 text-slate-500">{s.tgl_go || '-'}</td>
                    <td className="px-3 py-2 text-right tabular-nums">{fmtNum(s.spdrab)}</td>
                    <td className="px-3 py-2 text-right tabular-nums">{fmtNum(s.spd)}</td>
                    <td
                      className={`px-3 py-2 text-right tabular-nums font-semibold ${
                        (s.pnl ?? 0) < 0 ? 'text-red-600' : 'text-emerald-700'
                      }`}
                    >
                      {fmtNum(s.pnl)}
                    </td>
                    <td className="px-3 py-2 text-center whitespace-nowrap">
                      <div className="inline-flex items-center justify-center gap-1.5">
                        <button
                          type="button"
                          title={s.status === 'SUBMITTED' ? 'Sudah diupload (Edit)' : 'Upload Data'}
                          onClick={() => navigate(`/reports/war-room/stores/${s.id}/upload`)}
                          className={`inline-flex items-center justify-center p-1.5 rounded-lg transition cursor-pointer ${
                            s.status === 'SUBMITTED'
                              ? 'border border-emerald-500 text-emerald-700 hover:bg-emerald-50'
                              : 'bg-brand-blue text-white hover:bg-blue-700'
                          }`}
                        >
                          {s.status === 'SUBMITTED' ? (
                            <CheckCircle2 className="w-3.5 h-3.5" />
                          ) : (
                            <Upload className="w-3.5 h-3.5" />
                          )}
                        </button>
                        {isSuperadmin && (
                          <>
                            <button
                              type="button"
                              onClick={() => handleResetStore(s)}
                              title="Reset Inputan Toko"
                              className="inline-flex items-center justify-center p-1.5 rounded-lg border border-amber-200 bg-amber-50 text-amber-700 hover:bg-amber-100 transition cursor-pointer"
                            >
                              <RotateCcw className="w-3.5 h-3.5" />
                            </button>
                            <button
                              type="button"
                              title="Hapus Toko"
                              disabled={deletingId === s.id}
                              onClick={() => handleDeleteStore(s)}
                              className="inline-flex items-center justify-center p-1.5 rounded-lg border border-red-200 bg-red-50 text-red-700 hover:bg-red-100 transition cursor-pointer disabled:opacity-50"
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                            </button>
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
