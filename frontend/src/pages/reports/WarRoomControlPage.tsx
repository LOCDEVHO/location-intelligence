import React, { useEffect, useState } from 'react';
import { Calendar, CheckCircle2, Filter, Layers, Search, Send } from 'lucide-react';
import apiClient from '../../api/client';

interface CandidateStore {
  cabang: string;
  kdtk: string;
  nama_toko: string;
  tgl_go: string | null;
  tipe_toko: string;
  domain: string;
  spdrab: number;
  spd: number;
  pnl: number | null;
}

interface SessionBranch {
  id: number;
  cabang: string;
  status: string;
  released_at: string | null;
}

interface WarRoomSession {
  id: number;
  publish_date: string;
  region: string;
  periode_spd_monthly: string;
  periode_pnl: string;
  branches: SessionBranch[];
}

const fmtNum = (val: number | null | undefined) => {
  if (val === null || val === undefined) return '-';
  return Math.round(val).toLocaleString('id-ID');
};

export const WarRoomControlPage: React.FC = () => {
  const [regions, setRegions] = useState<string[]>([]);
  const [spdOptions, setSpdOptions] = useState<string[]>([]);
  const [pnlOptions, setPnlOptions] = useState<string[]>([]);

  const [region, setRegion] = useState('');
  const [publishDate, setPublishDate] = useState(new Date().toISOString().slice(0, 10));
  const [periodeSpd, setPeriodeSpd] = useState('');
  const [periodePnl, setPeriodePnl] = useState('');

  const [candidates, setCandidates] = useState<CandidateStore[]>([]);
  const [selectedKdtks, setSelectedKdtks] = useState<string[]>([]);
  const [searchTerm, setSearchTerm] = useState('');

  const [sessions, setSessions] = useState<WarRoomSession[]>([]);
  const [loadingCandidates, setLoadingCandidates] = useState(false);
  const [publishing, setPublishing] = useState(false);
  const [banner, setBanner] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const loadInitial = async () => {
    try {
      const [optRes, sesRes] = await Promise.all([
        apiClient.get('/war-room/setup-options/'),
        apiClient.get('/war-room/sessions/'),
      ]);
      const opt = optRes.data;
      setRegions(opt.regions || []);
      setSpdOptions(opt.periode_spd_options || []);
      setPnlOptions(opt.periode_pnl_options || []);
      if (opt.regions?.length) setRegion((prev) => prev || opt.regions[0]);
      if (opt.periode_spd_options?.length) setPeriodeSpd((prev) => prev || opt.periode_spd_options[0]);
      if (opt.periode_pnl_options?.length) setPeriodePnl((prev) => prev || opt.periode_pnl_options[0]);
      setSessions(sesRes.data?.results || []);
    } catch {
      setBanner({ type: 'error', text: 'Gagal memuat konfigurasi War Room.' });
    }
  };

  useEffect(() => {
    loadInitial();
  }, []);

  const handleLoadCandidates = async () => {
    if (!region || !periodeSpd || !periodePnl) return;
    setLoadingCandidates(true);
    setBanner(null);
    try {
      const { data } = await apiClient.get('/war-room/candidates/', {
        params: {
          region,
          periode_spd_monthly: periodeSpd,
          periode_pnl: periodePnl,
        },
      });
      setCandidates(data.results || []);
      setSelectedKdtks([]);
    } catch {
      setBanner({ type: 'error', text: 'Gagal memuat kandidat toko.' });
    } finally {
      setLoadingCandidates(false);
    }
  };

  const toggleKdtk = (kdtk: string) => {
    setSelectedKdtks((prev) =>
      prev.includes(kdtk) ? prev.filter((k) => k !== kdtk) : [...prev, kdtk]
    );
  };

  const handlePublish = async () => {
    if (selectedKdtks.length === 0) {
      setBanner({ type: 'error', text: 'Pilih minimal 1 toko (kolom Pick) sebelum Publish.' });
      return;
    }
    setPublishing(true);
    setBanner(null);
    try {
      await apiClient.post('/war-room/sessions/', {
        publish_date: publishDate,
        region,
        periode_spd_monthly: periodeSpd,
        periode_pnl: periodePnl,
        kdtks: selectedKdtks,
      });
      setBanner({
        type: 'success',
        text: `Berhasil publish sesi War Room ${region} (${publishDate}) dengan ${selectedKdtks.length} toko.`,
      });
      setSelectedKdtks([]);
      await loadInitial();
    } catch {
      setBanner({ type: 'error', text: 'Gagal melakukan publish sesi War Room.' });
    } finally {
      setPublishing(false);
    }
  };

  const filteredCandidates = candidates.filter((c) => {
    const q = searchTerm.trim().toLowerCase();
    if (!q) return true;
    return (
      c.kdtk.toLowerCase().includes(q) ||
      c.nama_toko.toLowerCase().includes(q) ||
      c.cabang.toLowerCase().includes(q)
    );
  });

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 md:p-5 shadow-xs">
        <div className="flex items-start gap-3">
          <div className="p-2.5 rounded-xl bg-brand-blue/10 text-brand-blue shrink-0">
            <Layers className="w-5 h-5" />
          </div>
          <div>
            <h1 className="text-lg md:text-xl font-extrabold text-slate-900 tracking-tight">
              Control War Room Store List
            </h1>
            <p className="text-xs text-slate-500 mt-0.5">
              Pengaturan sesi mingguan per Region, pemilihan toko (Pick), dan publish daftar input cabang.
            </p>
          </div>
        </div>
      </div>

      {banner && (
        <div
          className={`rounded-xl border px-4 py-3 text-xs font-semibold ${
            banner.type === 'success'
              ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
              : 'bg-red-50 border-red-200 text-red-700'
          }`}
        >
          {banner.text}
        </div>
      )}

      {/* Section Set Up */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 md:p-5 shadow-xs space-y-4">
        <div className="flex items-center gap-2 text-sm font-bold text-slate-800">
          <Filter className="w-4 h-4 text-brand-blue" />
          <span>Section Set Up</span>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          <div>
            <label className="block text-[11px] font-bold text-slate-500 uppercase mb-1">Region</label>
            <select
              value={region}
              onChange={(e) => setRegion(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs bg-white focus:border-brand-blue focus:outline-hidden"
            >
              {regions.map((r) => (
                <option key={r} value={r}>{r}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-[11px] font-bold text-slate-500 uppercase mb-1">Tanggal War Room</label>
            <div className="relative">
              <input
                type="date"
                value={publishDate}
                onChange={(e) => setPublishDate(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs bg-white focus:border-brand-blue focus:outline-hidden"
              />
            </div>
          </div>
          <div>
            <label className="block text-[11px] font-bold text-slate-500 uppercase mb-1">Periode SPD</label>
            <select
              value={periodeSpd}
              onChange={(e) => setPeriodeSpd(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs bg-white focus:border-brand-blue focus:outline-hidden"
            >
              {spdOptions.map((p) => (
                <option key={p} value={p}>{p}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-[11px] font-bold text-slate-500 uppercase mb-1">Periode PNL</label>
            <select
              value={periodePnl}
              onChange={(e) => setPeriodePnl(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs bg-white focus:border-brand-blue focus:outline-hidden"
            >
              {pnlOptions.map((p) => (
                <option key={p} value={p}>{p}</option>
              ))}
            </select>
          </div>
        </div>
        <div className="flex justify-end">
          <button
            type="button"
            onClick={handleLoadCandidates}
            disabled={loadingCandidates}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-brand-blue text-white text-xs font-bold hover:bg-blue-700 disabled:opacity-50 cursor-pointer"
          >
            <Calendar className="w-3.5 h-3.5" />
            {loadingCandidates ? 'Memuat...' : 'Set & Muat Kandidat Toko'}
          </button>
        </div>
      </div>

      {/* Table Kandidat Toko */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 md:p-5 shadow-xs space-y-3">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <h2 className="text-sm font-bold text-slate-800">
            Table War Room Store List ({selectedKdtks.length} dipilih)
          </h2>
          <div className="flex items-center gap-2">
            <div className="relative">
              <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                placeholder="Cari KDTK / Nama / Cabang..."
                className="pl-8 pr-3 py-1.5 rounded-lg border border-slate-300 text-xs focus:border-brand-blue focus:outline-hidden w-56"
              />
            </div>
            <button
              type="button"
              onClick={handlePublish}
              disabled={publishing || selectedKdtks.length === 0}
              className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-emerald-600 text-white text-xs font-bold hover:bg-emerald-700 disabled:opacity-50 cursor-pointer"
            >
              <Send className="w-3.5 h-3.5" />
              {publishing ? 'Publishing...' : 'Publish Session'}
            </button>
          </div>
        </div>

        <div className="overflow-x-auto max-h-96 border border-slate-200 rounded-lg">
          <table className="w-full text-xs border-collapse">
            <thead className="bg-slate-50 sticky top-0 z-10">
              <tr className="text-left text-slate-600 border-b border-slate-200">
                <th className="px-3 py-2 font-bold">CAB</th>
                <th className="px-3 py-2 font-bold">KDTK</th>
                <th className="px-3 py-2 font-bold">NAMA TOKO</th>
                <th className="px-3 py-2 font-bold">TGL GO</th>
                <th className="px-3 py-2 font-bold text-right">SPDRAB</th>
                <th className="px-3 py-2 font-bold text-right">SPD</th>
                <th className="px-3 py-2 font-bold text-right">PNL</th>
                <th className="px-3 py-2 font-bold text-center">PICK</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filteredCandidates.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-3 py-6 text-center text-slate-400">
                    Klik "Set & Muat Kandidat Toko" untuk menampilkan daftar toko.
                  </td>
                </tr>
              ) : (
                filteredCandidates.slice(0, 200).map((c) => {
                  const checked = selectedKdtks.includes(c.kdtk);
                  return (
                    <tr
                      key={c.kdtk}
                      onClick={() => toggleKdtk(c.kdtk)}
                      className={`cursor-pointer hover:bg-slate-50 ${checked ? 'bg-blue-50/60' : ''}`}
                    >
                      <td className="px-3 py-2 font-semibold">{c.cabang}</td>
                      <td className="px-3 py-2 font-bold text-brand-blue">{c.kdtk}</td>
                      <td className="px-3 py-2">{c.nama_toko}</td>
                      <td className="px-3 py-2 text-slate-500">{c.tgl_go || '-'}</td>
                      <td className="px-3 py-2 text-right tabular-nums">{fmtNum(c.spdrab)}</td>
                      <td className="px-3 py-2 text-right tabular-nums">{fmtNum(c.spd)}</td>
                      <td
                        className={`px-3 py-2 text-right tabular-nums font-semibold ${
                          (c.pnl ?? 0) < 0 ? 'text-red-600' : 'text-emerald-700'
                        }`}
                      >
                        {fmtNum(c.pnl)}
                      </td>
                      <td className="px-3 py-2 text-center">
                        <input
                          type="checkbox"
                          checked={checked}
                          onChange={() => {}}
                          className="w-4 h-4 rounded border-slate-300 text-brand-blue"
                        />
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Recap Session */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 md:p-5 shadow-xs space-y-3">
        <div className="flex items-center gap-2 text-sm font-bold text-slate-800">
          <CheckCircle2 className="w-4 h-4 text-emerald-600" />
          <span>Recap Session</span>
        </div>
        <div className="overflow-x-auto border border-slate-200 rounded-lg">
          <table className="w-full text-xs border-collapse">
            <thead className="bg-slate-50">
              <tr className="text-left text-slate-600 border-b border-slate-200">
                <th className="px-3 py-2 font-bold">TANGGAL WAR ROOM</th>
                <th className="px-3 py-2 font-bold">REGION</th>
                <th className="px-3 py-2 font-bold">PERIODE SPD</th>
                <th className="px-3 py-2 font-bold">PERIODE PNL</th>
                <th className="px-3 py-2 font-bold">CABANG</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {sessions.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-3 py-5 text-center text-slate-400">
                    Belum ada sesi War Room yang dipublikasikan.
                  </td>
                </tr>
              ) : (
                sessions.map((s) => (
                  <tr key={s.id} className="hover:bg-slate-50">
                    <td className="px-3 py-2 font-bold">{s.publish_date}</td>
                    <td className="px-3 py-2">
                      <span className="px-2 py-0.5 rounded-full bg-blue-50 text-brand-blue font-bold text-[10px]">
                        {s.region}
                      </span>
                    </td>
                    <td className="px-3 py-2 text-slate-600">{s.periode_spd_monthly}</td>
                    <td className="px-3 py-2 text-slate-600">{s.periode_pnl}</td>
                    <td className="px-3 py-2 text-slate-600">
                      {s.branches.map((b) => b.cabang).join(', ')}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
