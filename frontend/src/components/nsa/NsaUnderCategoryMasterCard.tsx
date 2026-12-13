import React, { useState } from 'react';
import { Check, Pencil, Trash2, X } from 'lucide-react';

export interface UnderCategoryItem {
  id: number;
  name: string;
  is_active: boolean;
}

interface Props {
  categories: UnderCategoryItem[];
  onCreate: (name: string) => Promise<void> | void;
  onUpdate: (cat: UnderCategoryItem, payload: { name?: string; is_active?: boolean }) => Promise<void> | void;
  onDelete: (cat: UnderCategoryItem) => Promise<void> | void;
}

export const NsaUnderCategoryMasterCard: React.FC<Props> = ({
  categories,
  onCreate,
  onUpdate,
  onDelete,
}) => {
  const [name, setName] = useState('');
  const [saving, setSaving] = useState(false);

  const [editingId, setEditingId] = useState<number | null>(null);
  const [editName, setEditName] = useState('');
  const [updatingId, setUpdatingId] = useState<number | null>(null);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = name.trim();
    if (!trimmed) return;
    setSaving(true);
    try {
      await onCreate(trimmed);
      setName('');
    } finally {
      setSaving(false);
    }
  };

  const startEdit = (cat: UnderCategoryItem) => {
    setEditingId(cat.id);
    setEditName(cat.name);
  };

  const cancelEdit = () => {
    setEditingId(null);
    setEditName('');
  };

  const saveEdit = async (cat: UnderCategoryItem) => {
    const trimmed = editName.trim();
    if (!trimmed) return;
    setUpdatingId(cat.id);
    try {
      await onUpdate(cat, { name: trimmed });
      setEditingId(null);
    } finally {
      setUpdatingId(null);
    }
  };

  return (
    <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
      <div className="px-4 py-3.5 border-b border-slate-200 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
        <h2 className="text-sm md:text-base font-extrabold text-slate-900">
          Master Kategori Penyebab Under
        </h2>
        <form onSubmit={handleAdd} className="flex items-center gap-2">
          <input
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Nama kategori baru..."
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
          />
          <button
            type="submit"
            disabled={saving}
            className="px-3 py-1.5 rounded-lg text-xs font-bold bg-brand-blue text-white hover:opacity-95 disabled:opacity-50 cursor-pointer"
          >
            Tambah
          </button>
        </form>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-xs border-collapse">
          <thead>
            <tr className="bg-slate-900 text-white text-[10px] font-bold uppercase tracking-wider">
              <th className="px-4 py-3 text-left">Nama Kategori</th>
              <th className="w-28 px-4 py-3 text-center">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {categories.length === 0 ? (
              <tr>
                <td colSpan={2} className="px-4 py-8 text-center text-slate-400">
                  Belum ada kategori penyebab under.
                </td>
              </tr>
            ) : (
              categories.map((c) => {
                const isEditing = editingId === c.id;
                const isBusy = updatingId === c.id;
                return (
                  <tr key={c.id} className="hover:bg-slate-50 align-middle">
                    <td className="px-4 py-3 font-medium text-slate-800">
                      {isEditing ? (
                        <input
                          type="text"
                          value={editName}
                          onChange={(e) => setEditName(e.target.value)}
                          className="w-full max-w-sm rounded-lg border border-slate-300 px-2.5 py-1 text-xs"
                        />
                      ) : (
                        c.name
                      )}
                    </td>
                    <td className="w-28 px-4 py-3">
                      <div className="flex items-center justify-center gap-2">
                        {isEditing ? (
                          <>
                            <button
                              type="button"
                              onClick={() => saveEdit(c)}
                              disabled={isBusy}
                              title="Simpan Perubahan"
                              aria-label="Simpan Perubahan"
                              className="p-1.5 rounded-lg border border-emerald-200 text-emerald-700 hover:bg-emerald-50 disabled:opacity-50 cursor-pointer"
                            >
                              <Check className="w-3.5 h-3.5" />
                            </button>
                            <button
                              type="button"
                              onClick={cancelEdit}
                              disabled={isBusy}
                              title="Batal"
                              aria-label="Batal"
                              className="p-1.5 rounded-lg border border-slate-200 text-slate-600 hover:bg-slate-100 disabled:opacity-50 cursor-pointer"
                            >
                              <X className="w-3.5 h-3.5" />
                            </button>
                          </>
                        ) : (
                          <>
                            <button
                              type="button"
                              onClick={() => startEdit(c)}
                              title="Edit Kategori"
                              aria-label="Edit Kategori"
                              className="p-1.5 rounded-lg border border-slate-200 text-slate-700 hover:bg-slate-100 cursor-pointer"
                            >
                              <Pencil className="w-3.5 h-3.5" />
                            </button>
                            <button
                              type="button"
                              onClick={() => onDelete(c)}
                              title="Hapus Kategori"
                              aria-label="Hapus Kategori"
                              className="p-1.5 rounded-lg border border-red-200 text-red-600 hover:bg-red-50 cursor-pointer"
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                            </button>
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};
