import React, { useCallback, useState, useEffect, useMemo } from 'react';
import { BookOpen, Search, BarChart2, Library, Download, Upload, Trash2, X, ChevronLeft, ChevronRight, Eye } from 'lucide-react';
import { PHRASES, type Phrase } from './data';

// --- TYPES & CONTEXT ---
type WordStatus = 'new' | 'seen' | 'known';
type ViewMode = 'all' | 'new' | 'seen' | 'known' | 'stats' | 'study';

interface DictEntry {
  reading: string;
  romaji: string;
  meanings: string[];
  pos: string;
  jlpt: string;
}

interface SearchResult {
  readings: string[];
  meanings: string[];
  pos: string[];
  jlpt: string | null;
}

interface SearchResponse {
  results: SearchResult[];
}

type Token = { segment: string; isWordLike: boolean };

// Tokenizer using standard browser Intl APIs (Zero dependencies, great fallback)
const segmenter = new Intl.Segmenter('ja', { granularity: 'word' });
const tokenize = (text: string): Token[] =>
  Array.from(segmenter.segment(text), (part) => ({
    segment: part.segment,
    isWordLike: Boolean(part.isWordLike),
  }));

function readStored<T>(key: string, fallback: T): T {
  try {
    const raw = localStorage.getItem(key);
    return raw ? (JSON.parse(raw) as T) : fallback;
  } catch {
    return fallback;
  }
}

