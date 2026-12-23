type SongStatus = "queued" | "fetching" | "separating" | "aligning" | "annotating" | "composing" | "ready" | "failed";

type PhonePage = "search" | "desk" | "player";
type PlayOrder = "seq" | "shuffle";
type LyricMode = "ja" | "zh" | "roma" | "all";
type DisplayMode = "lyrics" | "mv";
type RoomAction = "enqueue" | "bump" | "skip" | "play" | "mix" | "remove" | "move" | "shuffle";
type LearnMode = "quiz" | "tap" | "echo";
type LearnQuestionKind = "meaning" | "word" | "listen";

interface SearchHit {
  id: string;
  title: string;
  artist?: string;
  language?: string;
  target_language?: string;
  translations?: Record<string, Array<{ translation?: string; tokens?: Array<{ translation?: string }> }>>;
  source?: string;
  is_mv?: boolean;
  duration?: number;
  duration_ms?: number;
  lyrics_duration_ms?: number;
  duration_match?: "exact" | "close" | "mismatch" | "unknown" | string;
  duration_match_score?: number;
  lyrics_ready?: boolean;
  lyrics_match?: "exact" | "close" | "mismatch" | "available" | "none" | "unknown" | string;
  lyrics_match_score?: number | null;
  lyrics_id?: string;
  pic?: string;
  media?: string;
}

interface Song {
  id: string;
  song_id?: string;
  title: string;
  artist?: string;
  language?: string;
  status: SongStatus | string;
  error?: string;
  native_video?: boolean;
  media_rev?: string;
  letter?: string;
  can_realign?: boolean;
  favorite?: boolean;
}

interface Playlist {
  id: string;
  name: string;
  count?: number;
  has_song?: boolean;
  created_at?: number;
  updated_at?: number;
}

interface QueueItem extends Song {
  song_id: string;
  position?: number;
}

interface Room {
  code: string;
  queue: QueueItem[];
  now_playing?: QueueItem | null;
  now_index: number;
  vocal_mix?: number;
  volume?: number;
  mic_gain?: number;
  mic_on?: boolean;
  host_volume_kind?: string;
  lyric_mode?: LyricMode | string;
  lyric_size?: number;
  display_mode?: DisplayMode | string;
  key_shift?: number;
  paused?: boolean | number;
  lan_origin?: string;
  lan_mic_port?: number;
  lan_mic_sample_rate?: number;
  lan_seen_at?: number;
  detail?: string;
}

interface RoomCommand {
  action: RoomAction;
  id?: string;
  item_id?: string;
  song_id?: string;
  vocal_mix?: number;
  volume?: number;
  mic_gain?: number;
  lyric_mode?: LyricMode | string;
  lyric_size?: number;
  display_mode?: DisplayMode | string;
  key_shift?: number;
  before?: string;
  paused?: boolean | number | string;
}

interface LyricPronunciation {
  system: string;
  value: string;
}

interface LyricToken {
  text: string;
  surface?: string;
  start_ms: number;
  end_ms: number;
  reading?: string;
  romaji?: string;
  zh?: string;
  translation?: string;
  pronunciation?: LyricPronunciation;
}

interface LyricCue {
  text: string;
  surface?: string;
  start_ms: number;
  end_ms: number;
  tokens?: LyricToken[];
  zh?: string;
  translation?: string;
  romaji?: string;
  source_text?: string;
}

interface LyricsDoc {
  schema?: string;
  cues: LyricCue[];
  offset_ms?: number;
  lyric_offset_ms?: number;
  native_video?: boolean;
  language?: string;
  alignment?: string;
  alignment_source?: string;
  duration_ms?: number;
}

interface MtvSkeleton {
  has_video?: boolean;
}

interface AuthUser {
  id?: string;
  sid?: string;
  nickname?: string;
  avatar?: string;
  wechat?: boolean;
  username?: string;
  account?: boolean;
  admin?: boolean;
  language?: string;
}

interface AuthQuota {
  unlimited?: boolean;
  limit?: number;
  used?: number;
  remaining?: number | null;
  account?: boolean;
}

interface PointsState {
  balance?: number;
  queue_cost?: number;
  process_cost?: number;
  ad_reward?: number;
  ad_seconds?: number;
  register_bonus?: number;
  download_bonus?: number;
}

interface SongListPage {
  songs?: Song[];
  page?: number;
  pages?: number;
  total?: number;
  lib_total?: number;
  after?: string;
  letters?: string[];
}

interface SearchPage {
  hits?: SearchHit[];
  has_more?: boolean;
  detail?: string;
  page?: number;
}

interface PhoneLibState {
  q: string;
  by: string;
  letter: string;
  page: number;
}

