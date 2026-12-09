import React, { useEffect, useRef, useState } from 'react';
import { FiChevronDown, FiSearch } from 'react-icons/fi';

function SearchableSelect({
  label,
  value,
  onChange,
  options = [],
  placeholder = 'Select an option...',
  disabled = false,
}) {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState('');
  const containerRef = useRef(null);

  useEffect(() => {
    const handleOutside = (e) => {
      if (containerRef.current && !containerRef.current.contains(e.target)) {
        setOpen(false);
      }
    };
    document.addEventListener('mousedown', handleOutside);
    return () => document.removeEventListener('mousedown', handleOutside);
  }, []);

  const normalizedOptions = options.map((opt) =>
    typeof opt === 'string' ? { value: opt, label: opt, meta: '' } : opt
  );

  const filtered = normalizedOptions.filter((opt) =>
    `${opt.label} ${opt.meta || ''}`.toLowerCase().includes(query.trim().toLowerCase())
  );

  const selectedObj = normalizedOptions.find((o) => o.value === value);

  return (
    <div ref={containerRef} className="relative">
      {label && (
        <label className="block text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5">
          {label}
        </label>
      )}

      <button
        type="button"
        disabled={disabled}
        onClick={() => {
          setOpen((prev) => !prev);
          setQuery('');
        }}
        className="w-full flex items-center justify-between px-3 py-2.5 rounded-lg bg-slate-950/90 border border-slate-700 text-left text-sm text-slate-100 hover:border-slate-500 focus:outline-none focus:ring-2 focus:ring-orange-500/60 disabled:opacity-50 transition-colors"
      >
        <span className={selectedObj ? 'text-slate-100 truncate' : 'text-slate-500 truncate'}>
          {selectedObj ? selectedObj.label : placeholder}
        </span>
        <FiChevronDown className={`w-4 h-4 text-slate-400 shrink-0 ml-2 transition-transform ${open ? 'rotate-180' : ''}`} />
      </button>

      {open && (
        <div className="absolute z-40 mt-1.5 w-full rounded-xl bg-slate-950 border border-slate-700 shadow-2xl overflow-hidden">
          <div className="flex items-center px-3 py-2 border-b border-slate-800 bg-slate-900/70">
            <FiSearch className="w-4 h-4 text-slate-400 mr-2 shrink-0" />
            <input
              type="text"
              autoFocus
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Type to filter..."
              className="w-full bg-transparent text-sm text-slate-100 placeholder-slate-500 focus:outline-none"
            />
          </div>
          <div className="max-h-56 overflow-y-auto divide-y divide-slate-800/60">
            {filtered.length > 0 ? (
              filtered.map((opt) => (
                <button
                  key={opt.value}
                  type="button"
                  onClick={() => {
                    onChange(opt.value);
                    setOpen(false);
                    setQuery('');
                  }}
                  className={`w-full px-3 py-2 text-left text-sm flex items-center justify-between hover:bg-slate-800/80 transition-colors ${
                    opt.value === value ? 'bg-orange-500/15 text-orange-300 font-semibold' : 'text-slate-200'
                  }`}
                >
                  <span className="truncate">{opt.label}</span>
                  {opt.meta && (
                    <span className="text-xs text-slate-400 ml-2 shrink-0">{opt.meta}</span>
                  )}
                </button>
              ))
            ) : (
              <div className="px-3 py-3 text-xs text-slate-500 text-center">No matches found</div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

export default SearchableSelect;
