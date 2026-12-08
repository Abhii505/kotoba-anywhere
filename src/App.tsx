import React, { useCallback, useState, useEffect, useMemo } from 'react';
import { BookOpen, Search, BarChart2, Library, Download, Upload, Trash2, X, ChevronLeft, ChevronRight, Eye, PenTool, FolderOpen, Star, Plus, Tag as TagIcon, RefreshCw, Save, Layers, Target, Check, RotateCcw, ClipboardList, ExternalLink, MessagesSquare, Menu, ArrowUpRight } from 'lucide-react';
import { PHRASES, type Phrase } from './data';

// --- TYPES & CONTEXT ---
type WordStatus = 'new' | 'seen' | 'known';
type ViewMode = 'today' | 'roadmap' | 'all' | 'new' | 'seen' | 'known' | 'stats' | 'study' | 'dictionary' | 'kanji' | 'vault' | 'flashcards' | 'practice' | 'sentences';

type RoadmapLevelCode = 'N5' | 'N4' | 'N3' | 'N2';
type RoadmapAction = 'practice' | 'vocabulary' | 'sentences' | 'flashcards' | 'none';

interface RoadmapSkill {
  skill: string;
  label: string;
  availability: 'available' | 'practice_only' | 'unclear' | 'missing';
  available_count: number;
  unit: string;
  detail: string;
  progress_percent: number | null;
  progress_label: string | null;
  action: RoadmapAction;
}

interface RoadmapLevel {
  level: RoadmapLevelCode;
  label: string;
  active: boolean;
  content_status: 'available' | 'partial' | 'gap';
  progress_percent: number;
  ready_to_advance: boolean;
  summary: string;
  gaps: string[];
  skills: RoadmapSkill[];
}

interface RoadmapPlan {
  active_level: RoadmapLevelCode;
  daily_minutes: number;
  target_date: string | null;
  onboarded: boolean;
}

interface RoadmapTodayTask {
  key: string;
  kind: 'review' | 'vocabulary' | 'practice' | 'sentence';
  title: string;
  description: string;
  count: number;
  target: number | null;
  unit: string;
  status: 'available' | 'done' | 'gap';
  action: RoadmapAction;
  practice_test_id: number | null;
  sentence_id: number | null;
  sentence_translation: string | null;
  details: Record<string, number>;
}

interface RoadmapToday {
  date: string;
  plan: RoadmapPlan;
  streak: number;
  tasks: RoadmapTodayTask[];
  next_level: RoadmapLevelCode | null;
}

interface DictEntry {
  reading: string;
  romaji: string;
  meanings: string[];
  pos: string;
  jlpt: string;
}

interface SearchForm {
  text: string;
  reading: string | null;
  kind: string;
  is_primary: boolean;
}

interface SearchSense {
  pos: string[];
  misc: string[];
  xref: string[];
  glosses: string[];
}

interface SearchResult {
  id: number;
  source_id: string;
  is_common: boolean;
  jlpt: string | null;
  forms: SearchForm[];
  readings: string[];
  meanings: string[];
  pos: string[];
  senses: SearchSense[];
}

interface SearchResponse {
  results: SearchResult[];
}

interface ProviderStatus {
  name: string;
  label: string;
  enabled: boolean;
  capabilities: string[];
  attribution: string;
  license: string;
  base_url: string;
  cache_ttl_seconds: number;
  notes: string;
  cache_entries: number;
  last_fetched_at: string | null;
}

interface ProviderSense {
  glosses: string[];
  pos: string[];
  misc: string | null;
  xref: string | null;
  language: string | null;
}

interface ProviderWord {
  id: string;
  text: string;
  reading: string | null;
  common: boolean;
  jlpt: string | null;
  meanings: string[];
  pos: string[];
  senses: ProviderSense[];
  pitch: Array<Record<string, unknown>>;
  tags: string[];
}

interface ProviderKanji {
  literal: string;
  meanings: string[];
  stroke_count: number | null;
  on_readings: string[];
  kun_readings: string[];
  grade: number | null;
  jlpt: string | null;
  frequency: number | null;
  radical: string | null;
  parts: string[];
  similar_kanji: string[];
}

interface ProviderWordResponse {
  provider: string;
  query: string;
  attribution: string;
  license: string;
  cached: boolean;
  words: ProviderWord[];
  pages: number | null;
  current_page: number | null;
}

interface ProviderKanjiResponse {
  provider: string;
  query: string;
  attribution: string;
  license: string;
  cached: boolean;
  kanji: ProviderKanji[];
}

interface KanjiComponent {
  component: string;
  kind: string;
}

interface KanjiResult {
  literal: string;
  stroke_count: number | null;
  grade: number | null;
  jlpt: string | null;
  frequency: number | null;
  radical: string | null;
  skip: string | null;
  meanings: string[];
  on_readings: string[];
  kun_readings: string[];
  nanori: string[];
  components: KanjiComponent[];
  has_svg: boolean;
}

interface VocabCollection {
  id: number;
  name: string;
  color: string | null;
  created_at: string;
}

interface VocabTag {
  id: number;
  name: string;
}

interface VocabItem {
  id: number;
  surface: string;
  normalized: string;
  entry_id: number | null;
  state: WordStatus;
  notes: string;
  favorite: boolean;
  collections: VocabCollection[];
  tags: VocabTag[];
  created_at: string;
  updated_at: string;
}

type CardFormat = 'recall' | 'recognition' | 'production';

interface SrsCard {
  id: number;
  vocab_item_id: number;
  format: CardFormat;
  ease: number;
  interval_days: number;
  reps: number;
  lapses: number;
  due_at: string | null;
  suspended: boolean;
  surface: string;
  reading: string | null;
  meanings: string[];
  vocab_state: WordStatus;
  notes: string;
  favorite: boolean;
}

interface SrsReview {
  id: number;
  card_id: number;
  rating: number;
  reviewed_at: string;
  elapsed_ms: number | null;
  prev_interval: number | null;
  next_interval: number | null;
  card: SrsCard;
}

interface SrsStats {
  total_cards: number;
  due_count: number;
  reviewed_today: number;
  daily_target: number;
  accuracy_today: number;
  suspended: number;
}

interface StatsActivityDay {
  date: string;
  reviews: number;
  practice_attempts: number;
  practice_questions: number;
  practice_correct: number;
}

interface StatsSummary {
  total_vocab: number;
  new_vocab: number;
  seen_vocab: number;
  known_vocab: number;
  total_cards: number;
  due_cards: number;
  total_reviews: number;
  reviews_today: number;
  accuracy_today: number;
  review_accuracy: number;
  study_streak: number;
  longest_streak: number;
  study_days: number;
  practice_attempts: number;
  practice_questions: number;
  practice_correct: number;
  practice_accuracy: number;
  jlpt_labeled: number;
  unlabeled_vocab: number;
  activity: StatsActivityDay[];
}

interface JlptLevelStats {
  level: string;
  dict_total: number;
  vocab_total: number;
  vocab_new: number;
  vocab_seen: number;
  vocab_known: number;
  cards_total: number;
  cards_due: number;
  reviews_total: number;
  reviews_correct: number;
  review_accuracy: number;
  practice_tests: number;
  practice_attempts: number;
  practice_questions: number;
  practice_correct: number;
  practice_accuracy: number;
}

interface PracticeCategoryStats {
  category: string;
  tests: number;
  attempts: number;
  questions: number;
  correct: number;
  accuracy: number;
}

interface JlptStats {
  levels: JlptLevelStats[];
  categories: PracticeCategoryStats[];
}

type PracticeCategory = 'grammar' | 'vocabulary' | 'kanji' | 'reading' | 'listening';

interface PracticeOption {
  value: number;
  text: string;
}

interface PracticeBlock {
  type: 'text' | 'audio' | 'image' | 'question';
  text?: string | null;
  src?: string | null;
  alt?: string | null;
  number?: number | null;
  prompt?: string | null;
  options?: PracticeOption[];
}

interface PracticeTestSummary {
  id: number;
  category: PracticeCategory;
  title: string;
  slug: string;
  url: string;
  sequence: number;
  question_count: number;
  attempt_count: number;
  best_score: number | null;
}

interface PracticeTest extends PracticeTestSummary {
  source: string;
  level: string;
  blocks: PracticeBlock[];
  new_words: string[];
}

interface PracticeQuestionResult {
  number: number;
  selected: number | null;
  correct: number;
  is_correct: boolean;
  explanation: string | null;
}

interface PracticeSubmitResult {
  test_id: number;
  score: number;
  total: number;
  best_score: number;
  results: PracticeQuestionResult[];
}

interface SentenceEntry {
  id: number;
  forms: string[];
  readings: string[];
  meanings: string[];
  jlpt: string | null;
  is_common: boolean;
}

interface SentenceToken {
  ord: number;
  surface: string;
  lemma: string | null;
  reading: string | null;
  pos: string | null;
  entry_id: number | null;
  entry: SentenceEntry | null;
}

interface SentenceTranslation {
  id: number;
  text: string;
  lang: string;
  license: string | null;
}

interface SentenceSummary {
  id: number;
  text: string;
  lang: string;
  license: string | null;
  translation: string | null;
  token_count: number;
  linked_count: number;
}

interface SentenceDetail extends SentenceSummary {
  tokens: SentenceToken[];
  translations: SentenceTranslation[];
}

interface SentenceListResponse {
  query: string | null;
  total: number;
  results: SentenceSummary[];
}