interface LyricPaintSlots {
  prev?: string;
  cur?: string;
  next?: string;
  left?: string;
  right?: string;
  align?: string;
  scroll?: LyricPaintSlots;
}

interface ActionSheetOpts {
  title?: string;
  message?: string;
  confirm?: string;
  danger?: boolean;
  items?: { id: string; label: string; danger?: boolean }[];
}

interface LoadPlayerOpts {
  play?: boolean;
  /** Skip rebuilding/scrolling the player catalog during automatic next-track playback. */
  refreshPlayerCatalog?: boolean;
}

/** One row of the vocabulary deck. `card_id` carries the word id — the field
 *  name predates the unified word table and stays for the mistake deck, which
 *  packs a composite reference into the same slot. */
interface ReciteCard {
  card_id: string;
  song_id: string;
  song_title: string;
  text: string;
  zh: string;
  romaji: string;
  line_text: string;
  start_ms: number;
  end_ms: number;
  stage: number;
  reps: number;
  due_at: number;
  retired: boolean;
  skipped?: boolean;
  wrong_count?: number;
}

interface ReciteDeck {
  deck: "word" | "mistake";
  song_id?: string;
  total: number;
  due: number;
  new: number;
  learning: number;
  mastered: number;
  skipped?: number;
  streak: number;
  today: number;
  day: string;
  sizes: number[];
  cards: ReciteCard[];
}

/** A candidate word on the song's filter screen: the song's own extraction
 *  overlaid with the user's global state for that word. */
interface SongWord {
  word_id: string;
  language: string;
  norm: string;
  text: string;
  zh: string;
  romaji: string;
  line_text: string;
  start_ms: number;
  end_ms: number;
  stage: number;
  reps: number;
  due_at: number;
  mastered: boolean;
  skipped: boolean;
  known: boolean;
}

interface SongWordsPack {
  song_id: string;
  title: string;
  language: string;
  /** False once the user has confirmed a list, which sends them straight to review. */
  first_setup: boolean;
  total: number;
  kept: number;
  skipped: number;
  mastered: number;
  new: number;
  due: number;
  words: SongWord[];
}

interface LearnChoice {
  id: number;
  text: string;
}

interface LearnQuestion {
  id: string;
  kind: LearnQuestionKind | string;
  prompt: string;
  stem: string;
  choices: LearnChoice[];
  answer: number;
}

interface LearnWord {
  text: string;
  romaji?: string;
  zh?: string;
  translation?: string;
  pronunciation?: LyricPronunciation;
}

interface LearnLine {
  index: number;
  start_ms: number;
  end_ms: number;
  text: string;
  zh?: string;
  translation?: string;
  romaji?: string;
  words?: LearnWord[];
  questions: LearnQuestion[];
}

interface LearnQuiz {
  schema?: string;
  song_id: string;
  title?: string;
  artist?: string;
  language?: string;
  modes?: LearnMode[];
  questions_per_line?: number;
  lines: LearnLine[];
  total_questions: number;
}

interface LearnSession {
  quiz: LearnQuiz | null;
  line: number;
  answers: Record<string, number>;
  jump?: number;
}

interface LearnEchoClip {
  start_ms: number;
  end_ms: number;
  rec_end_ms: number;
  blob: Blob | null;
}

interface LearnEchoSession {
  vocal: boolean;
  lines: LearnLine[];
  index: number;
  clips: LearnEchoClip[];
  mixUrl: string;
  running: boolean;
  review: ((action: LearnEchoReview) => void) | null;
  previewUrl: string;
  skipped: boolean;
}

type LearnEchoReview = "next" | "retry" | "skip" | "stop";

interface LearnScoreView {
  title: string;
  again: string;
  sub: string;
  detail: string;
  mixUrl?: string;
  celebrate?: boolean;
  /** Small figures shown as chips under the score, e.g. first-try hits or best streak. */
  stats?: Array<{ label: string; value: string }>;
}

interface LearnTapSession {
  lines: LearnLine[];
  index: number;
  cursor: number;
  running: boolean;
  hits: number;
  misses: number;
  combo: number;
  maxCombo: number;
  perfect: number;
  lineMisses: number;
  jump?: number;
}

interface LearnFxDot {
  x: number;
  y: number;
  vx: number;
  vy: number;
  life: number;
  decay: number;
  r: number;
  color: string;
  star: boolean;
}

interface LearnFxRing {
  x: number;
  y: number;
  r: number;
  grow: number;
  life: number;
}

interface PhoneIcons {
  play: string;
  pause: string;
  check: string;
  loading: string;
  listen: string;
  plus: string;
  trash: string;
  save: string;
  seq: string;
  shuffle: string;
  learn: string;
}