// --- MAIN APP COMPONENT ---
export default function App() {
  const [vocabStatuses, setVocabStatuses] = useState<Record<string, WordStatus>>(() =>
    readStored('kotoba_vocab', {})
  );
  const [dictCache, setDictCache] = useState<Record<string, DictEntry>>(() =>
    readStored('kotoba_dict_cache', {})
  );
  const [viewMode, setViewMode] = useState<ViewMode>('all');
  const [searchQuery, setSearchQuery] = useState('');

  const [selectedWord, setSelectedWord] = useState<string | null>(null);
  const isSidebarOpen = true;

  // Save to LocalStorage
  useEffect(() => {
    localStorage.setItem('kotoba_vocab', JSON.stringify(vocabStatuses));
  }, [vocabStatuses]);

  useEffect(() => {
    localStorage.setItem('kotoba_dict_cache', JSON.stringify(dictCache));
  }, [dictCache]);

  const updateWordStatus = (word: string, status: WordStatus) => {
    setVocabStatuses(prev => ({ ...prev, [word]: status }));
  };

  const updateCache = useCallback((word: string, entry: DictEntry) => {
    setDictCache(prev => ({ ...prev, [word]: entry }));
  }, []);

  const handleExport = () => {
    const dataStr = JSON.stringify({ vocabStatuses, dictCache });
    const dataUri = 'data:application/json;charset=utf-8,' + encodeURIComponent(dataStr);
    const link = document.createElement('a');
    link.href = dataUri;
    link.download = 'kotoba_deck_backup.json';
    link.click();
  };

  const handleImport = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (event) => {
      try {
        const result = event.target?.result;
        if (typeof result !== 'string') throw new Error('Unreadable file');
        const parsed = JSON.parse(result) as {
          vocabStatuses?: Record<string, WordStatus>;
          dictCache?: Record<string, DictEntry>;
        };
        if (parsed.vocabStatuses) setVocabStatuses(parsed.vocabStatuses);
        if (parsed.dictCache) setDictCache(parsed.dictCache);
        alert('Progress imported successfully!');
      } catch {
        alert('Invalid backup file.');
      }
    };
    reader.readAsText(file);
  };

  // --- FILTERING LOGIC ---
  const filteredPhrases = useMemo(() => {
    return PHRASES.filter(phrase => {
      // 1. Search Query Match
      const searchLower = searchQuery.toLowerCase();
      const matchesSearch = !searchQuery ||
        phrase.jp.toLowerCase().includes(searchLower) ||
        phrase.romaji.toLowerCase().includes(searchLower) ||
        phrase.en.toLowerCase().includes(searchLower);

      if (!matchesSearch) return false;

      // 2. View Mode Filter
      if (viewMode === 'all' || viewMode === 'stats' || viewMode === 'study') return true;

      const tokens = tokenize(phrase.jp).filter(t => t.isWordLike).map(t => t.segment);
      if (viewMode === 'new') return tokens.some(t => vocabStatuses[t] === 'new');
      if (viewMode === 'seen') return tokens.some(t => vocabStatuses[t] === 'seen');
      if (viewMode === 'known') return tokens.some(t => vocabStatuses[t] === 'known');

      return true;
    });
  }, [searchQuery, viewMode, vocabStatuses]);

  // --- RENDERERS ---
  return (
    <div className="flex h-screen bg-deck-bg text-deck-text overflow-hidden font-sans">

      {/* SIDEBAR */}
      <div className={`${isSidebarOpen ? 'w-64' : 'w-0'} transition-all duration-300 flex-shrink-0 bg-deck-surface border-r border-deck-border overflow-hidden md:w-64 z-20`}>
        <div className="p-6">
          <h1 className="text-xl font-bold tracking-tight mb-8 font-jp flex items-center gap-2">
            <span className="w-6 h-6 rounded bg-deck-text text-deck-bg flex items-center justify-center text-sm">言</span>
            Kotoba Deck
          </h1>

          <nav className="space-y-2">
            <SidebarBtn icon={<Library size={18} />} label="All Phrases" active={viewMode === 'all'} onClick={() => setViewMode('all')} />
            <SidebarBtn icon={<span className="w-2 h-2 rounded-full bg-status-new"></span>} label="New Words" active={viewMode === 'new'} onClick={() => setViewMode('new')} />
            <SidebarBtn icon={<span className="w-2 h-2 rounded-full bg-status-seen"></span>} label="Seen Words" active={viewMode === 'seen'} onClick={() => setViewMode('seen')} />
            <SidebarBtn icon={<span className="w-2 h-2 rounded-full bg-status-known"></span>} label="Known Words" active={viewMode === 'known'} onClick={() => setViewMode('known')} />
            <div className="h-px bg-deck-border my-4" />
            <SidebarBtn icon={<BookOpen size={18} />} label="Study Mode" active={viewMode === 'study'} onClick={() => setViewMode('study')} />
            <SidebarBtn icon={<BarChart2 size={18} />} label="Statistics" active={viewMode === 'stats'} onClick={() => setViewMode('stats')} />
          </nav>

          <div className="mt-12 space-y-3">
            <label className="text-xs text-deck-muted uppercase tracking-wider font-semibold">Settings</label>
            <button onClick={handleExport} className="flex items-center gap-2 text-sm text-deck-muted hover:text-deck-text transition-colors w-full">
              <Download size={14} /> Export Backup
            </button>
            <label className="flex items-center gap-2 text-sm text-deck-muted hover:text-deck-text transition-colors w-full cursor-pointer">
              <Upload size={14} /> Import Backup
              <input type="file" className="hidden" accept=".json" onChange={handleImport} />
            </label>
            <button onClick={() => {
              if (confirm('Clear all progress? This cannot be undone.')) { setVocabStatuses({}); setDictCache({}); }
            }} className="flex items-center gap-2 text-sm text-red-500/70 hover:text-red-400 transition-colors w-full mt-4">
              <Trash2 size={14} /> Reset Progress
            </button>
          </div>
        </div>
      </div>

      {/* MAIN CONTENT */}
      <div className="flex-1 flex flex-col h-full relative overflow-y-auto">

        {viewMode === 'stats' ? (
          <StatsView phrases={PHRASES} statuses={vocabStatuses} />
        ) : viewMode === 'study' ? (
          <StudyMode phrases={filteredPhrases} statuses={vocabStatuses} setSelectedWord={setSelectedWord} />
        ) : (
          <div className="p-6 md:p-10 max-w-5xl mx-auto w-full">
            <header className="mb-8">
              <h2 className="text-2xl font-semibold mb-1">Japanese Phrase Deck</h2>
              <p className="text-deck-muted text-sm mb-6">Phrases I've actually encountered</p>

              <div className="relative">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-deck-muted w-5 h-5" />
                <input
                  type="text"
                  placeholder="Search Japanese, romaji, English, or words..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="w-full bg-deck-surface border border-deck-border rounded-lg py-3 pl-10 pr-4 text-deck-text focus:outline-none focus:border-deck-muted transition-colors placeholder:text-[#555]"
                />
              </div>
            </header>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {filteredPhrases.map(phrase => (
                <Flashcard
                  key={phrase.id}
                  phrase={phrase}
                  statuses={vocabStatuses}
                  onWordClick={setSelectedWord}
                />
              ))}
              {filteredPhrases.length === 0 && (
                <div className="col-span-full py-12 text-center text-deck-muted">
                  No phrases match your search or filter.
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {/* DICTIONARY POPUP / PANEL */}
      {selectedWord && (
        <DictionaryPanel
          key={selectedWord}
          word={selectedWord}
          status={vocabStatuses[selectedWord]}
          cache={dictCache}
          onClose={() => setSelectedWord(null)}
          onStatusChange={(status) => updateWordStatus(selectedWord, status)}
          updateCache={updateCache}
        />
      )}
    </div>
  );
}

// --- SUB-COMPONENTS ---

function SidebarBtn({ icon, label, active, onClick }: {
  icon: React.ReactNode;
  label: string;
  active: boolean;
  onClick: () => void;
}) {
  return (
    <button
      onClick={onClick}
      className={`flex items-center gap-3 w-full px-3 py-2 rounded-md text-sm transition-colors
        ${active ? 'bg-deck-border text-deck-text font-medium' : 'text-deck-muted hover:bg-deck-border/50 hover:text-deck-text'}`}
    >
      {icon}
      {label}
    </button>
  );
}

function Flashcard({ phrase, statuses, onWordClick }: { phrase: Phrase, statuses: Record<string, WordStatus>, onWordClick: (w: string) => void }) {
  const tokens = useMemo(() => tokenize(phrase.jp), [phrase.jp]);

  return (
    <div className="bg-deck-surface border border-deck-border rounded-xl p-5 hover:border-[#444] transition-all group flex flex-col justify-between">
      <div>
        <p className="text-lg font-jp mb-3 leading-relaxed tracking-wide">
          {tokens.map((token, i) => (
            <InteractiveWord key={i} token={token} status={statuses[token.segment]} onClick={() => onWordClick(token.segment)} />
          ))}
        </p>
        <p className="text-sm text-deck-muted mb-2 italic font-serif">{phrase.romaji}</p>
        <p className="text-sm text-deck-text/90 font-medium">{phrase.en}</p>
      </div>

      {/* Mini status indicator row */}
      <div className="mt-4 flex flex-wrap gap-1 opacity-40 group-hover:opacity-100 transition-opacity">
        {tokens.filter(t => t.isWordLike).map((t, i) => {
          const s = statuses[t.segment];
          if (!s) return null;
          return <span key={i} className={`w-1.5 h-1.5 rounded-full ${s === 'new' ? 'bg-status-new' : s === 'seen' ? 'bg-status-seen' : 'bg-status-known'}`} title={t.segment} />
        })}
      </div>
    </div>
  );
}

function InteractiveWord({ token, status, onClick }: { token: Token; status?: WordStatus; onClick: () => void }) {
  if (!token.isWordLike) return <span>{token.segment}</span>;

  let colorClass = "border-transparent hover:border-deck-muted/50";
  if (status === 'new') colorClass = "text-status-new border-status-new/30 bg-status-new/10";
  if (status === 'seen') colorClass = "text-status-seen border-status-seen/30 bg-status-seen/10";
  if (status === 'known') colorClass = "text-status-known border-status-known/30 bg-status-known/10";

  return (
    <span
      onClick={onClick}
      className={`cursor-pointer inline-block border-b-2 rounded-sm px-[1px] mx-[1px] transition-colors ${colorClass}`}
    >
      {token.segment}
    </span>
  );
}

function DictionaryPanel({ word, status, cache, onClose, onStatusChange, updateCache }: {
  word: string;
  status: WordStatus | undefined;
  cache: Record<string, DictEntry>;
  onClose: () => void;
  onStatusChange: (status: WordStatus) => void;
  updateCache: (word: string, entry: DictEntry) => void;
}) {
  const cached = cache[word];
  const [loading, setLoading] = useState(!cached);
  const [entry, setEntry] = useState<DictEntry | null>(cached ?? null);

  useEffect(() => {
    if (cached) return;

    let cancelled = false;
    const controller = new AbortController();

    fetch(`/api/dict/search?q=${encodeURIComponent(word)}&limit=1`, {
      signal: controller.signal,
    })
      .then((response) => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json() as Promise<SearchResponse>;
      })
      .then((data) => {
        if (cancelled) return;
        const item = data.results[0];
        if (!item) {
          setEntry(null);
          return;
        }
        const mapped: DictEntry = {
          reading: item.readings[0] ?? '',
          romaji: '',
          meanings: item.meanings,
          pos: item.pos[0] ?? 'Unknown',
          jlpt: item.jlpt ?? '',
        };
        setEntry(mapped);
        updateCache(word, mapped);
      })
      .catch((error: unknown) => {
        if (cancelled) return;
        if (error instanceof DOMException && error.name === 'AbortError') return;
        setEntry(null);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
      controller.abort();
    };
  }, [word, cached, updateCache]);

  return (
    <div className="fixed inset-y-0 right-0 w-full sm:w-80 bg-deck-surface border-l border-deck-border p-6 shadow-2xl z-50 overflow-y-auto">
      <div className="flex justify-between items-start mb-6">
        <h3 className="text-2xl font-jp font-bold">{word}</h3>
        <button onClick={onClose} className="text-deck-muted hover:text-deck-text"><X size={20} /></button>
      </div>

      <div className="mb-6 space-y-2">
        <div className="text-sm font-semibold text-deck-muted uppercase tracking-widest mb-2 border-b border-deck-border pb-1">Status</div>
        <div className="flex gap-2">
          <StatusBtn current={status} target="new" label="New" color="bg-status-new" onClick={() => onStatusChange('new')} />
          <StatusBtn current={status} target="seen" label="Seen" color="bg-status-seen" onClick={() => onStatusChange('seen')} />
          <StatusBtn current={status} target="known" label="Know" color="bg-status-known" onClick={() => onStatusChange('known')} />
        </div>
      </div>

      {loading ? (
        <div className="text-deck-muted animate-pulse">Looking up dictionary...</div>
      ) : entry ? (
        <div className="space-y-4">
          <div>
            <div className="text-xs text-deck-muted uppercase tracking-wider mb-1">Reading</div>
            <div className="text-lg font-jp">{entry.reading || 'N/A'}</div>
          </div>
          <div>
            <div className="text-xs text-deck-muted uppercase tracking-wider mb-1">Meaning</div>
            <div className="text-sm text-deck-text leading-relaxed">
              {entry.meanings.join(' / ')}
            </div>
          </div>
          {(entry.pos || entry.jlpt) && (
            <div className="pt-4 border-t border-deck-border flex gap-2 flex-wrap">
              {entry.pos && (
                <span
                  className="inline-block max-w-full truncate px-2 py-1 bg-deck-bg rounded text-xs text-deck-muted"
                  title={entry.pos}
                >
                  {entry.pos}
                </span>
              )}
              {entry.jlpt && <span className="px-2 py-1 bg-deck-bg rounded text-xs text-status-seen">{entry.jlpt}</span>}
            </div>
          )}
        </div>
      ) : (
        <div className="text-deck-muted italic">No dictionary result found.</div>
      )}
    </div>
  );
}

function StatusBtn({ current, target, label, color, onClick }: {
  current: WordStatus | undefined;
  target: WordStatus;
  label: string;
  color: string;
  onClick: () => void;
}) {
  const active = current === target;
  return (
    <button
      onClick={onClick}
      className={`flex-1 py-1.5 rounded text-xs font-medium transition-all border 
      ${active ? `${color}/20 text-white border-transparent` : `bg-transparent border-deck-border text-deck-muted hover:border-[#555]`}`}
      style={active ? { backgroundColor: color, color: '#111' } : {}}
    >
      {label}
    </button>
  );
}

function StudyMode({ phrases, statuses, setSelectedWord }: {
  phrases: Phrase[];
  statuses: Record<string, WordStatus>;
  setSelectedWord: (word: string) => void;
}) {
  const [idx, setIdx] = useState(0);
  const [revealed, setRevealed] = useState(false);

  useEffect(() => {
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === 'ArrowRight') {
        setIdx((i) => (i + 1) % phrases.length);
        setRevealed(false);
      }
      if (e.key === 'ArrowLeft') {
        setIdx((i) => (i - 1 + phrases.length) % phrases.length);
        setRevealed(false);
      }
      if (e.key === ' ' || e.key === 'Spacebar') {
        e.preventDefault();
        setRevealed((r) => !r);
      }
    };
    window.addEventListener('keydown', handleKey);
    return () => window.removeEventListener('keydown', handleKey);
  }, [phrases.length]);

  if (phrases.length === 0) return <div className="p-10 text-center">No phrases to study.</div>;

  const phrase = phrases[idx];
  const tokens = tokenize(phrase.jp);

  const next = () => { setIdx((i) => (i + 1) % phrases.length); setRevealed(false); };
  const prev = () => { setIdx((i) => (i - 1 + phrases.length) % phrases.length); setRevealed(false); };

  return (
    <div className="flex-1 flex items-center justify-center p-6">
      <div className="w-full max-w-2xl bg-deck-surface border border-deck-border rounded-2xl p-10 flex flex-col items-center text-center shadow-lg relative min-h-[400px]">
        <div className="absolute top-4 left-4 text-xs text-deck-muted">
          {idx + 1} / {phrases.length}
        </div>

        <div className="flex-1 flex flex-col justify-center items-center w-full">
          <p className="text-3xl md:text-4xl font-jp mb-10 leading-relaxed">
            {tokens.map((token, i) => (
              <InteractiveWord key={i} token={token} status={statuses[token.segment]} onClick={() => setSelectedWord(token.segment)} />
            ))}
          </p>

          <div className={`transition-all duration-300 w-full space-y-4 ${revealed ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-4 pointer-events-none'}`}>
            <p className="text-lg text-deck-muted font-serif italic">{phrase.romaji}</p>
            <p className="text-xl font-medium">{phrase.en}</p>
          </div>
        </div>

        <div className="mt-10 flex items-center gap-6 w-full justify-center">
          <button onClick={prev} className="p-3 rounded-full hover:bg-deck-border transition-colors text-deck-muted hover:text-deck-text"><ChevronLeft /></button>
          <button
            onClick={() => setRevealed(!revealed)}
            className="px-6 py-3 bg-deck-border hover:bg-[#333] transition-colors rounded-lg font-medium flex items-center gap-2"
          >
            <Eye size={18} /> {revealed ? 'Hide Answer' : 'Reveal Answer'}
          </button>
          <button onClick={next} className="p-3 rounded-full hover:bg-deck-border transition-colors text-deck-muted hover:text-deck-text"><ChevronRight /></button>
        </div>
      </div>
    </div>
  );
}

function StatsView({ phrases, statuses }: { phrases: Phrase[]; statuses: Record<string, WordStatus> }) {
  const stats = useMemo(() => {
    const allWords = new Set<string>();
    phrases.forEach((p) => {
      tokenize(p.jp).filter((t) => t.isWordLike).forEach((t) => allWords.add(t.segment));
    });

    let newW = 0, seenW = 0, knownW = 0;
    allWords.forEach(w => {
      if (statuses[w] === 'new') newW++;
      if (statuses[w] === 'seen') seenW++;
      if (statuses[w] === 'known') knownW++;
    });

    const totalVocab = allWords.size;
    const knownPercent = totalVocab === 0 ? 0 : Math.round((knownW / totalVocab) * 100);

    return { total: phrases.length, unique: totalVocab, newW, seenW, knownW, knownPercent };
  }, [phrases, statuses]);

  const pct = (count: number) => (stats.unique === 0 ? 0 : (count / stats.unique) * 100);

  return (
    <div className="p-10 max-w-4xl mx-auto w-full">
      <h2 className="text-2xl font-semibold mb-8">Your Progress</h2>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
        <StatCard title="Total Phrases" value={stats.total} />
        <StatCard title="Unique Words" value={stats.unique} />
        <StatCard title="Known Words" value={stats.knownW} color="text-status-known" />
        <StatCard title="Fluency" value={`${stats.knownPercent}%`} />
      </div>

      <div className="bg-deck-surface border border-deck-border rounded-xl p-6">
        <h3 className="text-sm font-semibold uppercase tracking-wider text-deck-muted mb-4">Vocabulary Distribution</h3>
        <div className="w-full h-4 bg-deck-border rounded-full overflow-hidden flex mb-3">
          <div style={{ width: `${pct(stats.knownW)}%` }} className="bg-status-known h-full" />
          <div style={{ width: `${pct(stats.seenW)}%` }} className="bg-status-seen h-full" />
          <div style={{ width: `${pct(stats.newW)}%` }} className="bg-status-new h-full" />
        </div>
        <div className="flex justify-between text-sm">
          <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-status-known"></span> Know ({stats.knownW})</span>
          <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-status-seen"></span> Seen ({stats.seenW})</span>
          <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-status-new"></span> New ({stats.newW})</span>
          <span className="flex items-center gap-1 text-deck-muted"> Unmarked ({stats.unique - stats.knownW - stats.seenW - stats.newW})</span>
        </div>
      </div>
    </div>
  );
}

function StatCard({ title, value, color = "text-deck-text" }: { title: string; value: string | number; color?: string }) {
  return (
    <div className="bg-deck-surface border border-deck-border rounded-xl p-5 flex flex-col justify-center">
      <span className="text-xs text-deck-muted uppercase tracking-wider mb-2 font-semibold">{title}</span>
      <span className={`text-3xl font-bold ${color}`}>{value}</span>
    </div>
  );
}