interface SentenceExtractResult {
  added: number;
  existing: number;
  total: number;
  words: string[];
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

async function apiRequest<T>(url: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (!headers.has('Content-Type')) headers.set('Content-Type', 'application/json');
  const response = await fetch(url, { ...init, headers });
  if (!response.ok) {
    let message = `HTTP ${response.status}`;
    try {
      const body = (await response.json()) as { detail?: unknown };
      if (typeof body.detail === 'string') message = body.detail;
      else if (body.detail) message = JSON.stringify(body.detail);
    } catch {
      message = `HTTP ${response.status}`;
    }
    throw new Error(message);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

const ROADMAP_LEVELS: RoadmapLevelCode[] = ['N5', 'N4', 'N3', 'N2'];

const VIEW_META: Record<ViewMode, { label: string; jp: string }> = {
  today: { label: 'Today', jp: '今日' },
  roadmap: { label: 'Roadmap', jp: '道' },
  all: { label: 'All Phrases', jp: '句' },
  new: { label: 'New Words', jp: '新' },
  seen: { label: 'Seen Words', jp: '既' },
  known: { label: 'Known Words', jp: '習' },
  stats: { label: 'JLPT Dashboard', jp: '析' },
  study: { label: 'Study Mode', jp: '学' },
  dictionary: { label: 'Dictionary', jp: '辞' },
  kanji: { label: 'Kanji', jp: '漢' },
  vault: { label: 'Vocabulary Vault', jp: '蔵' },
  flashcards: { label: 'Flashcards', jp: '札' },
  practice: { label: 'N5 Tests', jp: '試' },
  sentences: { label: 'Sentences', jp: '文' },
};

const roadmapActionView = (action: RoadmapAction): ViewMode | null => {
  if (action === 'practice') return 'practice';
  if (action === 'vocabulary') return 'dictionary';
  if (action === 'sentences') return 'sentences';
  if (action === 'flashcards') return 'flashcards';
  return null;
};

function roadmapBadge(status: 'available' | 'partial' | 'gap' | 'practice_only' | 'unclear' | 'missing' | 'done') {
  const styles: Record<string, string> = {
    available: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30',
    practice_only: 'bg-amber-500/10 text-amber-400 border-amber-500/30',
    partial: 'bg-amber-500/10 text-amber-400 border-amber-500/30',
    unclear: 'bg-sky-500/10 text-sky-400 border-sky-500/30',
    missing: 'bg-red-500/10 text-red-400 border-red-500/30',
    gap: 'bg-red-500/10 text-red-400 border-red-500/30',
    done: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30',
  };
  const labels: Record<string, string> = {
    available: 'Available',
    practice_only: 'Practice only',
    partial: 'Partial',
    unclear: 'Unclear mapping',
    missing: 'Gap',
    gap: 'Gap',
    done: 'Done',
  };
  return <span className={`text-[10px] uppercase tracking-wider font-semibold border rounded px-2 py-0.5 ${styles[status]}`}>{labels[status]}</span>;
}

function RoadmapProgressBar({ value }: { value: number | null }) {
  return (
    <div className="h-1.5 overflow-hidden bg-deck-border">
      <div className="h-full bg-deck-accent transition-all" style={{ width: `${Math.max(0, Math.min(100, value ?? 0))}%` }} />
    </div>
  );
}

function OnboardingModal({ plan, onSaved, onSkip }: { plan: RoadmapPlan; onSaved: (plan: RoadmapPlan) => void; onSkip: () => void }) {
  const [level, setLevel] = useState<RoadmapLevelCode>(plan.active_level);
  const [minutes, setMinutes] = useState(plan.daily_minutes);
  const [targetDate, setTargetDate] = useState(plan.target_date ?? '');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const start = async () => {
    setSaving(true);
    setError(null);
    try {
      const saved = await apiRequest<RoadmapPlan>('/api/roadmap/plan', {
        method: 'PUT',
        body: JSON.stringify({ active_level: level, daily_minutes: minutes, target_date: targetDate || null }),
      });
      onSaved(saved);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save your plan.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-[60] flex items-center justify-center bg-deck-bg/85 p-4 backdrop-blur-md">
      <div className="paper-panel relative w-full max-w-2xl overflow-hidden">
        <div className="absolute inset-x-0 top-0 h-1 bg-deck-accent" />
        <div className="grid md:grid-cols-[0.72fr_1.28fr]">
          <aside className="relative hidden overflow-hidden border-r border-deck-border bg-deck-bg/55 p-8 md:flex md:flex-col md:justify-between">
            <div>
              <p className="kicker">Kotoba Everywhere</p>
              <p className="mt-8 font-jp text-6xl leading-none text-deck-text/10">道</p>
            </div>
            <div>
              <span className="stamp">01</span>
              <p className="mt-5 font-display text-3xl leading-tight text-deck-text">One honest path.</p>
              <p className="mt-3 text-xs leading-6 text-deck-muted">Choose a level, set a rhythm, and let the gaps stay visible.</p>
            </div>
          </aside>

          <div className="p-6 md:p-8">
            <div className="flex items-start justify-between gap-4">
              <div>
                <p className="kicker">Set the direction</p>
                <h2 className="mt-3 font-display text-3xl">Build your study path</h2>
              </div>
              <Target className="mt-1 text-deck-accent" size={22} />
            </div>
            <p className="mt-3 text-sm leading-6 text-deck-muted">N4-N2 stay visible, but unavailable content is marked as a gap instead of invented lessons.</p>

            <div className="mt-7 space-y-5">
              <label className="block">
                <span className="kicker">Starting level</span>
                <select value={level} onChange={(event) => setLevel(event.target.value as RoadmapLevelCode)} className="field mt-2">
                  {ROADMAP_LEVELS.map((item) => <option key={item} value={item}>{item}</option>)}
                </select>
              </label>
              <label className="block">
                <span className="kicker">Daily study time</span>
                <div className="mt-3 flex items-center gap-4">
                  <input type="range" min={5} max={120} step={5} value={minutes} onChange={(event) => setMinutes(Number(event.target.value))} className="flex-1" />
                  <span className="w-20 border border-deck-border px-2 py-1.5 text-right text-sm tabular-nums">{minutes} min</span>
                </div>
              </label>
              <label className="block">
                <span className="kicker">Target date / optional</span>
                <input type="date" value={targetDate} onChange={(event) => setTargetDate(event.target.value)} className="field mt-2" />
              </label>
            </div>

            {error && <p className="mt-4 border-l-2 border-status-new pl-3 text-sm text-status-new">{error}</p>}
            <div className="mt-8 flex items-center justify-between gap-3 border-t border-deck-border pt-5">
              <button onClick={onSkip} className="text-sm text-deck-muted transition-colors hover:text-deck-text">Not now</button>
              <button onClick={() => void start()} disabled={saving} className="inline-flex items-center gap-2 bg-deck-accent px-5 py-2.5 text-sm font-semibold text-deck-bg transition-opacity hover:opacity-90 disabled:opacity-50">
                {saving ? 'Saving...' : 'Start roadmap'}
                <ArrowUpRight size={15} />
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

function TodayView({ onNavigate, onOpenOnboarding }: { onNavigate: (view: ViewMode, testId?: number) => void; onOpenOnboarding: () => void }) {
  const [today, setToday] = useState<RoadmapToday | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [logging, setLogging] = useState(false);

  const load = useCallback(() => {
    setLoading(true);
    setError(null);
    apiRequest<RoadmapToday>('/api/roadmap/today')
      .then(setToday)
      .catch((err: unknown) => setError(err instanceof Error ? err.message : 'Could not load today.'))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    let cancelled = false;
    apiRequest<RoadmapToday>('/api/roadmap/today')
      .then((data) => {
        if (!cancelled) setToday(data);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Could not load today.');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const logSentence = async (task: RoadmapTodayTask) => {
    if (!today) return;
    setLogging(true);
    try {
      await apiRequest('/api/roadmap/progress', {
        method: 'PATCH',
        body: JSON.stringify({ level: today.plan.active_level, skill: 'sentences', item_key: today.date, note: task.description }),
      });
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not log the sentence.');
    } finally {
      setLogging(false);
    }
  };

  if (loading && !today) {
    return (
      <div className="view-frame">
        <p className="kicker">Loading daily directive...</p>
      </div>
    );
  }
  if (!today) {
    return (
      <div className="view-frame">
        <p className="border-l-2 border-status-new pl-3 text-sm text-status-new">{error ?? 'Could not load today.'}</p>
      </div>
    );
  }

  const openTask = (task: RoadmapTodayTask) => {
    const target = roadmapActionView(task.action);
    if (target) onNavigate(target, task.practice_test_id ?? undefined);
  };

  const doneCount = today.tasks.filter((task) => task.status === 'done').length;
  const readyCount = today.tasks.filter((task) => task.status === 'available').length;

  return (
    <div className="view-frame">
      <section className="paper-panel relative overflow-hidden">
        <div aria-hidden="true" className="pointer-events-none absolute -right-4 top-1/2 -translate-y-1/2 select-none font-jp text-[12rem] leading-none text-deck-text/[0.035] md:-right-2">
          今日
        </div>
        <div className="relative grid gap-8 p-5 md:grid-cols-[1.35fr_1fr] md:p-9">
          <div className="flex flex-col justify-between gap-8">
            <div>
              <div className="kicker flex items-center gap-3">
                <span className="h-px w-10 bg-deck-accent" />
                Daily directive / {today.date}
              </div>
              <h2 className="mt-5 font-display text-5xl leading-[0.88] tracking-tight md:text-7xl">
                Today<span className="text-deck-accent">.</span>
              </h2>
              <div className="mt-5 flex flex-wrap items-center gap-3">
                <span className="stamp">{today.plan.active_level}</span>
                <p className="max-w-md text-sm leading-6 text-deck-muted">
                  One clear path. Real tasks only, with content gaps labelled honestly.
                </p>
              </div>
            </div>
            <div className="flex flex-wrap gap-2">
              <button onClick={() => onNavigate('roadmap')} className="group inline-flex items-center gap-2 border border-deck-border px-3 py-2 text-xs font-semibold text-deck-text transition-colors hover:border-deck-muted">
                View roadmap
                <ArrowUpRight size={14} className="text-deck-muted transition-transform group-hover:-translate-y-0.5 group-hover:translate-x-0.5" />
              </button>
              {!today.plan.onboarded && (
                <button onClick={onOpenOnboarding} className="bg-deck-text px-3 py-2 text-xs font-semibold text-deck-bg transition-opacity hover:opacity-90">
                  Set plan
                </button>
              )}
            </div>
          </div>

          <div className="grid grid-cols-2 gap-px border border-deck-border bg-deck-border">
            <div className="stat-cell">
              <p className="kicker">Level</p>
              <p className="mt-6 font-display text-4xl">{today.plan.active_level}</p>
              <p className="mt-2 text-[11px] text-deck-muted">active track</p>
            </div>
            <div className="stat-cell">
              <p className="kicker">Daily</p>
              <p className="mt-6 font-display text-4xl">{today.plan.daily_minutes}<span className="ml-1 text-base text-deck-muted">m</span></p>
              <p className="mt-2 text-[11px] text-deck-muted">study rhythm</p>
            </div>
            <div className="stat-cell">
              <p className="kicker">Streak</p>
              <p className="mt-6 font-display text-4xl">{today.streak}<span className="ml-1 text-base text-deck-muted">d</span></p>
              <p className="mt-2 text-[11px] text-deck-muted">unbroken run</p>
            </div>
            <div className="stat-cell">
              <p className="kicker">Queue</p>
              <p className="mt-6 font-display text-4xl">{doneCount}<span className="text-base text-deck-muted">/{today.tasks.length}</span></p>
              <p className="mt-2 text-[11px] text-deck-muted">{readyCount} ready now</p>
            </div>
          </div>
        </div>
      </section>

      {!today.plan.onboarded && (
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-l-2 border-deck-brass bg-deck-brass/5 px-4 py-3">
          <div>
            <p className="text-sm font-medium text-deck-brass">Your study plan is not set yet.</p>
            <p className="mt-1 text-xs text-deck-muted">Choose a level and daily time to make Today's targets purposeful.</p>
          </div>
          <button onClick={onOpenOnboarding} className="border border-deck-brass/40 px-3 py-2 text-xs font-semibold text-deck-brass transition-colors hover:bg-deck-brass/10">Set plan</button>
        </div>
      )}

      {error && <p className="mt-4 border-l-2 border-status-new pl-3 text-sm text-status-new">{error}</p>}

      <div className="mt-9 flex flex-wrap items-end justify-between gap-4 border-b border-deck-border pb-4">
        <div>
          <p className="kicker">Work queue</p>
          <h3 className="mt-2 font-display text-3xl">Today's moves</h3>
        </div>
        <p className="kicker">{readyCount} ready / {today.tasks.length} total</p>
      </div>

      <div className="mt-4 space-y-3">
        {today.tasks.map((task, index) => {
          const target = roadmapActionView(task.action);
          const accent = task.status === 'done' ? 'bg-deck-moss' : task.status === 'available' ? 'bg-deck-accent' : 'bg-deck-border';
          return (
            <article
              key={task.key}
              className={`group relative overflow-hidden border bg-deck-surface/80 transition-colors ${
                task.status === 'gap' ? 'border-dashed border-deck-border/70' : 'border-deck-border hover:border-deck-muted/60'
              }`}
            >
              <div className={`absolute inset-y-0 left-0 w-1 ${accent}`} />
              <div className="grid gap-4 p-4 pl-5 md:grid-cols-[44px_minmax(0,1fr)_auto] md:items-center md:p-5 md:pl-6">
                <span className="font-display text-2xl text-deck-muted/45">{String(index + 1).padStart(2, '0')}</span>
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <h4 className="font-medium text-deck-text">{task.title}</h4>
                    {roadmapBadge(task.status)}
                  </div>
                  <p className={`mt-1 text-sm leading-6 ${task.kind === 'sentence' ? 'font-jp' : ''} text-deck-muted`}>{task.description}</p>
                  {task.sentence_translation && <p className="mt-1 text-xs text-deck-muted/65">{task.sentence_translation}</p>}
                  {task.kind === 'sentence' && task.details.goal && (
                    <p className="mt-2 text-[11px] tabular-nums text-deck-muted">{task.details.checkins ?? 0}/{task.details.goal} sentence check-ins</p>
                  )}
                </div>
                <div className="flex flex-wrap items-center gap-2 md:justify-end">
                  {task.count > 0 && (
                    <span className="mr-1 text-xs tabular-nums text-deck-muted">
                      {task.target ? `${task.target} / ` : ''}{task.count} {task.unit}
                    </span>
                  )}
                  {task.kind === 'sentence' && task.status === 'available' && (
                    <button onClick={() => void logSentence(task)} disabled={logging} className="border border-deck-border px-3 py-2 text-xs transition-colors hover:border-deck-muted disabled:opacity-50">
                      {logging ? 'Logging...' : 'Log check-in'}
                    </button>
                  )}
                  {target && task.status === 'available' && (
                    <button onClick={() => openTask(task)} className="inline-flex items-center gap-1.5 bg-deck-accent px-3 py-2 text-xs font-semibold text-deck-bg transition-opacity hover:opacity-90">
                      Open
                      <ArrowUpRight size={13} />
                    </button>
                  )}
                </div>
              </div>
            </article>
          );
        })}
      </div>

      <div className="mt-6 flex flex-wrap items-center justify-between gap-3 border-t border-deck-border pt-4 text-sm">
        <button onClick={() => onNavigate('roadmap')} className="inline-flex items-center gap-1.5 text-deck-muted transition-colors hover:text-deck-text">
          Full roadmap
          <ArrowUpRight size={14} />
        </button>
        {today.next_level && (
          <span className="text-xs text-deck-muted">
            Next level: <span className="text-deck-text">{today.next_level}</span>
            <button onClick={() => onNavigate('roadmap')} className="ml-2 underline underline-offset-4 hover:text-deck-text">Review plan</button>
          </span>
        )}
      </div>
    </div>
  );
}

function RoadmapView({ onNavigate, onOpenOnboarding, onPlanChanged }: { onNavigate: (view: ViewMode, testId?: number) => void; onOpenOnboarding: () => void; onPlanChanged: () => void }) {
  const [levels, setLevels] = useState<RoadmapLevel[]>([]);
  const [plan, setPlan] = useState<RoadmapPlan | null>(null);
  const [level, setLevel] = useState<RoadmapLevelCode>('N5');
  const [minutes, setMinutes] = useState(20);
  const [targetDate, setTargetDate] = useState('');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    Promise.all([apiRequest<RoadmapLevel[]>('/api/roadmap'), apiRequest<RoadmapToday>('/api/roadmap/today')])
      .then(([rows, today]) => {
        if (cancelled) return;
        setLevels(rows);
        setPlan(today.plan);
        setLevel(today.plan.active_level);
        setMinutes(today.plan.daily_minutes);
        setTargetDate(today.plan.target_date ?? '');
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Could not load the roadmap.');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const putPlan = async (body: Record<string, unknown>) => {
    setSaving(true);
    setError(null);
    try {
      const saved = await apiRequest<RoadmapPlan>('/api/roadmap/plan', { method: 'PUT', body: JSON.stringify(body) });
      setPlan(saved);
      setLevel(saved.active_level);
      setLevels((current) => current.map((row) => ({ ...row, active: row.level === saved.active_level })));
      onPlanChanged();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save the plan.');
    } finally {
      setSaving(false);
    }
  };

  if (loading && levels.length === 0) {
    return (
      <div className="view-frame">
        <p className="kicker">Loading roadmap...</p>
      </div>
    );
  }

  return (
    <div className="view-frame">
      <header className="relative overflow-hidden border-b border-deck-border pb-8">
        <div aria-hidden="true" className="pointer-events-none absolute -right-2 -top-6 select-none font-jp text-[11rem] leading-none text-deck-text/[0.03]">
          道
        </div>
        <div className="relative flex flex-wrap items-end justify-between gap-8">
          <div className="max-w-3xl">
            <p className="kicker flex items-center gap-3">
              <span className="h-px w-10 bg-deck-accent" />
              Guided path / JLPT
            </p>
            <h2 className="mt-5 font-display text-5xl leading-[0.9] md:text-7xl">
              Roadmap<span className="text-deck-accent">.</span>
            </h2>
            <p className="mt-4 max-w-2xl text-sm leading-6 text-deck-muted">
              Community JLPT labels are approximate. Practice-only and missing content is marked, never padded with fake tasks.
            </p>
            {!plan?.onboarded && (
              <button onClick={onOpenOnboarding} className="mt-4 border border-deck-brass/40 px-3 py-2 text-xs font-semibold text-deck-brass transition-colors hover:bg-deck-brass/10">
                Set plan
              </button>
            )}
          </div>
          <div className="grid w-full max-w-md grid-cols-4 border-l border-t border-deck-border md:w-auto">
            {ROADMAP_LEVELS.map((item) => (
              <div key={item} className={`border-b border-r border-deck-border px-4 py-3 text-center ${plan?.active_level === item ? 'bg-deck-accent/10' : 'bg-deck-bg/25'}`}>
                <p className={`font-display text-2xl ${plan?.active_level === item ? 'text-deck-accent' : 'text-deck-text/70'}`}>{item}</p>
                <p className="mt-1 text-[9px] uppercase tracking-[0.16em] text-deck-muted">{plan?.active_level === item ? 'active' : 'track'}</p>
              </div>
            ))}
          </div>
        </div>
      </header>

      {plan && (
        <section className="mt-6 border border-deck-border bg-deck-surface/85">
          <div className="flex items-center justify-between border-b border-deck-border px-4 py-3">
            <p className="kicker">Operating plan</p>
            <span className="flex items-center gap-2 text-[10px] uppercase tracking-[0.16em] text-deck-muted">
              <span className={`h-1.5 w-1.5 rounded-full ${plan.onboarded ? 'bg-deck-moss' : 'bg-deck-brass'}`} />
              {plan.onboarded ? 'Live' : 'Not set'}
            </span>
          </div>
          <div className="grid gap-4 p-4 md:grid-cols-[minmax(120px,1fr)_130px_190px_auto] md:items-end">
            <label className="block">
              <span className="kicker">Active level</span>
              <select value={level} onChange={(event) => setLevel(event.target.value as RoadmapLevelCode)} className="field mt-2">
                {ROADMAP_LEVELS.map((item) => <option key={item} value={item}>{item}</option>)}
              </select>
            </label>
            <label className="block">
              <span className="kicker">Minutes/day</span>
              <input type="number" min={5} max={240} value={minutes} onChange={(event) => setMinutes(Number(event.target.value))} className="field mt-2 tabular-nums" />
            </label>
            <label className="block">
              <span className="kicker">Target date</span>
              <input type="date" value={targetDate} onChange={(event) => setTargetDate(event.target.value)} className="field mt-2" />
            </label>
            <button onClick={() => void putPlan({ active_level: level, daily_minutes: minutes, target_date: targetDate || null })} disabled={saving} className="h-[42px] bg-deck-accent px-5 text-sm font-semibold text-deck-bg transition-opacity hover:opacity-90 disabled:opacity-50">
              {saving ? 'Saving...' : 'Save plan'}
            </button>
          </div>
          {error && <p className="border-t border-deck-border px-4 py-3 text-sm text-status-new">{error}</p>}
        </section>
      )}

      <div className="mt-10 flex flex-wrap items-end justify-between gap-4 border-b border-deck-border pb-4">
        <div>
          <p className="kicker">Level map</p>
          <h3 className="mt-2 font-display text-3xl">Content, honestly marked</h3>
        </div>
        <span className="kicker">{levels.length} levels</span>
      </div>

      <div className="mt-4 space-y-4">
        {levels.map((row) => (
          <section key={row.level} className={`relative overflow-hidden border ${row.active ? 'border-deck-accent/55 bg-deck-surface' : 'border-deck-border bg-deck-surface/70'}`}>
            {row.active && <div className="absolute inset-x-0 top-0 h-px bg-deck-accent" />}
            <div aria-hidden="true" className="pointer-events-none absolute -right-1 top-2 select-none font-display text-[7rem] leading-none text-deck-text/[0.025]">
              {row.level}
            </div>
            <div className="relative p-4 md:p-6">
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="font-display text-3xl">{row.label}</h3>
                    {row.active && <span className="border border-deck-accent/40 bg-deck-accent/10 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-[0.16em] text-deck-accent">Active</span>}
                    {roadmapBadge(row.content_status)}
                    {row.ready_to_advance && <span className="text-[10px] text-deck-moss">Ready to explore next</span>}
                  </div>
                  <p className="mt-2 max-w-3xl text-sm leading-6 text-deck-muted">{row.summary}</p>
                </div>
                <div className="flex items-center gap-3">
                  <span className="font-display text-2xl tabular-nums">{row.progress_percent}<span className="text-sm text-deck-muted">%</span></span>
                  {!row.active && (
                    <button onClick={() => void putPlan({ active_level: row.level })} disabled={saving} className="border border-deck-border px-3 py-2 text-xs font-semibold transition-colors hover:border-deck-accent hover:text-deck-accent disabled:opacity-50">
                      Make active
                    </button>
                  )}
                </div>
              </div>

              <div className="mt-4 grid grid-cols-[auto_1fr] items-center gap-3">
                <span className="kicker">Progress</span>
                <RoadmapProgressBar value={row.progress_percent} />
              </div>

              {row.gaps.length > 0 && (
                <div className="mt-4 flex flex-wrap gap-1.5">
                  {row.gaps.map((gap) => <span key={gap} className="border border-deck-border px-2 py-1 text-[10px] text-deck-muted">Missing: {gap}</span>)}
                </div>
              )}

              <div className="mt-5 grid gap-2 sm:grid-cols-2">
                {row.skills.map((skill) => {
                  const target = roadmapActionView(skill.action);
                  return (
                    <div key={skill.skill} className="border border-deck-border/80 bg-deck-bg/50 p-3.5">
                      <div className="flex items-start justify-between gap-2">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="text-sm font-medium">{skill.label}</span>
                          {roadmapBadge(skill.availability)}
                        </div>
                        {target && (
                          <button onClick={() => onNavigate(target)} className="inline-flex items-center gap-1 text-[10px] font-semibold uppercase tracking-[0.12em] text-deck-muted transition-colors hover:text-deck-accent">
                            Open
                            <ArrowUpRight size={11} />
                          </button>
                        )}
                      </div>
                      <p className="mt-2 text-xs leading-5 text-deck-muted">{skill.detail}</p>
                      {skill.progress_percent !== null && <div className="mt-3"><RoadmapProgressBar value={skill.progress_percent} /></div>}
                    </div>
                  );
                })}
              </div>
            </div>
          </section>
        ))}
      </div>
    </div>
  );
}

// --- MAIN APP COMPONENT ---
export default function App() {
  const [vocabStatuses, setVocabStatuses] = useState<Record<string, WordStatus>>(() =>
    readStored('kotoba_vocab', {})
  );
  const [dictCache, setDictCache] = useState<Record<string, DictEntry>>(() =>
    readStored('kotoba_dict_cache', {})
  );
  const [viewMode, setViewMode] = useState<ViewMode>('today');
  const [searchQuery, setSearchQuery] = useState('');
  const [practiceTestId, setPracticeTestId] = useState<number | null>(null);
  const [roadmapVersion, setRoadmapVersion] = useState(0);
  const [onboardingPlan, setOnboardingPlan] = useState<RoadmapPlan | null>(null);
  const [showOnboarding, setShowOnboarding] = useState(false);

  const [selectedWord, setSelectedWord] = useState<string | null>(null);
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);
  const currentMeta = VIEW_META[viewMode];
  const todayLabel = useMemo(
    () => new Date().toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: '2-digit' }).toUpperCase(),
    []
  );

  // Save to LocalStorage
  useEffect(() => {
    localStorage.setItem('kotoba_vocab', JSON.stringify(vocabStatuses));
  }, [vocabStatuses]);

  useEffect(() => {
    localStorage.setItem('kotoba_dict_cache', JSON.stringify(dictCache));
  }, [dictCache]);

  useEffect(() => {
    let cancelled = false;
    apiRequest<RoadmapToday>('/api/roadmap/today')
      .then((today) => {
        if (cancelled || today.plan.onboarded) return;
        setOnboardingPlan(today.plan);
        setShowOnboarding(true);
      })
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, [roadmapVersion]);

  useEffect(() => {
    const controller = new AbortController();
    fetch('/api/vocab?limit=5000', { signal: controller.signal })
      .then((response) => (response.ok ? (response.json() as Promise<VocabItem[]>) : []))
      .then((items) => {
        if (!Array.isArray(items) || items.length === 0) return;
        setVocabStatuses((prev) => {
          const next = { ...prev };
          for (const item of items) next[item.surface] = item.state;
          return next;
        });
      })
      .catch(() => undefined);
    return () => controller.abort();
  }, []);

  const updateWordStatus = (word: string, status: WordStatus) => {
    setVocabStatuses(prev => ({ ...prev, [word]: status }));
    void apiRequest<VocabItem>('/api/vocab', {
      method: 'POST',
      body: JSON.stringify({ surface: word, state: status }),
    }).catch(() => undefined);
  };

  const updateCache = useCallback((word: string, entry: DictEntry) => {
    setDictCache(prev => ({ ...prev, [word]: entry }));
  }, []);

  const navigateTo = useCallback((view: ViewMode, testId?: number) => {
    setPracticeTestId(testId ?? null);
    setViewMode(view);
    setIsSidebarOpen(false);
  }, []);

  const handleOnboardingSaved = useCallback((saved: RoadmapPlan) => {
    setOnboardingPlan(saved);
    setShowOnboarding(false);
    setRoadmapVersion((value) => value + 1);
    setViewMode('today');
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
        if (parsed.vocabStatuses) {
          setVocabStatuses(parsed.vocabStatuses);
          void apiRequest<unknown>('/api/vocab/import/legacy', {
            method: 'POST',
            body: JSON.stringify({
              vocabStatuses: parsed.vocabStatuses,
              dictCache: parsed.dictCache ?? {},
            }),
          }).catch(() => undefined);
        }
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
      if (viewMode === 'all' || viewMode === 'stats' || viewMode === 'study' || viewMode === 'dictionary' || viewMode === 'kanji' || viewMode === 'sentences') return true;

      const tokens = tokenize(phrase.jp).filter(t => t.isWordLike).map(t => t.segment);
      if (viewMode === 'new') return tokens.some(t => vocabStatuses[t] === 'new');
      if (viewMode === 'seen') return tokens.some(t => vocabStatuses[t] === 'seen');
      if (viewMode === 'known') return tokens.some(t => vocabStatuses[t] === 'known');

      return true;
    });
  }, [searchQuery, viewMode, vocabStatuses]);

  // --- RENDERERS ---
  return (
    <div className="relative flex h-screen overflow-hidden bg-deck-bg font-sans text-deck-text">
      <div className="app-atmosphere" aria-hidden="true" />

      {isSidebarOpen && (
        <button
          aria-label="Close navigation"
          onClick={() => setIsSidebarOpen(false)}
          className="fixed inset-0 z-40 cursor-default bg-black/65 backdrop-blur-sm md:hidden"
        />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-50 w-[276px] shrink-0 border-r border-deck-border bg-deck-surface/95 backdrop-blur-xl transition-transform duration-300 md:sticky md:top-0 md:z-20 md:h-screen md:translate-x-0 ${
          isSidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex h-full flex-col">
          <div className="border-b border-deck-border px-5 pb-5 pt-6">
            <div className="flex items-start justify-between gap-3">
              <button onClick={() => navigateTo('today')} className="group flex items-center gap-3 text-left">
                <span className="flex h-10 w-10 items-center justify-center border border-deck-accent/50 bg-deck-accent/10 font-jp text-lg text-deck-accent transition-colors group-hover:bg-deck-accent group-hover:text-deck-bg">言</span>
                <span>
                  <span className="block font-display text-2xl leading-none">Kotoba</span>
                  <span className="mt-1 block text-[9px] uppercase tracking-[0.25em] text-deck-muted">Everywhere</span>
                </span>
              </button>
              <button onClick={() => setIsSidebarOpen(false)} className="p-1 text-deck-muted md:hidden" aria-label="Close navigation">
                <X size={18} />
              </button>
            </div>
            <p className="mt-5 font-jp text-[10px] tracking-[0.42em] text-deck-muted/60">言葉はどこにでも</p>
          </div>

          <nav className="flex-1 overflow-y-auto px-3 py-5">
            <p className="kicker px-3 pb-2 text-deck-muted/60">Daily</p>
            <div className="space-y-1">
              <SidebarBtn index="01" icon={<Target size={17} />} label="Today" active={viewMode === 'today'} onClick={() => navigateTo('today')} />
              <SidebarBtn index="02" icon={<BookOpen size={17} />} label="Roadmap" active={viewMode === 'roadmap'} onClick={() => navigateTo('roadmap')} />
            </div>

            <div className="nav-rule my-4" />
            <p className="kicker px-3 pb-2 text-deck-muted/60">Library</p>
            <div className="space-y-1">
              <SidebarBtn index="03" icon={<Library size={17} />} label="All Phrases" active={viewMode === 'all'} onClick={() => setViewMode('all')} />
              <SidebarBtn index="04" icon={<Search size={17} />} label="Dictionary" active={viewMode === 'dictionary'} onClick={() => setViewMode('dictionary')} />
              <SidebarBtn index="05" icon={<PenTool size={17} />} label="Kanji" active={viewMode === 'kanji'} onClick={() => setViewMode('kanji')} />
              <SidebarBtn index="06" icon={<MessagesSquare size={17} />} label="Sentences" active={viewMode === 'sentences'} onClick={() => setViewMode('sentences')} />
              <SidebarBtn index="07" icon={<FolderOpen size={17} />} label="Vocabulary Vault" active={viewMode === 'vault'} onClick={() => setViewMode('vault')} />
            </div>

            <div className="nav-rule my-4" />
            <p className="kicker px-3 pb-2 text-deck-muted/60">Practice</p>
            <div className="space-y-1">
              <SidebarBtn index="08" icon={<Layers size={17} />} label="Flashcards" active={viewMode === 'flashcards'} onClick={() => setViewMode('flashcards')} />
              <SidebarBtn index="09" icon={<ClipboardList size={17} />} label="N5 Tests" active={viewMode === 'practice'} onClick={() => navigateTo('practice')} />
              <SidebarBtn index="10" icon={<BookOpen size={17} />} label="Study Mode" active={viewMode === 'study'} onClick={() => setViewMode('study')} />
            </div>

            <div className="nav-rule my-4" />
            <p className="kicker px-3 pb-2 text-deck-muted/60">Progress</p>
            <div className="space-y-1">
              <SidebarBtn index="11" icon={<span className="h-2 w-2 rounded-full bg-status-new" />} label="New Words" active={viewMode === 'new'} onClick={() => setViewMode('new')} />
              <SidebarBtn index="12" icon={<span className="h-2 w-2 rounded-full bg-status-seen" />} label="Seen Words" active={viewMode === 'seen'} onClick={() => setViewMode('seen')} />
              <SidebarBtn index="13" icon={<span className="h-2 w-2 rounded-full bg-status-known" />} label="Known Words" active={viewMode === 'known'} onClick={() => setViewMode('known')} />
              <SidebarBtn index="14" icon={<BarChart2 size={17} />} label="JLPT Dashboard" active={viewMode === 'stats'} onClick={() => setViewMode('stats')} />
            </div>
          </nav>

          <div className="border-t border-deck-border p-4">
            <div className="mb-3 flex items-center justify-between">
              <p className="kicker">Settings</p>
              <span className="flex items-center gap-1.5 text-[9px] uppercase tracking-[0.16em] text-deck-muted">
                <span className="h-1.5 w-1.5 rounded-full bg-deck-moss" />
                Local
              </span>
            </div>
            <div className="space-y-1">
              <button onClick={handleExport} className="flex w-full items-center gap-2 px-2 py-1.5 text-xs text-deck-muted transition-colors hover:bg-deck-raised hover:text-deck-text">
                <Download size={13} /> Export backup
              </button>
              <label className="flex w-full cursor-pointer items-center gap-2 px-2 py-1.5 text-xs text-deck-muted transition-colors hover:bg-deck-raised hover:text-deck-text">
                <Upload size={13} /> Import backup
                <input type="file" className="hidden" accept=".json" onChange={handleImport} />
              </label>
              <button
                onClick={() => {
                  if (confirm('Clear all progress? This cannot be undone.')) {
                    setVocabStatuses({});
                    setDictCache({});
                    void apiRequest<void>('/api/vocab', { method: 'DELETE' }).catch(() => undefined);
                  }
                }}
                className="flex w-full items-center gap-2 px-2 py-1.5 text-xs text-status-new/75 transition-colors hover:bg-status-new/10 hover:text-status-new"
              >
                <Trash2 size={13} /> Reset progress
              </button>
            </div>
          </div>
        </div>
      </aside>

      <div className="relative z-10 flex min-w-0 flex-1 flex-col">
        <header className="relative z-20 flex h-16 shrink-0 items-center gap-3 border-b border-deck-border bg-deck-bg/75 px-4 backdrop-blur-xl md:px-6">
          <button onClick={() => setIsSidebarOpen(true)} className="border border-deck-border p-2 text-deck-muted transition-colors hover:text-deck-text md:hidden" aria-label="Open navigation">
            <Menu size={18} />
          </button>
          <div>
            <p className="kicker flex items-center gap-2">
              <span className="font-jp text-xs tracking-normal text-deck-accent">{currentMeta.jp}</span>
              <span className="text-deck-muted/40">/</span>
              Kotoba Everywhere
            </p>
            <p className="mt-0.5 font-display text-lg leading-tight">{currentMeta.label}</p>
          </div>
          <div className="ml-auto flex items-center gap-4">
            <p className="hidden text-[10px] uppercase tracking-[0.18em] text-deck-muted sm:block">{todayLabel}</p>
            <span className="hidden h-4 w-px bg-deck-border sm:block" />
            <span className="flex items-center gap-2 text-[10px] uppercase tracking-[0.16em] text-deck-muted">
              <span className="h-1.5 w-1.5 rounded-full bg-deck-moss" />
              Local-first
            </span>
          </div>
        </header>

        <main className="app-canvas flex-1 overflow-y-auto">
          <div className="min-h-full pb-10">
            {viewMode === 'today' ? (
          <TodayView
            key={`today-${roadmapVersion}`}
            onNavigate={navigateTo}
            onOpenOnboarding={() => setShowOnboarding(true)}
          />
        ) : viewMode === 'roadmap' ? (
          <RoadmapView
            onNavigate={navigateTo}
            onOpenOnboarding={() => setShowOnboarding(true)}
            onPlanChanged={() => setRoadmapVersion((value) => value + 1)}
          />
        ) : viewMode === 'stats' ? (
          <StatsView phrases={PHRASES} statuses={vocabStatuses} />
        ) : viewMode === 'study' ? (
          <StudyMode phrases={filteredPhrases} statuses={vocabStatuses} setSelectedWord={setSelectedWord} />
        ) : viewMode === 'dictionary' ? (
          <DictionaryView />
        ) : viewMode === 'kanji' ? (
          <KanjiView />
        ) : viewMode === 'sentences' ? (
          <SentenceLabView onWordClick={setSelectedWord} />
        ) : viewMode === 'vault' ? (
          <VaultView />
        ) : viewMode === 'flashcards' ? (
          <FlashcardsView />
        ) : viewMode === 'practice' ? (
          <PracticeView initialTestId={practiceTestId} />
        ) : (
          <div className="view-frame" data-mark="句">
            <header className="mb-8">
              <p className="kicker mb-3 flex items-center gap-3">
                <span className="h-px w-10 bg-deck-accent" />
                Encountered language / archive
              </p>
              <h2 className="text-4xl leading-none md:text-5xl">Japanese Phrase Deck</h2>
              <p className="text-deck-muted text-sm mt-3 mb-6">Phrases I've actually encountered</p>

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
        </main>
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

      {showOnboarding && onboardingPlan && (
        <OnboardingModal
          plan={onboardingPlan}
          onSaved={handleOnboardingSaved}
          onSkip={() => setShowOnboarding(false)}
        />
      )}
    </div>
  );
}

// --- SUB-COMPONENTS ---

function SidebarBtn({ index, icon, label, active, onClick }: {
  index: string;
  icon: React.ReactNode;
  label: string;
  active: boolean;
  onClick: () => void;
}) {
  return (
    <button
      onClick={onClick}
      className={`group relative flex w-full items-center gap-3 px-3 py-2 text-left text-[13px] transition-colors ${
        active ? 'bg-deck-text/[0.06] text-deck-text' : 'text-deck-muted hover:bg-deck-raised/70 hover:text-deck-text'
      }`}
    >
      <span className={`absolute inset-y-1 left-0 w-px ${active ? 'bg-deck-accent' : 'bg-transparent'}`} />
      <span className={`w-5 shrink-0 text-center font-mono text-[9px] tracking-tight ${active ? 'text-deck-accent' : 'text-deck-muted/45'}`}>
        {index}
      </span>
      <span className={`shrink-0 ${active ? 'text-deck-accent' : 'text-deck-muted/80 group-hover:text-deck-text'}`}>{icon}</span>
      <span className={`min-w-0 flex-1 truncate ${active ? 'font-medium' : ''}`}>{label}</span>
      {active && <span className="h-1 w-1 shrink-0 rounded-full bg-deck-accent" />}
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

function headline(entry: SearchResult): string {
  const kanji = entry.forms.filter((form) => form.kind !== 'kana').map((form) => form.text);
  return (kanji.length > 0 ? kanji.join(' / ') : entry.forms[0]?.text) ?? '';
}

function DictionaryView() {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<SearchResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [searched, setSearched] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<SearchResult | null>(null);
  const trimmed = query.trim();

  useEffect(() => {
    if (!trimmed) return;
    let cancelled = false;
    const controller = new AbortController();
    const timer = window.setTimeout(() => {
      setLoading(true);
      setError(null);
      fetch(`/api/dict/search?q=${encodeURIComponent(trimmed)}&limit=30`, {
        signal: controller.signal,
      })
        .then((response) => {
          if (!response.ok) throw new Error(`HTTP ${response.status}`);
          return response.json() as Promise<SearchResponse>;
        })
        .then((data) => {
          if (cancelled) return;
          setResults(data.results);
          setSearched(true);
          setSelected(data.results[0] ?? null);
        })
        .catch((err: unknown) => {
          if (cancelled) return;
          if (err instanceof DOMException && err.name === 'AbortError') return;
          setError('Dictionary search failed. Is the backend running?');
          setResults([]);
        })
        .finally(() => {
          if (!cancelled) setLoading(false);
        });
    }, 250);

    return () => {
      cancelled = true;
      controller.abort();
      window.clearTimeout(timer);
    };
  }, [trimmed]);

  return (
    <div className="view-frame" data-mark="辞">
      <header className="mb-8">
        <p className="kicker mb-3 flex items-center gap-3">
          <span className="h-px w-10 bg-deck-accent" />
          Offline lexicon / JMdict
        </p>
        <h2 className="text-4xl leading-none md:text-5xl">Dictionary</h2>
        <p className="text-deck-muted text-sm mt-3 mb-6">Offline search across kanji, kana, romaji, and English.</p>
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-deck-muted w-5 h-5" />
          <input
            autoFocus
            type="text"
            placeholder="食べる, たべる, taberu, to eat..."
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            className="w-full bg-deck-surface border border-deck-border rounded-lg py-3 pl-10 pr-4 text-deck-text focus:outline-none focus:border-deck-muted transition-colors placeholder:text-[#555]"
          />
        </div>
      </header>

      {!trimmed ? (
        <section className="paper-panel relative overflow-hidden">
          <div className="relative grid gap-8 p-6 md:grid-cols-[1fr_auto] md:items-end md:p-10">
            <div>
              <p className="kicker">Search the lexicon</p>
              <p className="mt-4 max-w-lg font-display text-3xl leading-tight md:text-4xl">
                Look up a word, a reading, or a fragment of meaning.
              </p>
              <p className="mt-4 max-w-xl text-sm leading-6 text-deck-muted">
                The local JMdict corpus keeps every lookup offline. Choose a starting point or type above.
              </p>
            </div>
            <div className="grid w-full grid-cols-2 gap-2 md:w-[18rem]">
              {['猫', '食べる', '日本', '学生'].map((item) => (
                <button
                  key={item}
                  onClick={() => setQuery(item)}
                  className="border border-deck-border bg-deck-bg/40 px-4 py-3 text-left transition-colors hover:border-deck-accent/60 hover:bg-deck-accent/5"
                >
                  <span className="font-jp text-2xl">{item}</span>
                  <span className="mt-1 block text-[9px] uppercase tracking-[0.16em] text-deck-muted">example</span>
                </button>
              ))}
            </div>
          </div>
        </section>
      ) : loading ? (
        <div className="py-12 text-center text-deck-muted animate-pulse">Searching...</div>
      ) : error ? (
        <div className="py-12 text-center text-red-400">{error}</div>
      ) : searched && results.length === 0 ? (
        <div className="py-12 text-center text-deck-muted">No results for “{trimmed}”.</div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-[1fr_360px] gap-6 items-start">
          <div className="space-y-3">
            {results.map((result) => (
              <button
                key={result.id}
                onClick={() => setSelected(result)}
                className={`w-full text-left bg-deck-surface border rounded-xl p-4 transition-colors ${
                  selected?.id === result.id ? 'border-deck-muted' : 'border-deck-border hover:border-[#444]'
                }`}
              >
                <div className="flex items-baseline gap-2 flex-wrap">
                  <span className="text-xl font-jp font-semibold">{headline(result)}</span>
                  {result.readings[0] && (
                    <span className="text-sm text-deck-muted font-jp">{result.readings.join(' / ')}</span>
                  )}
                  {result.is_common && (
                    <span className="text-[10px] uppercase tracking-wider px-1.5 py-0.5 rounded bg-deck-border text-deck-muted">
                      common
                    </span>
                  )}
                </div>
                <p className="text-sm text-deck-text/90 mt-2 line-clamp-2">{result.meanings.slice(0, 3).join('; ')}</p>
                {result.pos[0] && <p className="text-xs text-deck-muted mt-2 truncate">{result.pos[0]}</p>}
              </button>
            ))}
          </div>
          <aside className="sticky top-6">
            {selected ? (
              <DictionaryDetail key={selected.id} entry={selected} />
            ) : (
              <div className="text-deck-muted text-sm">Select a result.</div>
            )}
          </aside>
        </div>
      )}
    </div>
  );
}

function DictionaryDetail({ entry }: { entry: SearchResult }) {
  const [providers, setProviders] = useState<ProviderStatus[]>([]);
  const [provider, setProvider] = useState('jotoba');
  const [enrichment, setEnrichment] = useState<ProviderWordResponse | null>(null);
  const [enriching, setEnriching] = useState(false);
  const [providerError, setProviderError] = useState<string | null>(null);
  const query = headline(entry);

  useEffect(() => {
    let cancelled = false;
    fetch('/api/providers')
      .then((response) => (response.ok ? (response.json() as Promise<ProviderStatus[]>) : []))
      .then((data) => {
        if (cancelled) return;
        setProviders(data);
        const first = data.find((item) => item.enabled && item.capabilities.includes('word'));
        if (first) setProvider(first.name);
      })
      .catch(() => {
        if (!cancelled) setProviders([]);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const runEnrichment = async () => {
    setEnriching(true);
    setProviderError(null);
    try {
      const data = await apiRequest<ProviderWordResponse>(
        `/api/providers/word?q=${encodeURIComponent(query)}&provider=${encodeURIComponent(provider)}&limit=5`,
      );
      setEnrichment(data);
    } catch (error) {
      setProviderError(error instanceof Error ? error.message : 'External lookup failed.');
    } finally {
      setEnriching(false);
    }
  };

  const wordProviders = providers.filter((item) => item.capabilities.includes('word'));

  return (
    <div className="bg-deck-surface border border-deck-border rounded-xl p-5">
      <div className="flex items-baseline justify-between gap-2 flex-wrap">
        <h3 className="text-2xl font-jp font-bold">{headline(entry)}</h3>
        {entry.is_common && (
          <span className="text-[10px] uppercase tracking-wider px-1.5 py-0.5 rounded bg-deck-border text-deck-muted">
            common
          </span>
        )}
      </div>
      {entry.readings.length > 0 && (
        <p className="text-sm text-deck-muted font-jp mt-1">{entry.readings.join(' / ')}</p>
      )}
      <div className="mt-4 space-y-4">
        {entry.senses.map((sense, index) => (
          <div key={index} className="border-t border-deck-border pt-3 first:border-t-0 first:pt-0">
            <div className="flex items-center gap-2 flex-wrap mb-1">
              <span className="text-xs text-deck-muted">{index + 1}.</span>
              {sense.pos.map((pos) => (
                <span
                  key={pos}
                  title={pos}
                  className="inline-block max-w-full truncate text-[10px] px-1.5 py-0.5 rounded bg-deck-bg text-deck-muted"
                >
                  {pos}
                </span>
              ))}
              {sense.misc.map((misc) => (
                <span key={misc} className="text-[10px] px-1.5 py-0.5 rounded bg-deck-bg text-status-seen">
                  {misc}
                </span>
              ))}
            </div>
            <p className="text-sm text-deck-text leading-relaxed">{sense.glosses.join('; ')}</p>
            {sense.xref.length > 0 && (
              <p className="text-xs text-deck-muted mt-1">See: {sense.xref.join(', ')}</p>
            )}
          </div>
        ))}
      </div>
      {entry.jlpt && (
        <div className="mt-4 pt-3 border-t border-deck-border text-xs text-status-seen">{entry.jlpt}</div>
      )}

      <div className="mt-4 pt-3 border-t border-deck-border space-y-3">
        <div className="flex items-center justify-between gap-2 flex-wrap">
          <div>
            <div className="text-[10px] uppercase tracking-widest text-deck-muted">External enrichment</div>
            <div className="text-[11px] text-deck-muted">Optional; local results stay primary.</div>
          </div>
          <div className="flex gap-2">
            <select
              value={provider}
              onChange={(event) => setProvider(event.target.value)}
              className="bg-deck-bg border border-deck-border rounded px-2 py-1.5 text-xs text-deck-text"
            >
              {wordProviders.length === 0 && <option value="jotoba">Jotoba</option>}
              {wordProviders.map((item) => (
                <option key={item.name} value={item.name} disabled={!item.enabled}>
                  {item.label}{item.enabled ? '' : ' (off)'}
                </option>
              ))}
            </select>
            <button
              type="button"
              onClick={runEnrichment}
              disabled={enriching}
              className="px-3 py-1.5 rounded bg-deck-bg border border-deck-border text-xs text-deck-text hover:border-[#555] disabled:opacity-50"
            >
              {enriching ? 'Checking...' : 'Enrich'}
            </button>
          </div>
        </div>

        {providerError && <div className="text-xs text-red-400">{providerError}</div>}

        {enrichment && (
          <div className="space-y-2">
            {enrichment.words.length === 0 ? (
              <p className="text-xs text-deck-muted">No external results.</p>
            ) : (
              enrichment.words.map((word) => (
                <div key={`${word.id}-${word.text}`} className="bg-deck-bg border border-deck-border rounded-lg p-3">
                  <div className="flex items-baseline gap-2 flex-wrap">
                    <span className="font-jp text-base">{word.text}</span>
                    {word.reading && <span className="text-xs text-deck-muted font-jp">{word.reading}</span>}
                    {word.jlpt && <span className="text-[10px] text-status-seen">{word.jlpt}</span>}
                    {word.common && <span className="text-[10px] text-deck-muted">common</span>}
                  </div>
                  <p className="text-xs text-deck-text mt-1">{word.meanings.slice(0, 3).join('; ')}</p>
                </div>
              ))
            )}
            <p className="text-[10px] text-deck-muted">
              {enrichment.cached ? 'Cached · ' : ''}{enrichment.attribution}
            </p>
          </div>
        )}
      </div>
    </div>
  );
}

const QUICK_KANJI = ['猫', '日', '食', '水', '人', '大', '学', '生', '語', '車'];

function KanjiView() {
  const [input, setInput] = useState('猫');
  const [literal, setLiteral] = useState('猫');
  const valid = Array.from(input.trim()).length === 1;

  return (
    <div className="view-frame" data-mark="漢">
      <header className="mb-8">
        <p className="kicker mb-3 flex items-center gap-3">
          <span className="h-px w-10 bg-deck-accent" />
          Character study / KanjiVG
        </p>
        <h2 className="text-4xl leading-none md:text-5xl">Kanji</h2>
        <p className="text-deck-muted text-sm mt-3 mb-6">
          Readings, radicals, components, stroke order, and linked vocabulary.
        </p>
        <form
          className="flex gap-2 max-w-md"
          onSubmit={(event) => {
            event.preventDefault();
            const next = input.trim();
            if (Array.from(next).length === 1) setLiteral(next);
          }}
        >
          <input
            type="text"
            value={input}
            maxLength={4}
            onChange={(event) => setInput(event.target.value)}
            placeholder="One kanji, e.g. 猫"
            className="flex-1 bg-deck-surface border border-deck-border rounded-lg py-3 px-4 text-center text-2xl font-jp text-deck-text focus:outline-none focus:border-deck-muted transition-colors placeholder:text-sm placeholder:font-sans placeholder:text-[#555]"
          />
          <button
            type="submit"
            disabled={!valid}
            className="px-5 py-2 rounded-lg bg-deck-text text-deck-bg font-medium disabled:opacity-40 disabled:cursor-not-allowed"
          >
            Look up
          </button>
        </form>
        <div className="flex flex-wrap gap-2 mt-4">
          {QUICK_KANJI.map((item) => (
            <button
              key={item}
              onClick={() => {
                setInput(item);
                setLiteral(item);
              }}
              className={`w-10 h-10 rounded-lg border text-lg font-jp transition-colors ${
                literal === item
                  ? 'border-deck-muted bg-deck-surface text-deck-text'
                  : 'border-deck-border text-deck-muted hover:border-[#555] hover:text-deck-text'
              }`}
            >
              {item}
            </button>
          ))}
        </div>
      </header>

      <KanjiDetail key={literal} literal={literal} />

      <p className="text-[11px] text-deck-muted mt-8 border-t border-deck-border pt-4">
        Kanji data: KANJIDIC2 (CC BY-SA 4.0) · Stroke diagrams: KanjiVG © Ulrich Apel (CC BY-SA 3.0)
      </p>
    </div>
  );
}

function KanjiDetail({ literal }: { literal: string }) {
  const [kanji, setKanji] = useState<KanjiResult | null>(null);
  const [words, setWords] = useState<SearchResult[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [enrichment, setEnrichment] = useState<ProviderKanjiResponse | null>(null);
  const [enriching, setEnriching] = useState(false);
  const [providerError, setProviderError] = useState<string | null>(null);

  const runEnrichment = async () => {
    setEnriching(true);
    setProviderError(null);
    try {
      const data = await apiRequest<ProviderKanjiResponse>(
        `/api/providers/kanji/${encodeURIComponent(literal)}?provider=jotoba`,
      );
      setEnrichment(data);
    } catch (err) {
      setProviderError(err instanceof Error ? err.message : 'External lookup failed.');
    } finally {
      setEnriching(false);
    }
  };

  useEffect(() => {
    let cancelled = false;
    const controller = new AbortController();
    const detailUrl = `/api/kanji/${encodeURIComponent(literal)}`;
    Promise.all([
      fetch(detailUrl, { signal: controller.signal }).then((response) => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json() as Promise<KanjiResult>;
      }),
      fetch(`${detailUrl}/words?limit=24`, { signal: controller.signal })
        .then((response) => (response.ok ? (response.json() as Promise<SearchResult[]>) : []))
        .catch(() => [] as SearchResult[]),
    ])
      .then(([detail, wordList]) => {
        if (cancelled) return;
        setKanji(detail);
        setWords(wordList);
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        if (err instanceof DOMException && err.name === 'AbortError') return;
        setError('Kanji not found. Try another character.');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
      controller.abort();
    };
  }, [literal]);

  if (loading) {
    return <div className="py-16 text-center text-deck-muted animate-pulse">Looking up {literal}...</div>;
  }
  if (error || !kanji) {
    return <div className="py-16 text-center text-red-400">{error ?? 'Kanji not found.'}</div>;
  }

  const facts: Array<{ label: string; value: string | number }> = [];
  if (kanji.stroke_count != null) facts.push({ label: 'Strokes', value: kanji.stroke_count });
  if (kanji.grade != null) facts.push({ label: 'Grade', value: kanji.grade });
  if (kanji.jlpt) facts.push({ label: 'JLPT (old)', value: kanji.jlpt });
  if (kanji.frequency != null) facts.push({ label: 'Frequency', value: `#${kanji.frequency}` });
  if (kanji.radical) facts.push({ label: 'Radical', value: kanji.radical });
  if (kanji.skip) facts.push({ label: 'SKIP', value: kanji.skip });

  return (
    <div className="grid grid-cols-1 lg:grid-cols-[300px_1fr] gap-6 items-start">
      <div className="bg-deck-surface border border-deck-border rounded-xl p-5 flex flex-col items-center">
        <div className="bg-white rounded-xl p-3 w-56 h-56 flex items-center justify-center">
          {kanji.has_svg ? (
            <KanjiSvg literal={literal} />
          ) : (
            <span className="text-7xl font-jp leading-none text-black">{literal}</span>
          )}
        </div>
        <div className="text-4xl font-jp font-semibold mt-4">{literal}</div>
        {facts.length > 0 && (
          <dl className="w-full mt-5 grid grid-cols-2 gap-x-4 gap-y-2 text-sm">
            {facts.map((fact) => (
              <div key={fact.label} className="flex flex-col">
                <dt className="text-[10px] uppercase tracking-wider text-deck-muted">{fact.label}</dt>
                <dd className="font-jp">{fact.value}</dd>
              </div>
            ))}
          </dl>
        )}
      </div>

      <div className="space-y-6">
        <section>
          <h3 className="text-xs font-semibold text-deck-muted uppercase tracking-widest mb-3 border-b border-deck-border pb-1">
            Meaning
          </h3>
          <p className="text-lg">{kanji.meanings.join('; ') || 'No English meaning listed.'}</p>
        </section>

        {(kanji.on_readings.length > 0 || kanji.kun_readings.length > 0 || kanji.nanori.length > 0) && (
          <section>
            <h3 className="text-xs font-semibold text-deck-muted uppercase tracking-widest mb-3 border-b border-deck-border pb-1">
              Readings
            </h3>
            <div className="space-y-2">
              <ReadingRow label="On" values={kanji.on_readings} />
              <ReadingRow label="Kun" values={kanji.kun_readings} />
              <ReadingRow label="Nanori" values={kanji.nanori} />
            </div>
          </section>
        )}

        {kanji.components.length > 0 && (
          <section>
            <h3 className="text-xs font-semibold text-deck-muted uppercase tracking-widest mb-3 border-b border-deck-border pb-1">
              Components
            </h3>
            <div className="flex flex-wrap gap-2">
              {kanji.components.map((item) => (
                <span
                  key={`${item.component}-${item.kind}`}
                  title={item.kind}
                  className={`px-2.5 py-1 rounded-lg text-lg font-jp ${
                    item.kind === 'radical'
                      ? 'bg-deck-bg text-status-seen'
                      : item.kind === 'original'
                        ? 'bg-deck-bg text-deck-muted'
                        : 'bg-deck-bg text-deck-text'
                  }`}
                >
                  {item.component}
                </span>
              ))}
            </div>
          </section>
        )}

        <section>
          <div className="flex items-center justify-between gap-2 flex-wrap mb-3 border-b border-deck-border pb-1">
            <h3 className="text-xs font-semibold text-deck-muted uppercase tracking-widest">
              External enrichment
            </h3>
            <div className="flex items-center gap-2">
              <span className="text-[10px] text-deck-muted">Optional; local data stays primary.</span>
              <button
                type="button"
                onClick={runEnrichment}
                disabled={enriching}
                className="px-3 py-1.5 rounded bg-deck-surface border border-deck-border text-xs text-deck-text hover:border-[#555] disabled:opacity-50"
              >
                {enriching ? 'Checking...' : 'Enrich with Jotoba'}
              </button>
            </div>
          </div>
          {providerError && <div className="text-xs text-red-400 mb-2">{providerError}</div>}
          {enrichment ? (
            enrichment.kanji.length === 0 ? (
              <p className="text-sm text-deck-muted">No external kanji result.</p>
            ) : (
              <div className="space-y-3">
                {enrichment.kanji.map((item) => (
                  <div key={item.literal} className="bg-deck-surface border border-deck-border rounded-lg p-3 space-y-2">
                    <div className="flex items-baseline gap-2 flex-wrap">
                      <span className="text-2xl font-jp">{item.literal}</span>
                      {item.stroke_count != null && <span className="text-xs text-deck-muted">{item.stroke_count} strokes</span>}
                      {item.jlpt && <span className="text-[10px] text-status-seen">{item.jlpt}</span>}
                    </div>
                    <p className="text-sm">{item.meanings.join('; ') || 'No external meaning.'}</p>
                    {(item.on_readings.length > 0 || item.kun_readings.length > 0 || item.parts.length > 0) && (
                      <div className="space-y-1">
                        <ReadingRow label="On" values={item.on_readings} />
                        <ReadingRow label="Kun" values={item.kun_readings} />
                        <ReadingRow label="Parts" values={item.parts} />
                      </div>
                    )}
                    {item.similar_kanji.length > 0 && (
                      <p className="text-xs text-deck-muted">Similar: {item.similar_kanji.join(' · ')}</p>
                    )}
                  </div>
                ))}
                <p className="text-[10px] text-deck-muted">
                  {enrichment.cached ? 'Cached · ' : ''}{enrichment.attribution}
                </p>
              </div>
            )
          ) : (
            <p className="text-sm text-deck-muted">Click enrich to query Jotoba without affecting local results.</p>
          )}
        </section>

        <section>
          <h3 className="text-xs font-semibold text-deck-muted uppercase tracking-widest mb-3 border-b border-deck-border pb-1">
            Words with {literal}
          </h3>
          {words.length === 0 ? (
            <p className="text-sm text-deck-muted">No linked dictionary entries yet.</p>
          ) : (
            <div className="space-y-2">
              {words.map((word) => (
                <div key={word.id} className="bg-deck-surface border border-deck-border rounded-lg p-3">
                  <div className="flex items-baseline gap-2 flex-wrap">
                    <span className="text-lg font-jp">{headline(word)}</span>
                    {word.readings[0] && (
                      <span className="text-xs text-deck-muted font-jp">{word.readings.join(' / ')}</span>
                    )}
                  </div>
                  <p className="text-sm text-deck-muted mt-1 line-clamp-2">
                    {word.meanings.slice(0, 2).join('; ')}
                  </p>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}

function KanjiSvg({ literal }: { literal: string }) {
  const [failed, setFailed] = useState(false);
  if (failed) {
    return <span className="text-7xl font-jp leading-none text-black">{literal}</span>;
  }
  return (
    <img
      src={`/api/kanji/${encodeURIComponent(literal)}/svg`}
      alt={`Stroke order for ${literal}`}
      className="w-full h-full"
      onError={() => setFailed(true)}
    />
  );
}

function ReadingRow({ label, values }: { label: string; values: string[] }) {
  if (values.length === 0) return null;
  return (
    <div className="flex gap-2 flex-wrap items-baseline">
      <span className="text-xs text-deck-muted w-14 shrink-0">{label}</span>
      {values.map((value) => (
        <span key={value} className="px-2 py-1 bg-deck-bg rounded text-sm font-jp">
          {value}
        </span>
      ))}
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

  if (phrases.length === 0) {
    return (
      <div className="view-frame flex min-h-full items-center justify-center py-10" data-mark="習">
        <div className="paper-panel w-full max-w-3xl px-6 py-16 text-center">
          <p className="kicker">Recall drill / phrase deck</p>
          <h2 className="mt-4 text-4xl leading-none">No phrases to study.</h2>
          <p className="mx-auto mt-4 max-w-sm text-sm leading-6 text-deck-muted">
            Adjust the deck filters or add phrases to begin a recall session.
          </p>
        </div>
      </div>
    );
  }

  const phrase = phrases[idx];
  const tokens = tokenize(phrase.jp);

  const next = () => { setIdx((i) => (i + 1) % phrases.length); setRevealed(false); };
  const prev = () => { setIdx((i) => (i - 1 + phrases.length) % phrases.length); setRevealed(false); };

  return (
    <div className="view-frame flex min-h-full items-center justify-center py-10" data-mark="習">
      <div className="paper-panel w-full max-w-3xl p-6 md:p-12 flex flex-col items-center text-center relative min-h-[400px]">
        <div className="absolute top-5 right-5 text-xs tabular-nums text-deck-muted">
          {idx + 1} / {phrases.length}
        </div>

        <div className="flex-1 flex flex-col justify-center items-center w-full">
          <p className="kicker mb-6">Recall drill / phrase deck</p>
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

const JLPT_STYLES: Record<string, { badge: string; bar: string }> = {
  N5: { badge: 'bg-status-known/15 text-status-known', bar: 'bg-status-known' },
  N4: { badge: 'bg-status-seen/15 text-status-seen', bar: 'bg-status-seen' },
  N3: { badge: 'bg-blue-500/15 text-blue-400', bar: 'bg-blue-500' },
  N2: { badge: 'bg-amber-500/15 text-amber-400', bar: 'bg-amber-500' },
  N1: { badge: 'bg-red-500/15 text-red-400', bar: 'bg-red-500' },
};

function StatsView({ phrases, statuses }: { phrases: Phrase[]; statuses: Record<string, WordStatus> }) {
  const [summary, setSummary] = useState<StatsSummary | null>(null);
  const [jlpt, setJlpt] = useState<JlptStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadStats = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [nextSummary, nextJlpt] = await Promise.all([
        apiRequest<StatsSummary>('/api/stats/summary'),
        apiRequest<JlptStats>('/api/stats/jlpt'),
      ]);
      setSummary(nextSummary);
      setJlpt(nextJlpt);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load dashboard');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    Promise.all([
      apiRequest<StatsSummary>('/api/stats/summary'),
      apiRequest<JlptStats>('/api/stats/jlpt'),
    ])
      .then(([nextSummary, nextJlpt]) => {
        if (cancelled) return;
        setSummary(nextSummary);
        setJlpt(nextJlpt);
      })
      .catch((err) => {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : 'Could not load dashboard');
      })
      .finally(() => {
        if (cancelled) return;
        setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const phraseStats = useMemo(() => {
    const allWords = new Set<string>();
    phrases.forEach((p) => {
      tokenize(p.jp).filter((t) => t.isWordLike).forEach((t) => allWords.add(t.segment));
    });

    let newW = 0, seenW = 0, knownW = 0;
    allWords.forEach((w) => {
      if (statuses[w] === 'new') newW++;
      if (statuses[w] === 'seen') seenW++;
      if (statuses[w] === 'known') knownW++;
    });

    const totalVocab = allWords.size;
    const knownPercent = totalVocab === 0 ? 0 : Math.round((knownW / totalVocab) * 100);

    return { total: phrases.length, unique: totalVocab, newW, seenW, knownW, knownPercent };
  }, [phrases, statuses]);

  const localPct = (count: number) => (phraseStats.unique === 0 ? 0 : (count / phraseStats.unique) * 100);
  const weakCategories = (jlpt?.categories ?? [])
    .filter((category) => category.attempts > 0)
    .sort((a, b) => a.accuracy - b.accuracy)
    .slice(0, 4);
  const activity = summary?.activity ?? [];
  const activityMax = Math.max(1, ...activity.map((day) => day.reviews + day.practice_attempts));

  return (
    <div className="view-frame" data-mark="析">
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 mb-8">
        <div>
          <p className="kicker mb-3 flex items-center gap-3">
            <span className="h-px w-10 bg-deck-accent" />
            Signal / progress
          </p>
          <h2 className="text-4xl leading-none md:text-5xl">JLPT Dashboard</h2>
          <p className="text-deck-muted text-sm mt-3">N5-N1 progress, streaks, accuracy, and weak spots.</p>
        </div>
        <button
          onClick={() => void loadStats()}
          disabled={loading}
          className="inline-flex items-center justify-center gap-2 rounded-lg border border-deck-border bg-deck-surface px-4 py-2 text-sm text-deck-muted hover:text-deck-text hover:border-deck-muted transition-colors disabled:opacity-60"
        >
          <RefreshCw size={15} className={loading ? 'animate-spin' : ''} /> Refresh
        </button>
      </div>

      {error && (
        <div className="mb-6 rounded-xl border border-red-500/30 bg-red-500/10 px-4 py-3 text-sm text-red-300">
          {error}
        </div>
      )}

      {loading && !summary ? (
        <div className="rounded-xl border border-deck-border bg-deck-surface p-8 text-center text-deck-muted">
          Loading dashboard...
        </div>
      ) : summary ? (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-4">
            <StatCard title="Study Streak" value={`${summary.study_streak}d`} color="text-status-seen" />
            <StatCard title="Review Accuracy" value={`${summary.review_accuracy}%`} color="text-status-known" />
            <StatCard title="Due Now" value={summary.due_cards} />
            <StatCard title="Practice Accuracy" value={`${summary.practice_accuracy}%`} />
          </div>

          <div className="flex flex-wrap gap-x-6 gap-y-2 text-sm text-deck-muted mb-8">
            <span><b className="text-deck-text">{summary.total_vocab}</b> tracked words</span>
            <span><b className="text-deck-text">{summary.known_vocab}</b> known</span>
            <span><b className="text-deck-text">{summary.total_reviews}</b> reviews</span>
            <span><b className="text-deck-text">{summary.study_days}</b> study days</span>
            <span><b className="text-deck-text">{summary.practice_attempts}</b> practice attempts</span>
            <span>Best streak: <b className="text-deck-text">{summary.longest_streak}d</b></span>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
            <section className="lg:col-span-2 rounded-xl border border-deck-border bg-deck-surface p-6">
              <div className="flex items-start justify-between gap-4 mb-5">
                <div>
                  <h3 className="text-sm font-semibold uppercase tracking-wider text-deck-muted">JLPT Progress</h3>
                  <p className="text-xs text-deck-muted mt-1">Levels use the community OpenJLPT lists; they are unofficial approximations.</p>
                </div>
                <span className="text-xs text-deck-muted whitespace-nowrap">{summary.jlpt_labeled} words labeled</span>
              </div>

              <div className="space-y-4">
                {(jlpt?.levels ?? []).map((level) => {
                  const style = JLPT_STYLES[level.level] ?? JLPT_STYLES.N5;
                  const progress = level.vocab_total === 0 ? 0 : Math.round((level.vocab_known / level.vocab_total) * 100);
                  return (
                    <div key={level.level} className="flex items-center gap-3 flex-wrap">
                      <span className={`inline-flex w-10 justify-center rounded-md px-2 py-1 text-xs font-bold ${style.badge}`}>{level.level}</span>
                      <div className="flex-1 min-w-[12rem]">
                        <div className="flex justify-between text-xs text-deck-muted mb-1">
                          <span>{level.vocab_known} known</span>
                          <span>{level.vocab_total} tracked / {level.dict_total} words</span>
                        </div>
                        <div className="h-2 rounded-full bg-deck-border overflow-hidden">
                          <div className={`h-full rounded-full ${style.bar}`} style={{ width: `${progress}%` }} />
                        </div>
                      </div>
                      <span className="w-14 text-right text-xs text-deck-muted">{level.cards_due} due</span>
                      <span className="w-24 text-right text-xs text-deck-muted">{level.practice_accuracy}% practice</span>
                      <span className="w-20 text-right text-xs text-deck-muted">{level.reviews_total} reviews</span>
                    </div>
                  );
                })}
              </div>

              {summary.unlabeled_vocab > 0 && (
                <p className="mt-5 text-xs text-deck-muted">{summary.unlabeled_vocab} tracked words have no JLPT level.</p>
              )}
            </section>

            <section className="rounded-xl border border-deck-border bg-deck-surface p-6">
              <h3 className="text-sm font-semibold uppercase tracking-wider text-deck-muted mb-1">Weak Categories</h3>
              <p className="text-xs text-deck-muted mb-5">Lowest practice accuracy so far.</p>
              {weakCategories.length === 0 ? (
                <p className="text-sm text-deck-muted">Take a practice test to find weak spots.</p>
              ) : (
                <div className="space-y-4">
                  {weakCategories.map((category) => {
                    const bar = category.accuracy >= 80 ? 'bg-status-known' : category.accuracy >= 60 ? 'bg-status-seen' : 'bg-red-500';
                    return (
                      <div key={category.category}>
                        <div className="flex justify-between text-sm capitalize mb-1">
                          <span>{category.category}</span>
                          <span className="text-deck-muted">{category.accuracy}%</span>
                        </div>
                        <div className="h-2 rounded-full bg-deck-border overflow-hidden">
                          <div className={`h-full rounded-full ${bar}`} style={{ width: `${category.accuracy}%` }} />
                        </div>
                        <p className="mt-1 text-xs text-deck-muted">{category.correct}/{category.questions} questions · {category.attempts} attempts</p>
                      </div>
                    );
                  })}
                </div>
              )}
            </section>
          </div>

          <section className="rounded-xl border border-deck-border bg-deck-surface p-6 mb-8">
            <div className="flex flex-wrap items-center justify-between gap-3 mb-5">
              <div>
                <h3 className="text-sm font-semibold uppercase tracking-wider text-deck-muted">Last 30 Days</h3>
                <p className="text-xs text-deck-muted mt-1">Reviews and practice activity.</p>
              </div>
              <div className="flex items-center gap-4 text-xs text-deck-muted">
                <span className="flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-status-seen"></span> Reviews</span>
                <span className="flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-status-known"></span> Practice</span>
              </div>
            </div>
            <div className="flex items-end gap-1 h-24">
              {activity.map((day) => {
                const reviewHeight = Math.round((day.reviews / activityMax) * 100);
                const practiceHeight = Math.round((day.practice_attempts / activityMax) * 100);
                return (
                  <div
                    key={day.date}
                    className="flex-1 h-full flex flex-col justify-end gap-px rounded-sm hover:bg-deck-border/30"
                    title={`${day.date}: ${day.reviews} reviews, ${day.practice_attempts} practice attempts`}
                  >
                    {day.practice_attempts > 0 && <div className="bg-status-known/80 rounded-sm" style={{ height: `${practiceHeight}%` }} />}
                    {day.reviews > 0 && <div className="bg-status-seen/80 rounded-sm" style={{ height: `${reviewHeight}%` }} />}
                    {day.reviews + day.practice_attempts === 0 && <div className="h-px bg-deck-border" />}
                  </div>
                );
              })}
            </div>
            {activity.length > 0 && (
              <div className="mt-2 flex justify-between text-[10px] text-deck-muted">
                <span>{activity[0].date.slice(5)}</span>
                <span>Today</span>
              </div>
            )}
          </section>

          <section className="border-t border-deck-border pt-8">
            <h3 className="text-sm font-semibold uppercase tracking-wider text-deck-muted mb-1">Local Phrase Deck</h3>
            <p className="text-xs text-deck-muted mb-5">Browser-only progress from the original phrase deck.</p>

            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
              <StatCard title="Total Phrases" value={phraseStats.total} />
              <StatCard title="Unique Words" value={phraseStats.unique} />
              <StatCard title="Known Words" value={phraseStats.knownW} color="text-status-known" />
              <StatCard title="Fluency" value={`${phraseStats.knownPercent}%`} />
            </div>

            <div className="bg-deck-surface border border-deck-border rounded-xl p-6">
              <h3 className="text-sm font-semibold uppercase tracking-wider text-deck-muted mb-4">Vocabulary Distribution</h3>
              <div className="w-full h-4 bg-deck-border rounded-full overflow-hidden flex mb-3">
                <div style={{ width: `${localPct(phraseStats.knownW)}%` }} className="bg-status-known h-full" />
                <div style={{ width: `${localPct(phraseStats.seenW)}%` }} className="bg-status-seen h-full" />
                <div style={{ width: `${localPct(phraseStats.newW)}%` }} className="bg-status-new h-full" />
              </div>
              <div className="flex flex-wrap justify-between gap-2 text-sm">
                <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-status-known"></span> Know ({phraseStats.knownW})</span>
                <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-status-seen"></span> Seen ({phraseStats.seenW})</span>
                <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-status-new"></span> New ({phraseStats.newW})</span>
                <span className="flex items-center gap-1 text-deck-muted"> Unmarked ({phraseStats.unique - phraseStats.knownW - phraseStats.seenW - phraseStats.newW})</span>
              </div>
            </div>
          </section>
        </>
      ) : null}
    </div>
  );
}

function StatCard({ title, value, color = "text-deck-text" }: { title: string; value: string | number; color?: string }) {
  return (
    <div className="stat-cell flex flex-col justify-center border border-deck-border">
      <span className="kicker mb-3">{title}</span>
      <span className={`font-display text-4xl leading-none ${color}`}>{value}</span>
    </div>
  );
}

const STATUS_LABELS: Record<WordStatus, string> = {
  new: 'New',
  seen: 'Seen',
  known: 'Known',
};

const STATUS_BADGES: Record<WordStatus, string> = {
  new: 'bg-status-new/15 text-status-new',
  seen: 'bg-status-seen/15 text-status-seen',
  known: 'bg-status-known/15 text-status-known',
};

function VaultView() {
  const [items, setItems] = useState<VocabItem[]>([]);
  const [collections, setCollections] = useState<VocabCollection[]>([]);
  const [tags, setTags] = useState<VocabTag[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [query, setQuery] = useState('');
  const [stateFilter, setStateFilter] = useState<'all' | 'favorite' | WordStatus>('all');
  const [collectionFilter, setCollectionFilter] = useState<number | 'all'>('all');
  const [tagFilter, setTagFilter] = useState<string>('all');
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [newSurface, setNewSurface] = useState('');
  const [newCollection, setNewCollection] = useState('');
  const [busy, setBusy] = useState(false);

  const refresh = useCallback(async () => {
    try {
      const [nextItems, nextCollections, nextTags] = await Promise.all([
        apiRequest<VocabItem[]>('/api/vocab?limit=5000'),
        apiRequest<VocabCollection[]>('/api/collections'),
        apiRequest<VocabTag[]>('/api/tags'),
      ]);
      setItems(nextItems);
      setCollections(nextCollections);
      setTags(nextTags);
      setSelectedId((current) =>
        current !== null && nextItems.some((item) => item.id === current) ? current : null
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load the vault.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    Promise.all([
      apiRequest<VocabItem[]>('/api/vocab?limit=5000'),
      apiRequest<VocabCollection[]>('/api/collections'),
      apiRequest<VocabTag[]>('/api/tags'),
    ])
      .then(([nextItems, nextCollections, nextTags]) => {
        if (cancelled) return;
        setItems(nextItems);
        setCollections(nextCollections);
        setTags(nextTags);
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : 'Could not load the vault.');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const filtered = useMemo(() => {
    const needle = query.trim().toLowerCase();
    return items.filter((item) => {
      if (stateFilter === 'favorite' && !item.favorite) return false;
      if (stateFilter !== 'all' && stateFilter !== 'favorite' && item.state !== stateFilter) {
        return false;
      }
      if (
        collectionFilter !== 'all' &&
        !item.collections.some((collection) => collection.id === collectionFilter)
      ) {
        return false;
      }
      if (tagFilter !== 'all' && !item.tags.some((tag) => tag.name === tagFilter)) {
        return false;
      }
      if (!needle) return true;
      return (
        item.surface.toLowerCase().includes(needle) ||
        item.normalized.toLowerCase().includes(needle) ||
        item.notes.toLowerCase().includes(needle)
      );
    });
  }, [items, query, stateFilter, collectionFilter, tagFilter]);

  const selected = items.find((item) => item.id === selectedId) ?? null;

  const addWord = async (event: React.FormEvent) => {
    event.preventDefault();
    const surface = newSurface.trim();
    if (!surface) return;
    setBusy(true);
    setError(null);
    try {
      const created = await apiRequest<VocabItem>('/api/vocab', {
        method: 'POST',
        body: JSON.stringify({ surface }),
      });
      setItems((prev) => [created, ...prev.filter((item) => item.id !== created.id)]);
      setSelectedId(created.id);
      setNewSurface('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not add the word.');
    } finally {
      setBusy(false);
    }
  };

  const addCollection = async (event: React.FormEvent) => {
    event.preventDefault();
    const name = newCollection.trim();
    if (!name) return;
    setBusy(true);
    setError(null);
    try {
      await apiRequest<VocabCollection>('/api/collections', {
        method: 'POST',
        body: JSON.stringify({ name }),
      });
      setNewCollection('');
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not add the collection.');
    } finally {
      setBusy(false);
    }
  };

  const deleteCollection = async (collection: VocabCollection) => {
    if (!confirm(`Delete collection “${collection.name}”? Words will be kept.`)) return;
    try {
      await apiRequest<void>(`/api/collections/${collection.id}`, { method: 'DELETE' });
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not delete the collection.');
    }
  };

  const deleteTag = async (tag: VocabTag) => {
    if (!confirm(`Delete tag “${tag.name}”? Words will be kept.`)) return;
    try {
      await apiRequest<void>(`/api/tags/${tag.id}`, { method: 'DELETE' });
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not delete the tag.');
    }
  };

  const exportVault = async () => {
    try {
      const data = await apiRequest<unknown>('/api/vocab/export');
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = 'kotoba_vault_v3.json';
      link.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not export the vault.');
    }
  };

  const importVault = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    event.target.value = '';
    if (!file) return;
    setBusy(true);
    setError(null);
    try {
      const parsed = JSON.parse(await file.text()) as unknown;
      await apiRequest('/api/vocab/import', {
        method: 'POST',
        body: JSON.stringify(parsed),
      });
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not import the vault.');
    } finally {
      setBusy(false);
    }
  };

  const importBrowserProgress = async () => {
    const vocabStatuses = readStored<Record<string, WordStatus>>('kotoba_vocab', {});
    const dictCache = readStored<Record<string, DictEntry>>('kotoba_dict_cache', {});
    if (Object.keys(vocabStatuses).length === 0) {
      setError('No browser progress found to import.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await apiRequest('/api/vocab/import/legacy', {
        method: 'POST',
        body: JSON.stringify({ vocabStatuses, dictCache }),
      });
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not import browser progress.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="view-frame" data-mark="蔵">
      <header className="mb-6 flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="kicker mb-3 flex items-center gap-3">
            <span className="h-px w-10 bg-deck-accent" />
            Personal archive / words
          </p>
          <h2 className="text-4xl leading-none md:text-5xl">Vocabulary Vault</h2>
          <p className="text-deck-muted text-sm mt-3">
            Your saved words, notes, favourites, collections, and tags.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => void exportVault()}
            className="flex items-center gap-2 px-3 py-2 rounded-lg border border-deck-border text-sm text-deck-muted hover:text-deck-text hover:border-[#555] transition-colors"
          >
            <Download size={14} /> Export v3
          </button>
          <label className="flex items-center gap-2 px-3 py-2 rounded-lg border border-deck-border text-sm text-deck-muted hover:text-deck-text hover:border-[#555] transition-colors cursor-pointer">
            <Upload size={14} /> Import v3
            <input type="file" className="hidden" accept=".json" onChange={importVault} />
          </label>
          <button
            onClick={() => void importBrowserProgress()}
            disabled={busy}
            className="flex items-center gap-2 px-3 py-2 rounded-lg border border-deck-border text-sm text-deck-muted hover:text-deck-text hover:border-[#555] transition-colors disabled:opacity-40"
          >
            <RefreshCw size={14} /> Browser progress
          </button>
        </div>
      </header>

      {error && (
        <div className="mb-4 rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-3 text-sm text-red-300">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-[1fr_360px] gap-6 items-start">
        <div className="space-y-4">
          <form onSubmit={addWord} className="flex gap-2">
            <input
              value={newSurface}
              onChange={(event) => setNewSurface(event.target.value)}
              placeholder="Add a word, e.g. 猫"
              className="flex-1 bg-deck-surface border border-deck-border rounded-lg py-2.5 px-4 font-jp text-deck-text focus:outline-none focus:border-deck-muted transition-colors placeholder:font-sans placeholder:text-[#555]"
            />
            <button
              type="submit"
              disabled={busy || !newSurface.trim()}
              className="flex items-center gap-2 px-4 py-2 rounded-lg bg-deck-text text-deck-bg text-sm font-medium disabled:opacity-40 disabled:cursor-not-allowed"
            >
              <Plus size={15} /> Add
            </button>
          </form>

          <div className="grid grid-cols-1 sm:grid-cols-[1fr_auto_auto_auto] gap-2">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-deck-muted w-4 h-4" />
              <input
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="Search words or notes..."
                className="w-full bg-deck-surface border border-deck-border rounded-lg py-2 pl-9 pr-3 text-sm text-deck-text focus:outline-none focus:border-deck-muted transition-colors placeholder:text-[#555]"
              />
            </div>
            <select
              value={stateFilter}
              onChange={(event) => setStateFilter(event.target.value as 'all' | 'favorite' | WordStatus)}
              className="bg-deck-surface border border-deck-border rounded-lg px-3 py-2 text-sm text-deck-text focus:outline-none focus:border-deck-muted"
            >
              <option value="all">All states</option>
              <option value="favorite">Favourites</option>
              <option value="new">New</option>
              <option value="seen">Seen</option>
              <option value="known">Known</option>
            </select>
            <select
              value={collectionFilter}
              onChange={(event) =>
                setCollectionFilter(event.target.value === 'all' ? 'all' : Number(event.target.value))
              }
              className="bg-deck-surface border border-deck-border rounded-lg px-3 py-2 text-sm text-deck-text focus:outline-none focus:border-deck-muted"
            >
              <option value="all">All collections</option>
              {collections.map((collection) => (
                <option key={collection.id} value={collection.id}>
                  {collection.name}
                </option>
              ))}
            </select>
            <select
              value={tagFilter}
              onChange={(event) => setTagFilter(event.target.value)}
              className="bg-deck-surface border border-deck-border rounded-lg px-3 py-2 text-sm text-deck-text focus:outline-none focus:border-deck-muted"
            >
              <option value="all">All tags</option>
              {tags.map((tag) => (
                <option key={tag.id} value={tag.name}>
                  #{tag.name}
                </option>
              ))}
            </select>
          </div>

          {loading ? (
            <div className="py-12 text-center text-deck-muted animate-pulse">Loading vault...</div>
          ) : filtered.length === 0 ? (
            items.length === 0 ? (
              <div className="paper-panel px-6 py-12 text-center">
                <div className="mx-auto flex h-14 w-14 items-center justify-center border border-deck-accent/40 bg-deck-accent/10">
                  <span className="font-jp text-2xl text-deck-accent">蔵</span>
                </div>
                <p className="kicker mt-5">The archive is empty</p>
                <h3 className="mt-3 font-display text-3xl leading-tight">Begin with one word.</h3>
                <p className="mx-auto mt-3 max-w-sm text-sm leading-6 text-deck-muted">
                  Saved words become notes, favourites, collections, and recall cards. They stay on this machine.
                </p>
                <div className="mt-6 flex flex-wrap justify-center gap-2">
                  {['猫', '食べる', '日本', '学生'].map((word) => (
                    <button
                      key={word}
                      type="button"
                      onClick={() => setNewSurface(word)}
                      className="border border-deck-border px-3 py-1.5 font-jp text-sm text-deck-muted transition-colors hover:border-deck-accent/60 hover:text-deck-text"
                    >
                      {word}
                    </button>
                  ))}
                </div>
                <p className="mt-3 text-[11px] text-deck-muted/70">Choose a word, then press Add above.</p>
              </div>
            ) : (
              <div className="paper-panel px-6 py-10 text-center text-sm text-deck-muted">
                No words match these filters.
              </div>
            )
          ) : (
            <div className="space-y-2">
              {filtered.map((item) => (
                <button
                  key={item.id}
                  onClick={() => setSelectedId(item.id)}
                  className={`w-full text-left bg-deck-surface border rounded-xl p-4 transition-colors ${
                    selectedId === item.id
                      ? 'border-deck-muted'
                      : 'border-deck-border hover:border-[#444]'
                  }`}
                >
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="text-xl font-jp font-semibold">{item.surface}</span>
                    <span className={`text-[10px] uppercase tracking-wider px-1.5 py-0.5 rounded ${STATUS_BADGES[item.state]}`}>
                      {STATUS_LABELS[item.state]}
                    </span>
                    {item.favorite && <Star size={14} className="text-status-seen fill-current" />}
                  </div>
                  {item.notes && (
                    <p className="text-sm text-deck-muted mt-1 line-clamp-2">{item.notes}</p>
                  )}
                  {(item.collections.length > 0 || item.tags.length > 0) && (
                    <div className="flex flex-wrap gap-1 mt-2">
                      {item.collections.map((collection) => (
                        <span
                          key={`c-${collection.id}`}
                          className="px-1.5 py-0.5 rounded bg-deck-bg text-[10px] text-deck-muted"
                        >
                          {collection.name}
                        </span>
                      ))}
                      {item.tags.map((tag) => (
                        <span
                          key={`t-${tag.id}`}
                          className="px-1.5 py-0.5 rounded bg-deck-bg text-[10px] text-status-seen"
                        >
                          #{tag.name}
                        </span>
                      ))}
                    </div>
                  )}
                </button>
              ))}
            </div>
          )}
        </div>

        <aside className="space-y-4">
          {selected ? (
            <VaultEditor
              key={`${selected.id}-${selected.updated_at}-${selected.collections
                .map((collection) => collection.id)
                .join(',')}-${selected.tags.map((tag) => tag.id).join(',')}`}
              item={selected}
              collections={collections}
              onSaved={(updated) => {
                setItems((prev) => prev.map((item) => (item.id === updated.id ? updated : item)));
                setSelectedId(updated.id);
              }}
              onDeleted={() => {
                setSelectedId(null);
                void refresh();
              }}
            />
          ) : (
            <div className="bg-deck-surface border border-deck-border rounded-xl p-5 text-sm text-deck-muted">
              Select a word to edit its notes, state, collections, and tags.
            </div>
          )}

          <div className="bg-deck-surface border border-deck-border rounded-xl p-5">
            <h3 className="text-xs font-semibold text-deck-muted uppercase tracking-widest mb-3 border-b border-deck-border pb-1">
              Collections
            </h3>
            <form onSubmit={addCollection} className="flex gap-2 mb-3">
              <input
                value={newCollection}
                onChange={(event) => setNewCollection(event.target.value)}
                placeholder="New collection"
                className="flex-1 min-w-0 bg-deck-bg border border-deck-border rounded-lg px-3 py-1.5 text-sm text-deck-text focus:outline-none focus:border-deck-muted"
              />
              <button
                type="submit"
                disabled={busy || !newCollection.trim()}
                className="px-2.5 py-1.5 rounded-lg bg-deck-border text-sm disabled:opacity-40"
              >
                <Plus size={14} />
              </button>
            </form>
            <div className="space-y-1">
              {collections.length === 0 ? (
                <p className="text-xs text-deck-muted">No collections yet.</p>
              ) : (
                collections.map((collection) => (
                  <div key={collection.id} className="flex items-center justify-between gap-2 text-sm">
                    <span className="truncate">{collection.name}</span>
                    <button
                      onClick={() => void deleteCollection(collection)}
                      className="text-deck-muted hover:text-red-400"
                      title="Delete collection"
                    >
                      <X size={13} />
                    </button>
                  </div>
                ))
              )}
            </div>

            <h3 className="text-xs font-semibold text-deck-muted uppercase tracking-widest mt-5 mb-3 border-b border-deck-border pb-1">
              Tags
            </h3>
            <div className="flex flex-wrap gap-1.5">
              {tags.length === 0 ? (
                <p className="text-xs text-deck-muted">Add tags from a word editor.</p>
              ) : (
                tags.map((tag) => (
                  <span
                    key={tag.id}
                    className="inline-flex items-center gap-1 px-2 py-1 rounded bg-deck-bg text-xs text-status-seen"
                  >
                    <TagIcon size={11} /> {tag.name}
                    <button
                      onClick={() => void deleteTag(tag)}
                      className="text-deck-muted hover:text-red-400"
                      title="Delete tag"
                    >
                      <X size={11} />
                    </button>
                  </span>
                ))
              )}
            </div>
          </div>
        </aside>
      </div>
    </div>
  );
}

const RATING_OPTIONS: Array<{
  rating: number;
  label: string;
  hint: string;
  className: string;
}> = [
  { rating: 1, label: 'Again', hint: '10 min', className: 'border-red-500/40 text-red-300 hover:bg-red-500/10' },
  { rating: 2, label: 'Hard', hint: 'shorter', className: 'border-orange-500/40 text-orange-300 hover:bg-orange-500/10' },
  { rating: 3, label: 'Good', hint: 'on time', className: 'border-status-seen/40 text-status-seen hover:bg-status-seen/10' },
  { rating: 4, label: 'Easy', hint: 'longer', className: 'border-status-known/40 text-status-known hover:bg-status-known/10' },
];

const FORMAT_LABELS: Record<CardFormat, string> = {
  recall: 'Recall',
  recognition: 'Recognition',
  production: 'Production',
};

function elapsedSince(start: number | null): number | null {
  return start === null ? null : Date.now() - start;
}

function SentenceTokenSpan({
  token,
  onClick,
}: {
  token: SentenceToken;
  onClick: (word: string) => void;
}) {
  const showReading = Boolean(token.reading && token.reading !== token.surface);
  const content = showReading ? (
    <ruby>
      {token.surface}
      <rt className="text-[9px] text-deck-muted">{token.reading}</rt>
    </ruby>
  ) : (
    token.surface
  );

  if (token.entry_id === null) {
    return <span className="font-jp">{content}</span>;
  }

  const word = token.lemma || token.surface;
  const meaning = token.entry?.meanings.join('; ');
  return (
    <button
      type="button"
      onClick={() => onClick(word)}
      title={meaning || word}
      className="font-jp border-b border-transparent hover:border-deck-text hover:bg-deck-border/50 rounded-sm px-0.5 transition-colors"
    >
      {content}
    </button>
  );
}

function SentenceLabView({ onWordClick }: { onWordClick: (word: string) => void }) {
  const [query, setQuery] = useState('');
  const [request, setRequest] = useState({ q: '', random: false, nonce: 0 });
  const [sentences, setSentences] = useState<SentenceSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [detail, setDetail] = useState<SentenceDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [extracting, setExtracting] = useState(false);
  const [extractResult, setExtractResult] = useState<SentenceExtractResult | null>(null);

  useEffect(() => {
    let cancelled = false;
    const params = new URLSearchParams({ limit: '20', lang: 'jpn' });
    if (request.q) params.set('q', request.q);
    if (request.random) params.set('random', 'true');
    apiRequest<SentenceListResponse>(`/api/sentences?${params.toString()}`)
      .then((data) => {
        if (cancelled) return;
        setSentences(data.results);
        setTotal(data.total);
        setSelectedId(data.results[0]?.id ?? null);
        setDetail(null);
        setExtractResult(null);
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : 'Could not load sentences.');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [request]);

  useEffect(() => {
    if (selectedId === null) return;
    let cancelled = false;
    apiRequest<SentenceDetail>(`/api/sentences/${selectedId}`)
      .then((data) => {
        if (!cancelled) setDetail(data);
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : 'Could not load this sentence.');
      });
    return () => {
      cancelled = true;
    };
  }, [selectedId, request.nonce]);

  const detailLoading = selectedId !== null && detail === null && !error;

  const runSearch = (random: boolean) => {
    setLoading(true);
    setError(null);
    setRequest((current) => ({
      q: query.trim(),
      random,
      nonce: current.nonce + 1,
    }));
  };

  const selectSentence = (id: number) => {
    if (id === selectedId) return;
    setSelectedId(id);
    setDetail(null);
    setExtractResult(null);
    setError(null);
  };

  const extractWords = async () => {
    if (!detail) return;
    setExtracting(true);
    setError(null);
    try {
      const result = await apiRequest<SentenceExtractResult>(
        `/api/sentences/${detail.id}/extract`,
        {
          method: 'POST',
          body: JSON.stringify({ include_particles: false, state: 'new' }),
        }
      );
      setExtractResult(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not extract words.');
    } finally {
      setExtracting(false);
    }
  };

  return (
    <div className="view-frame" data-mark="文">
      <header className="mb-6">
        <p className="kicker mb-3 flex items-center gap-3">
          <span className="h-px w-10 bg-deck-accent" />
          Corpus / Tatoeba
        </p>
        <h2 className="text-4xl leading-none md:text-5xl">Sentence Laboratory</h2>
        <p className="text-deck-muted text-sm mt-3">
          Tatoeba sentences with token-level readings and dictionary links.
        </p>
      </header>

      <form
        onSubmit={(event) => {
          event.preventDefault();
          runSearch(false);
        }}
        className="flex flex-wrap gap-2 mb-5"
      >
        <div className="relative flex-1 min-w-[220px]">
          <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-deck-muted" />
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search Japanese or English..."
            className="w-full bg-deck-surface border border-deck-border rounded-lg pl-9 pr-3 py-2 text-sm outline-none focus:border-deck-muted"
          />
        </div>
        <button
          type="submit"
          className="px-4 py-2 rounded-lg bg-deck-text text-deck-bg text-sm font-medium"
        >
          Search
        </button>
        <button
          type="button"
          onClick={() => runSearch(true)}
          className="px-4 py-2 rounded-lg border border-deck-border text-sm text-deck-muted hover:text-deck-text"
        >
          Random
        </button>
      </form>

      {error && <p className="text-sm text-red-400 mb-4">{error}</p>}

      {loading ? (
        <div className="py-20 text-center text-deck-muted">Loading sentences...</div>
      ) : sentences.length === 0 ? (
        <div className="bg-deck-surface border border-deck-border rounded-xl p-10 text-center">
          <MessagesSquare size={28} className="mx-auto mb-3 text-deck-muted" />
          <h3 className="text-lg font-semibold mb-1">No sentences found</h3>
          <p className="text-deck-muted text-sm">
            Import Tatoeba data with `python -m app.cli ingest-tatoeba`.
          </p>
        </div>
      ) : (
        <div className="grid gap-6 lg:grid-cols-[340px_1fr]">
          <aside className="bg-deck-surface border border-deck-border rounded-xl p-2 max-h-[72vh] overflow-y-auto">
            <p className="px-2 py-2 text-[10px] uppercase tracking-wider text-deck-muted">
              {total} sentence{total === 1 ? '' : 's'}
            </p>
            {sentences.map((item) => (
              <button
                key={item.id}
                onClick={() => selectSentence(item.id)}
                className={`w-full text-left p-3 rounded-lg border mb-1 transition-colors ${
                  item.id === selectedId
                    ? 'border-deck-text bg-deck-border'
                    : 'border-transparent hover:bg-deck-bg'
                }`}
              >
                <p className="font-jp text-sm leading-relaxed">{item.text}</p>
                <p className="text-xs text-deck-muted mt-1 leading-snug">
                  {item.translation ?? 'No English translation'}
                </p>
                <p className="text-[10px] text-deck-muted mt-1">
                  {item.linked_count}/{item.token_count} tokens linked
                </p>
              </button>
            ))}
          </aside>

          <section className="min-w-0">
            {detailLoading ? (
              <div className="bg-deck-surface border border-deck-border rounded-xl p-10 text-center text-deck-muted">
                Loading sentence...
              </div>
            ) : detail ? (
              <div className="bg-deck-surface border border-deck-border rounded-xl p-5 md:p-6">
                <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
                  <span className="text-[10px] uppercase tracking-wider text-deck-muted">
                    Tatoeba · {detail.license ?? 'CC BY 2.0 FR'}
                  </span>
                  <a
                    href={`https://tatoeba.org/en/sentences/show/${detail.id}`}
                    target="_blank"
                    rel="noreferrer"
                    className="flex items-center gap-1 text-xs text-deck-muted hover:text-deck-text"
                  >
                    Original <ExternalLink size={12} />
                  </a>
                </div>

                <div className="font-jp text-2xl leading-loose tracking-wide">
                  {detail.tokens.map((token) => (
                    <SentenceTokenSpan
                      key={token.ord}
                      token={token}
                      onClick={onWordClick}
                    />
                  ))}
                </div>

                <div className="mt-4 space-y-1 border-t border-deck-border pt-4">
                  {detail.translations.map((translation) => (
                    <p key={translation.id} className="text-sm text-deck-text/90">
                      {translation.text}
                    </p>
                  ))}
                </div>

                <div className="mt-5 flex flex-wrap items-center gap-3">
                  <button
                    onClick={() => void extractWords()}
                    disabled={extracting}
                    className="px-4 py-2 rounded-lg bg-deck-text text-deck-bg text-sm font-medium disabled:opacity-40"
                  >
                    {extracting ? 'Extracting...' : 'Add words to Vault'}
                  </button>
                  <span className="text-xs text-deck-muted">
                    {detail.linked_count}/{detail.token_count} tokens linked
                  </span>
                </div>

                {extractResult && (
                  <div className="mt-4 rounded-lg border border-status-known/40 bg-status-known/10 p-3 text-sm">
                    Added {extractResult.added} word
                    {extractResult.added === 1 ? '' : 's'}
                    {extractResult.existing > 0
                      ? `; ${extractResult.existing} already in the Vault`
                      : ''}
                    {extractResult.words.length > 0 ? `: ${extractResult.words.join('、')}` : '.'}
                  </div>
                )}

                <p className="mt-4 text-xs text-deck-muted">
                  Click any linked word to open the dictionary.
                </p>
              </div>
            ) : (
              <div className="bg-deck-surface border border-deck-border rounded-xl p-10 text-center text-deck-muted">
                Select a sentence to inspect its tokens.
              </div>
            )}
          </section>
        </div>
      )}
    </div>
  );
}

const PRACTICE_CATEGORY_LABELS: Record<PracticeCategory, string> = {
  grammar: 'Grammar',
  vocabulary: 'Vocabulary',
  kanji: 'Kanji',
  reading: 'Reading',
  listening: 'Listening',
};

const PRACTICE_CATEGORIES: { value: PracticeCategory | 'all'; label: string }[] = [
  { value: 'all', label: 'All' },
  { value: 'grammar', label: 'Grammar' },
  { value: 'vocabulary', label: 'Vocabulary' },
  { value: 'kanji', label: 'Kanji' },
  { value: 'reading', label: 'Reading' },
  { value: 'listening', label: 'Listening' },
];

function PracticeView({ initialTestId = null }: { initialTestId?: number | null }) {
  const [tests, setTests] = useState<PracticeTestSummary[]>([]);
  const [category, setCategory] = useState<PracticeCategory | 'all'>('all');
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [test, setTest] = useState<PracticeTest | null>(null);
  const [answers, setAnswers] = useState<Record<number, number>>({});
  const [result, setResult] = useState<PracticeSubmitResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    apiRequest<PracticeTestSummary[]>('/api/practice/tests')
      .then((data) => {
        if (cancelled) return;
        setTests(data);
        if (data.length > 0) {
          const preferred = initialTestId !== null && data.some((item) => item.id === initialTestId)
            ? initialTestId
            : data[0].id;
          setSelectedId((current) => current ?? preferred);
        }
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : 'Could not load N5 tests.');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [initialTestId]);

  useEffect(() => {
    if (selectedId === null) return;
    let cancelled = false;
    apiRequest<PracticeTest>(`/api/practice/tests/${selectedId}`)
      .then((data) => {
        if (cancelled) return;
        setTest(data);
        setAnswers({});
        setResult(null);
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : 'Could not load this test.');
      });
    return () => {
      cancelled = true;
    };
  }, [selectedId]);

  const filtered = useMemo(
    () => (category === 'all' ? tests : tests.filter((item) => item.category === category)),
    [category, tests]
  );

  const detailLoading = selectedId !== null && test?.id !== selectedId;
  const answeredCount = Object.keys(answers).length;
  const complete = test !== null && answeredCount >= test.question_count;
  const totalQuestions = useMemo(
    () => tests.reduce((sum, item) => sum + item.question_count, 0),
    [tests]
  );

  const selectTest = (id: number) => {
    if (id === selectedId) return;
    setSelectedId(id);
    setTest(null);
    setAnswers({});
    setResult(null);
    setError(null);
  };

  const chooseAnswer = (number: number, value: number) => {
    if (result) return;
    setAnswers((current) => ({ ...current, [number]: value }));
  };

  const submit = async () => {
    if (!test || !complete) return;
    setSubmitting(true);
    setError(null);
    try {
      const submitted = await apiRequest<PracticeSubmitResult>(
        `/api/practice/tests/${test.id}/submit`,
        {
          method: 'POST',
          body: JSON.stringify({ answers }),
        }
      );
      setResult(submitted);
      setTests((current) =>
        current.map((item) =>
          item.id === test.id
            ? {
                ...item,
                attempt_count: item.attempt_count + 1,
                best_score: submitted.best_score,
              }
            : item
        )
      );
      setTest((current) =>
        current
          ? {
              ...current,
              attempt_count: current.attempt_count + 1,
              best_score: submitted.best_score,
            }
          : current
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not submit this test.');
    } finally {
      setSubmitting(false);
    }
  };

  const reset = () => {
    setAnswers({});
    setResult(null);
  };

  const optionClass = (number: number, value: number) => {
    const chosen = answers[number] === value;
    const questionResult = result?.results.find((item) => item.number === number);
    if (questionResult) {
      if (questionResult.correct === value) {
        return 'border-status-known bg-status-known/10 text-deck-text';
      }
      if (chosen) {
        return 'border-red-500/60 bg-red-500/10 text-deck-text';
      }
      return 'border-deck-border text-deck-muted';
    }
    return chosen
      ? 'border-deck-text bg-deck-border text-deck-text'
      : 'border-deck-border text-deck-muted hover:border-deck-muted hover:text-deck-text';
  };

  return (
    <div className="view-frame" data-mark="試">
      <header className="mb-6 flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="kicker mb-3 flex items-center gap-3">
            <span className="h-px w-10 bg-deck-accent" />
            Assessment / JLPT N5
          </p>
          <h2 className="text-4xl leading-none md:text-5xl">JLPT N5 Practice</h2>
          <p className="text-deck-muted text-sm mt-3">
            Imported from JTest4You. Take a test, then reveal the answers.
          </p>
        </div>
        <a
          href="https://japanesetest4you.com/category/jlpt-n5/"
          target="_blank"
          rel="noreferrer"
          className="flex items-center gap-2 px-3 py-2 rounded-lg border border-deck-border text-sm text-deck-muted hover:text-deck-text hover:border-[#555] transition-colors"
        >
          <ExternalLink size={14} /> Source
        </a>
      </header>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-6">
        <StatCard title="Tests" value={tests.length} />
        <StatCard title="Questions" value={totalQuestions} />
        <StatCard
          title="Attempted"
          value={tests.filter((item) => item.attempt_count > 0).length}
          color="text-status-seen"
        />
        <StatCard
          title="Best Scores"
          value={tests.filter((item) => item.best_score !== null).length}
          color="text-status-known"
        />
      </div>

      <div className="flex flex-wrap gap-2 mb-5">
        {PRACTICE_CATEGORIES.map((item) => (
          <button
            key={item.value}
            onClick={() => setCategory(item.value)}
            className={`px-3 py-1.5 rounded-lg border text-sm transition-colors ${
              category === item.value
                ? 'border-deck-text bg-deck-border text-deck-text'
                : 'border-deck-border text-deck-muted hover:text-deck-text'
            }`}
          >
            {item.label}
          </button>
        ))}
      </div>

      {error && <p className="text-sm text-red-400 mb-4">{error}</p>}

      {loading ? (
        <div className="py-20 text-center text-deck-muted">Loading N5 tests...</div>
      ) : tests.length === 0 ? (
        <div className="bg-deck-surface border border-deck-border rounded-xl p-10 text-center">
          <ClipboardList size={28} className="mx-auto mb-3 text-deck-muted" />
          <h3 className="text-lg font-semibold mb-1">No tests imported</h3>
          <p className="text-deck-muted text-sm">
            Run `python -m app.cli import-jtest4you-n5` from the backend.
          </p>
        </div>
      ) : (
        <div className="grid gap-6 lg:grid-cols-[320px_1fr]">
          <aside className="bg-deck-surface border border-deck-border rounded-xl p-2 max-h-[70vh] overflow-y-auto">
            {filtered.length === 0 ? (
              <p className="p-4 text-sm text-deck-muted">No tests in this category.</p>
            ) : (
              filtered.map((item) => (
                <button
                  key={item.id}
                  onClick={() => selectTest(item.id)}
                  className={`w-full text-left p-3 rounded-lg border mb-1 transition-colors ${
                    item.id === selectedId
                      ? 'border-deck-text bg-deck-border'
                      : 'border-transparent hover:bg-deck-bg'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-[10px] uppercase tracking-wider text-deck-muted">
                      {PRACTICE_CATEGORY_LABELS[item.category]}
                    </span>
                    <span className="text-[10px] text-deck-muted">
                      {item.question_count} Q
                    </span>
                  </div>
                  <p className="text-sm font-medium mt-1 leading-snug">{item.title}</p>
                  <p className="text-[11px] text-deck-muted mt-1">
                    {item.best_score === null
                      ? 'Not attempted'
                      : `Best ${item.best_score}/${item.question_count} · ${item.attempt_count} attempt${item.attempt_count === 1 ? '' : 's'}`}
                  </p>
                </button>
              ))
            )}
          </aside>

          <section className="min-w-0">
            {detailLoading ? (
              <div className="bg-deck-surface border border-deck-border rounded-xl p-10 text-center text-deck-muted">
                Loading test...
              </div>
            ) : test ? (
              <div className="bg-deck-surface border border-deck-border rounded-xl p-5 md:p-6">
                <div className="flex flex-wrap items-start justify-between gap-3 mb-4">
                  <div>
                    <span className="text-[10px] uppercase tracking-wider text-deck-muted">
                      {PRACTICE_CATEGORY_LABELS[test.category]} · {test.question_count} questions
                    </span>
                    <h3 className="text-lg font-semibold mt-1">{test.title}</h3>
                  </div>
                  <a
                    href={test.url}
                    target="_blank"
                    rel="noreferrer"
                    className="flex items-center gap-1 text-xs text-deck-muted hover:text-deck-text"
                  >
                    Original <ExternalLink size={12} />
                  </a>
                </div>

                {result && (
                  <div className="mb-5 rounded-xl border border-status-known/40 bg-status-known/10 p-4">
                    <p className="text-lg font-semibold">
                      {result.score}/{result.total} correct
                    </p>
                    <p className="text-sm text-deck-muted">
                      Best score: {result.best_score}/{result.total}
                    </p>
                  </div>
                )}

                <div className="space-y-4">
                  {test.blocks.map((block, index) => {
                    if (block.type === 'text') {
                      const text = block.text ?? '';
                      const heading =
                        text.startsWith('Reading Passage') || /^\d+\. Question/.test(text);
                      return (
                        <p
                          key={index}
                          className={`whitespace-pre-wrap leading-relaxed ${
                            heading ? 'text-sm font-semibold text-deck-text pt-2' : 'text-sm text-deck-text'
                          }`}
                        >
                          {text}
                        </p>
                      );
                    }
                    if (block.type === 'audio') {
                      return (
                        <audio
                          key={index}
                          controls
                          preload="none"
                          src={block.src ?? ''}
                          className="w-full"
                        />
                      );
                    }
                    if (block.type === 'image') {
                      return (
                        <img
                          key={index}
                          src={block.src ?? ''}
                          alt={block.alt ?? ''}
                          loading="lazy"
                          className="max-h-96 max-w-full rounded-lg border border-deck-border bg-white p-2"
                        />
                      );
                    }
                    if (block.type !== 'question') return null;
                    const number = block.number ?? 0;
                    const questionResult = result?.results.find(
                      (item) => item.number === number
                    );
                    return (
                      <div
                        key={index}
                        className="rounded-xl border border-deck-border bg-deck-bg p-4"
                      >
                        <div className="flex items-center gap-2 mb-2">
                          <span className="text-[10px] font-semibold px-2 py-0.5 rounded bg-deck-border text-deck-muted">
                            Q{number}
                          </span>
                          {questionResult && (
                            <span
                              className={`text-[10px] font-semibold ${
                                questionResult.is_correct
                                  ? 'text-status-known'
                                  : 'text-red-400'
                              }`}
                            >
                              {questionResult.is_correct ? 'Correct' : 'Incorrect'}
                            </span>
                          )}
                        </div>
                        {block.prompt && (
                          <p className="text-sm whitespace-pre-wrap mb-3">{block.prompt}</p>
                        )}
                        <div className="grid gap-2 sm:grid-cols-2">
                          {(block.options ?? []).map((option) => (
                            <button
                              key={option.value}
                              onClick={() => chooseAnswer(number, option.value)}
                              disabled={result !== null}
                              className={`flex items-start gap-2 text-left px-3 py-2 rounded-lg border text-sm transition-colors disabled:cursor-default ${optionClass(number, option.value)}`}
                            >
                              <span className="w-5 h-5 shrink-0 rounded-full border border-current flex items-center justify-center text-[10px]">
                                {option.value}
                              </span>
                              <span className="whitespace-pre-wrap">{option.text}</span>
                            </button>
                          ))}
                        </div>
                        {questionResult && (
                          <p className="text-xs text-deck-muted mt-2">
                            Answer: {questionResult.correct}
                            {questionResult.explanation
                              ? ` — ${questionResult.explanation}`
                              : ''}
                          </p>
                        )}
                      </div>
                    );
                  })}
                </div>

                {test.new_words.length > 0 && (
                  <details className="mt-5 rounded-xl border border-deck-border p-4">
                    <summary className="text-sm font-semibold cursor-pointer">
                      New words ({test.new_words.length})
                    </summary>
                    <div className="mt-3 grid gap-1 sm:grid-cols-2 text-xs text-deck-muted">
                      {test.new_words.map((word) => (
                        <span key={word}>{word}</span>
                      ))}
                    </div>
                  </details>
                )}

                <div className="mt-6 flex flex-wrap items-center gap-3 border-t border-deck-border pt-4">
                  <button
                    onClick={() => void submit()}
                    disabled={!complete || submitting || result !== null}
                    className="px-4 py-2 rounded-lg bg-deck-text text-deck-bg text-sm font-medium disabled:opacity-40"
                  >
                    {submitting ? 'Checking...' : 'Submit answers'}
                  </button>
                  <button
                    onClick={reset}
                    disabled={submitting}
                    className="flex items-center gap-2 px-3 py-2 rounded-lg border border-deck-border text-sm text-deck-muted hover:text-deck-text disabled:opacity-40"
                  >
                    <RotateCcw size={14} /> Retry
                  </button>
                  <span className="text-xs text-deck-muted">
                    {answeredCount}/{test.question_count} answered
                  </span>
                </div>
              </div>
            ) : (
              <div className="bg-deck-surface border border-deck-border rounded-xl p-10 text-center text-deck-muted">
                Select a test to begin.
              </div>
            )}
          </section>
        </div>
      )}
    </div>
  );
}

function FlashcardsView() {
  const [queue, setQueue] = useState<SrsCard[]>([]);
  const [stats, setStats] = useState<SrsStats | null>(null);
  const [history, setHistory] = useState<SrsReview[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [revealed, setRevealed] = useState(false);
  const [reviewing, setReviewing] = useState(false);
  const [revealStartedAt, setRevealStartedAt] = useState<number | null>(null);
  const [targetInput, setTargetInput] = useState('20');
  const [sessionReviewed, setSessionReviewed] = useState(0);

  const reload = useCallback(async () => {
    try {
      const [nextQueue, nextStats, nextHistory] = await Promise.all([
        apiRequest<SrsCard[]>('/api/srs/queue?limit=50'),
        apiRequest<SrsStats>('/api/srs/stats'),
        apiRequest<SrsReview[]>('/api/srs/reviews?limit=8'),
      ]);
      setQueue(nextQueue);
      setStats(nextStats);
      setHistory(nextHistory);
      setTargetInput(String(nextStats.daily_target));
      setRevealed(false);
      setRevealStartedAt(null);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load flashcards.');
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    Promise.all([
      apiRequest<SrsCard[]>('/api/srs/queue?limit=50'),
      apiRequest<SrsStats>('/api/srs/stats'),
      apiRequest<SrsReview[]>('/api/srs/reviews?limit=8'),
    ])
      .then(([nextQueue, nextStats, nextHistory]) => {
        if (cancelled) return;
        setQueue(nextQueue);
        setStats(nextStats);
        setHistory(nextHistory);
        setTargetInput(String(nextStats.daily_target));
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : 'Could not load flashcards.');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const current = queue[0] ?? null;

  const generateCards = async () => {
    setReviewing(true);
    setError(null);
    try {
      await apiRequest('/api/srs/cards/from-vault', { method: 'POST' });
      await reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not create cards.');
    } finally {
      setReviewing(false);
    }
  };

  const submitRating = async (rating: number) => {
    if (!current) return;
    setReviewing(true);
    setError(null);
    try {
      await apiRequest<SrsReview>(`/api/srs/cards/${current.id}/review`, {
        method: 'POST',
        body: JSON.stringify({
          rating,
          elapsed_ms: elapsedSince(revealStartedAt),
        }),
      });
      setSessionReviewed((value) => value + 1);
      setRevealed(false);
      setRevealStartedAt(null);
      await reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save the review.');
    } finally {
      setReviewing(false);
    }
  };

  const saveTarget = async () => {
    const value = Number(targetInput);
    if (!Number.isFinite(value)) return;
    setReviewing(true);
    setError(null);
    try {
      await apiRequest('/api/srs/settings', {
        method: 'PUT',
        body: JSON.stringify({ daily_target: Math.max(1, Math.round(value)) }),
      });
      await reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save the daily target.');
    } finally {
      setReviewing(false);
    }
  };

  const prompt = current
    ? current.format === 'recall'
      ? current.surface
      : current.meanings.join('; ') || current.notes || current.surface
    : '';

  return (
    <div className="view-frame" data-mark="札">
      <header className="mb-6 flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="kicker mb-3 flex items-center gap-3">
            <span className="h-px w-10 bg-deck-accent" />
            Recall drill / SM-2
          </p>
          <h2 className="text-4xl leading-none md:text-5xl">Flashcards</h2>
          <p className="text-deck-muted text-sm mt-3">
            SM-2 spaced repetition. Reveal the answer, then rate your recall.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => void generateCards()}
            disabled={reviewing}
            className="flex items-center gap-2 px-3 py-2 rounded-lg border border-deck-border text-sm text-deck-muted hover:text-deck-text hover:border-[#555] transition-colors disabled:opacity-40"
          >
            <Plus size={14} /> Cards from Vault
          </button>
          <button
            onClick={() => void reload()}
            disabled={reviewing}
            className="flex items-center gap-2 px-3 py-2 rounded-lg border border-deck-border text-sm text-deck-muted hover:text-deck-text hover:border-[#555] transition-colors disabled:opacity-40"
          >
            <RefreshCw size={14} /> Refresh
          </button>
        </div>
      </header>

      {error && (
        <div className="mb-4 rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-3 text-sm text-red-300">
          {error}
        </div>
      )}

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-6">
        <StatCard title="Due Now" value={stats?.due_count ?? 0} color="text-status-seen" />
        <StatCard title="Today" value={`${stats?.reviewed_today ?? 0}/${stats?.daily_target ?? 20}`} />
        <StatCard title="Accuracy" value={`${stats?.accuracy_today ?? 0}%`} color="text-status-known" />
        <StatCard title="Session" value={sessionReviewed} />
      </div>

      {stats && (
        <div className="bg-deck-surface border border-deck-border rounded-xl p-4 mb-6">
          <div className="flex flex-wrap items-center justify-between gap-3 mb-2">
            <span className="text-xs font-semibold text-deck-muted uppercase tracking-widest">
              Daily target
            </span>
            <div className="flex items-center gap-2">
              <input
                type="number"
                min={1}
                max={500}
                value={targetInput}
                onChange={(event) => setTargetInput(event.target.value)}
                className="w-20 bg-deck-bg border border-deck-border rounded-lg px-2 py-1 text-sm text-deck-text focus:outline-none focus:border-deck-muted"
              />
              <button
                onClick={() => void saveTarget()}
                disabled={reviewing}
                className="px-2.5 py-1.5 rounded-lg bg-deck-border text-sm disabled:opacity-40"
              >
                Save
              </button>
            </div>
          </div>
          <div className="w-full h-2 bg-deck-border rounded-full overflow-hidden">
            <div
              className="h-full bg-status-known transition-all"
              style={{
                width: `${Math.min(
                  100,
                  ((stats.reviewed_today ?? 0) / Math.max(1, stats.daily_target)) * 100
                )}%`,
              }}
            />
          </div>
          <p className="text-xs text-deck-muted mt-2">
            {stats.total_cards} cards · {stats.suspended} suspended · {stats.due_count} waiting
          </p>
        </div>
      )}

      {loading ? (
        <div className="py-16 text-center text-deck-muted animate-pulse">Loading queue...</div>
      ) : current ? (
        <div className="bg-deck-surface border border-deck-border rounded-2xl p-6 md:p-10 min-h-[360px] flex flex-col">
          <div className="flex items-center justify-between gap-2 mb-6">
            <span className="text-[10px] uppercase tracking-widest px-2 py-1 rounded bg-deck-bg text-deck-muted">
              {FORMAT_LABELS[current.format]}
            </span>
            <div className="flex items-center gap-2 text-xs text-deck-muted">
              {current.favorite && <Star size={13} className="text-status-seen fill-current" />}
              <span>{current.reps} reps</span>
              <span>·</span>
              <span>{current.interval_days === 0 ? 'new' : `${current.interval_days}d`}</span>
            </div>
          </div>

          <div className="flex-1 flex flex-col items-center justify-center text-center">
            {current.format === 'recall' ? (
              <p className="text-5xl md:text-6xl font-jp font-semibold leading-tight">
                {current.surface}
              </p>
            ) : (
              <p className="text-2xl md:text-3xl leading-relaxed max-w-2xl">{prompt}</p>
            )}

            {revealed && (
              <div className="mt-8 space-y-2">
                {current.format !== 'recall' && (
                  <p className="text-4xl font-jp font-semibold">{current.surface}</p>
                )}
                {current.reading && (
                  <p className="text-lg text-deck-muted font-jp">{current.reading}</p>
                )}
                {current.meanings.length > 0 && (
                  <p className="text-deck-text">{current.meanings.join('; ')}</p>
                )}
                {current.notes && (
                  <p className="text-sm text-deck-muted italic max-w-xl">{current.notes}</p>
                )}
              </div>
            )}
          </div>

          {!revealed ? (
            <div className="mt-8 flex justify-center">
              <button
                onClick={() => {
                  setRevealed(true);
                  setRevealStartedAt(Date.now());
                }}
                className="flex items-center gap-2 px-6 py-3 rounded-lg bg-deck-border hover:bg-[#333] transition-colors font-medium"
              >
                <Eye size={18} /> Reveal Answer
              </button>
            </div>
          ) : (
            <div className="mt-8 grid grid-cols-2 md:grid-cols-4 gap-2">
              {RATING_OPTIONS.map((option) => (
                <button
                  key={option.rating}
                  onClick={() => void submitRating(option.rating)}
                  disabled={reviewing}
                  className={`px-3 py-2.5 rounded-lg border text-sm transition-colors disabled:opacity-40 ${option.className}`}
                >
                  <span className="block font-medium">{option.label}</span>
                  <span className="block text-[10px] opacity-70">{option.hint}</span>
                </button>
              ))}
            </div>
          )}
        </div>
      ) : (
        <div className="bg-deck-surface border border-deck-border rounded-2xl p-10 text-center">
          <Target size={28} className="mx-auto mb-3 text-deck-muted" />
          <h3 className="text-lg font-semibold mb-1">
            {stats?.total_cards ? 'All caught up' : 'No cards yet'}
          </h3>
          <p className="text-deck-muted text-sm mb-5">
            {stats?.total_cards
              ? 'Nothing is due right now. Come back later or add more words.'
              : 'Generate recall cards from the words already saved in your Vault.'}
          </p>
          <button
            onClick={() => void generateCards()}
            disabled={reviewing}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-deck-text text-deck-bg text-sm font-medium disabled:opacity-40"
          >
            <Layers size={15} /> Create cards from Vault
          </button>
        </div>
      )}

      {history.length > 0 && (
        <section className="mt-6">
          <h3 className="text-xs font-semibold text-deck-muted uppercase tracking-widest mb-2">
            Recent reviews
          </h3>
          <div className="bg-deck-surface border border-deck-border rounded-xl divide-y divide-deck-border">
            {history.map((review) => (
              <div key={review.id} className="flex items-center justify-between gap-3 px-4 py-2.5 text-sm">
                <div className="flex items-center gap-2 min-w-0">
                  <span className="font-jp font-semibold truncate">{review.card.surface}</span>
                  <span className="text-xs text-deck-muted truncate">
                    {review.card.meanings.slice(0, 2).join('; ')}
                  </span>
                </div>
                <div className="flex items-center gap-2 shrink-0 text-xs text-deck-muted">
                  <span className={review.rating >= 3 ? 'text-status-known' : 'text-red-400'}>
                    {RATING_OPTIONS.find((option) => option.rating === review.rating)?.label ?? review.rating}
                  </span>
                  <span>{new Date(review.reviewed_at).toLocaleDateString()}</span>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      <p className="text-[11px] text-deck-muted mt-8 border-t border-deck-border pt-4 flex items-center gap-2">
        <Check size={12} /> Scheduling is deterministic SM-2: again 10 min, then 1, 6, and ease-grown intervals.
        <RotateCcw size={12} /> Cards are created per word from the Vault.
      </p>
    </div>
  );
}

function VaultEditor({ item, collections, onSaved, onDeleted }: {
  item: VocabItem;
  collections: VocabCollection[];
  onSaved: (item: VocabItem) => void;
  onDeleted: () => void;
}) {
  const [state, setState] = useState<WordStatus>(item.state);
  const [notes, setNotes] = useState(item.notes);
  const [favorite, setFavorite] = useState(item.favorite);
  const [collectionIds, setCollectionIds] = useState<number[]>(
    item.collections.map((collection) => collection.id)
  );
  const [tagsText, setTagsText] = useState(item.tags.map((tag) => tag.name).join(', '));
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [cardMessage, setCardMessage] = useState<string | null>(null);
  const [cardFormat, setCardFormat] = useState<CardFormat>('recall');

  const addCard = async () => {
    setSaving(true);
    setError(null);
    setCardMessage(null);
    try {
      await apiRequest<SrsCard>('/api/srs/cards', {
        method: 'POST',
        body: JSON.stringify({ vocab_item_id: item.id, format: cardFormat }),
      });
      setCardMessage('Recall card ready.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not add the flashcard.');
    } finally {
      setSaving(false);
    }
  };

  const toggleCollection = (id: number) => {
    setCollectionIds((prev) =>
      prev.includes(id) ? prev.filter((value) => value !== id) : [...prev, id]
    );
  };

  const save = async () => {
    setSaving(true);
    setError(null);
    try {
      const updated = await apiRequest<VocabItem>(`/api/vocab/${item.id}`, {
        method: 'PATCH',
        body: JSON.stringify({
          state,
          notes,
          favorite,
          collection_ids: collectionIds,
          tags: tagsText
            .split(',')
            .map((tag) => tag.trim())
            .filter(Boolean),
        }),
      });
      onSaved(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save the word.');
    } finally {
      setSaving(false);
    }
  };

  const remove = async () => {
    if (!confirm(`Delete “${item.surface}” from the vault?`)) return;
    setSaving(true);
    setError(null);
    try {
      await apiRequest<void>(`/api/vocab/${item.id}`, { method: 'DELETE' });
      onDeleted();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not delete the word.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="bg-deck-surface border border-deck-border rounded-xl p-5 space-y-4">
      <div className="flex items-start justify-between gap-2">
        <div>
          <h3 className="text-2xl font-jp font-bold">{item.surface}</h3>
          <p className="text-xs text-deck-muted mt-1">
            {item.entry_id ? `Dictionary entry #${item.entry_id}` : 'No dictionary link'}
          </p>
        </div>
        <button
          onClick={() => setFavorite((value) => !value)}
          className={`p-2 rounded-lg border transition-colors ${
            favorite
              ? 'border-status-seen/40 text-status-seen'
              : 'border-deck-border text-deck-muted hover:text-deck-text'
          }`}
          title={favorite ? 'Remove favourite' : 'Mark favourite'}
        >
          <Star size={16} className={favorite ? 'fill-current' : ''} />
        </button>
      </div>

      <div>
        <div className="text-xs font-semibold text-deck-muted uppercase tracking-widest mb-2">
          State
        </div>
        <div className="flex gap-2">
          <StatusBtn current={state} target="new" label="New" color="bg-status-new" onClick={() => setState('new')} />
          <StatusBtn current={state} target="seen" label="Seen" color="bg-status-seen" onClick={() => setState('seen')} />
          <StatusBtn current={state} target="known" label="Known" color="bg-status-known" onClick={() => setState('known')} />
        </div>
      </div>

      <div>
        <div className="text-xs font-semibold text-deck-muted uppercase tracking-widest mb-2">
          Notes
        </div>
        <textarea
          value={notes}
          onChange={(event) => setNotes(event.target.value)}
          rows={4}
          placeholder="Mnemonic, context, example sentence..."
          className="w-full resize-y bg-deck-bg border border-deck-border rounded-lg px-3 py-2 text-sm text-deck-text focus:outline-none focus:border-deck-muted placeholder:text-[#555]"
        />
      </div>

      <div>
        <div className="text-xs font-semibold text-deck-muted uppercase tracking-widest mb-2">
          Collections
        </div>
        {collections.length === 0 ? (
          <p className="text-xs text-deck-muted">Create a collection below.</p>
        ) : (
          <div className="space-y-1.5">
            {collections.map((collection) => (
              <label key={collection.id} className="flex items-center gap-2 text-sm cursor-pointer">
                <input
                  type="checkbox"
                  checked={collectionIds.includes(collection.id)}
                  onChange={() => toggleCollection(collection.id)}
                  className="accent-[#a3a3a3]"
                />
                {collection.name}
              </label>
            ))}
          </div>
        )}
      </div>

      <div>
        <div className="text-xs font-semibold text-deck-muted uppercase tracking-widest mb-2">
          Tags
        </div>
        <input
          value={tagsText}
          onChange={(event) => setTagsText(event.target.value)}
          placeholder="food, N5, travel"
          className="w-full bg-deck-bg border border-deck-border rounded-lg px-3 py-2 text-sm text-deck-text focus:outline-none focus:border-deck-muted placeholder:text-[#555]"
        />
        <p className="text-[11px] text-deck-muted mt-1">Separate tags with commas.</p>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <select
          value={cardFormat}
          onChange={(event) => setCardFormat(event.target.value as CardFormat)}
          className="bg-deck-bg border border-deck-border rounded-lg px-2 py-2 text-sm text-deck-text focus:outline-none focus:border-deck-muted"
        >
          <option value="recall">Recall</option>
          <option value="recognition">Recognition</option>
          <option value="production">Production</option>
        </select>
        <button
          onClick={() => void addCard()}
          disabled={saving}
          className="flex items-center gap-2 px-3 py-2 rounded-lg border border-deck-border text-sm text-deck-muted hover:text-deck-text hover:border-[#555] transition-colors disabled:opacity-40"
        >
          <Layers size={14} /> Add to flashcards
        </button>
        {cardMessage && <span className="text-xs text-status-known">{cardMessage}</span>}
      </div>

      {error && <p className="text-xs text-red-400">{error}</p>}

      <div className="flex gap-2 pt-1">
        <button
          onClick={() => void save()}
          disabled={saving}
          className="flex-1 flex items-center justify-center gap-2 px-3 py-2 rounded-lg bg-deck-text text-deck-bg text-sm font-medium disabled:opacity-40"
        >
          <Save size={14} /> Save
        </button>
        <button
          onClick={() => void remove()}
          disabled={saving}
          className="px-3 py-2 rounded-lg border border-red-500/30 text-red-400 text-sm disabled:opacity-40"
        >
          <Trash2 size={14} />
        </button>
      </div>
    </div>
  );
}