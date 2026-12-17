import React, { useEffect, useRef, useState } from 'react';
import { Check, ChevronDown, X } from 'lucide-react';

export interface MultiSelectOption {
  value: string;
  label: string;
}

interface MultiSelectDropdownProps {
  label?: string;
  options: MultiSelectOption[];
  selectedValues: string[];
  onChange: (nextValues: string[]) => void;
  placeholder?: string;
  allLabel?: string;
  isAllSelected?: boolean;
  onSelectAll?: () => void;
  disabled?: boolean;
  className?: string;
}

export const MultiSelectDropdown: React.FC<MultiSelectDropdownProps> = ({
  label,
  options,
  selectedValues,
  onChange,
  placeholder = 'Pilih opsi...',
  allLabel = 'Tampilkan Semua (ALL)',
  isAllSelected = false,
  onSelectAll,
  disabled = false,
  className = '',
}) => {
  const [open, setOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setOpen(false);
    };
    document.addEventListener('mousedown', handleClickOutside);
    document.addEventListener('keydown', handleKeyDown);
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, []);

  const toggleValue = (val: string) => {
    if (selectedValues.includes(val)) {
      onChange(selectedValues.filter((v) => v !== val));
    } else {
      onChange([...selectedValues, val].sort());
    }
  };

  const handleClear = (e: React.MouseEvent) => {
    e.stopPropagation();
    if (onSelectAll) {
      onSelectAll();
    } else {
      onChange([]);
    }
  };

  const buttonText = isAllSelected
    ? allLabel
    : selectedValues.length === 0
    ? placeholder
    : selectedValues.length === 1
    ? options.find((o) => o.value === selectedValues[0])?.label ?? selectedValues[0]
    : `${selectedValues.length} Dipilih`;

  return (
    <div ref={containerRef} className={`relative flex flex-col ${className}`}>
      {label && (
        <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
          {label}
        </label>
      )}
      <button
        type="button"
        disabled={disabled}
        onClick={() => setOpen((prev) => !prev)}
        className="h-9 w-full flex items-center justify-between gap-2 rounded-lg border border-slate-300 bg-white px-3 text-sm font-medium text-slate-800 hover:bg-slate-50 focus:border-[#0066B3] focus:outline-none disabled:opacity-50 cursor-pointer"
      >
        <span className="truncate">{buttonText}</span>
        <span className="flex items-center gap-1 shrink-0">
          {!isAllSelected && selectedValues.length > 0 && (
            <span
              onClick={handleClear}
              className="text-slate-400 hover:text-red-600 p-0.5"
              title="Reset pilihan"
            >
              <X className="w-3.5 h-3.5" />
            </span>
          )}
          <ChevronDown className={`w-4 h-4 text-slate-400 transition-transform ${open ? 'rotate-180' : ''}`} />
        </span>
      </button>

      {open && (
        <div className="absolute left-0 top-full mt-1.5 z-40 w-full min-w-[220px] max-h-72 overflow-y-auto rounded-xl border border-slate-200 bg-white shadow-lg p-1.5">
          {onSelectAll && (
            <>
              <button
                type="button"
                onClick={() => {
                  onSelectAll();
                  setOpen(false);
                }}
                className={`w-full flex items-center justify-between px-3 py-1.5 text-xs font-semibold rounded-lg mb-1 cursor-pointer ${
                  isAllSelected ? 'bg-blue-50 text-[#0066B3]' : 'text-[#0066B3] hover:bg-blue-50'
                }`}
              >
                <span>{allLabel}</span>
                {isAllSelected && <Check className="w-3.5 h-3.5 text-[#0066B3]" />}
              </button>
              <div className="border-t border-slate-100 my-1" />
            </>
          )}
          {options.length === 0 ? (
            <div className="px-3 py-2 text-xs text-slate-400">Tidak ada opsi tersedia.</div>
          ) : (
            options.map((opt) => {
              const checked = !isAllSelected && selectedValues.includes(opt.value);
              return (
                <button
                  key={opt.value}
                  type="button"
                  onClick={() => toggleValue(opt.value)}
                  className={`w-full flex items-center justify-between px-3 py-1.5 text-xs font-medium rounded-lg cursor-pointer ${
                    checked ? 'bg-blue-50/70 text-[#0066B3] font-semibold' : 'text-slate-700 hover:bg-slate-100'
                  }`}
                >
                  <span className="truncate">{opt.label}</span>
                  {checked && <Check className="w-3.5 h-3.5 text-[#0066B3] shrink-0" />}
                </button>
              );
            })
          )}
        </div>
      )}
    </div>
  );
};

export default MultiSelectDropdown;
