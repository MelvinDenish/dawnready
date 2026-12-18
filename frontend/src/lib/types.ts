export type Decision = 'GREEN' | 'DELAY' | 'STOP' | 'REASSESS'
export type Status = Decision | 'SCHEDULED' | 'CANCELLED'

export interface Venue { name: string; lat: number; lon: number; indoor?: boolean }

export interface Source { name: string; model: string; gridDistanceKm: number; observedAt: string }

export interface EnvSummary {
  ok: boolean; error?: string | null; hour?: string; fetched_at?: string
  temp_c?: number; feels_c?: number; rh?: number; dew_point_c?: number
  wind_kmh?: number; gust_kmh?: number; precip_mm?: number; visibility_m?: number
  pm25?: number; pm10?: number; pm25_24h?: number; pm10_24h?: number
  aqi?: number; aqiCategory?: string; aqiColor?: string; aqiDominant?: string; aqiLabel?: string
  sources?: Source[]; simulated?: boolean
}

export interface RuleItem {
  ruleId: string; dimension: string; effect: 'DELAY' | 'STOP' | 'REASSESS' | 'PASS' | 'INFO'
  message: string; observed?: unknown; threshold?: unknown
}

export interface Ground {
  visibility_class: string; confidence?: string; lower_bound_m?: number | null
  trusted: boolean; age_min: number; obsId?: string; s3Key?: string; photoUrl?: string; uploaderRole?: string
}

export interface Discrepancy {
  forecast_class: string; ground_class: string; forecast_visibility_m?: number
  ground_lower_bound_m?: number; message: string
}

export interface Advisory {
  summary?: string; organizerChecklist?: string[]; participantChecklist?: string[]
  sensitiveNote?: string; source?: string; modelId?: string | null
  reasons?: string[]; latencyMs?: number; bedrockError?: string; bedrockRejected?: string[]
}

export interface Latest {
  assessmentId: string; at: string; trigger: string; decision: Decision; headline: string
  score: number | null; confidence: string; groundStatus: 'verified' | 'unverified' | 'forecast_only'
  discrepancy?: Discrepancy | null; fogLikely?: boolean | null; reasons: string[]
  env: EnvSummary; ground?: Ground | null; simulated?: boolean; advisory?: Advisory
  adjustments?: string[]; thresholds?: Record<string, unknown>; dimensions?: Record<string, number>
}

export interface Announcement {
  status: string; texts: Record<string, string>; audioUrls?: Record<string, string>
  source?: string; modelId?: string; at: string; auto?: boolean
}

export interface FeedItem { at: string; type: string; text: string; decision?: string; simulated?: boolean }

export interface ScheduleInfo { name: string; at: string; label?: string; trigger?: string; arn?: string; state?: string }

export interface EventItem {
  eventId: string; name: string; activity: string; intensity?: string; durationMin?: number
  headcount?: number; sensitive?: boolean; venues: Venue[]; startTime: string
  status: Status; score?: number | null; confidence?: string; groundStatus?: string
  latest?: Latest; nextCheck?: string | null; schedules?: ScheduleInfo[]
  feed?: FeedItem[]; announcement?: Announcement; override?: { by: string; reason: string; at: string; fromStatus: string } | null
  updatedAt?: string; createdAt?: string
  timeline?: { at: string; decision: Decision; score: number | null; trigger: string; aqi?: number; visibility_m?: number; simulated?: boolean }[]
  profile?: { label: string; emoji: string; why: string }
  photoRequest?: boolean
}

export interface Links { public: string; reporter: string; poster: string; kit: string }

export interface Assessment extends Latest {
  eventId: string; sk: string; target: string; venue: Venue
  ruleTrace: RuleItem[]; crowd?: Record<string, number>
  trace: {
    trigger: string; lambdaRequestId?: string; function?: string; scheduleName?: string | null
    openMeteoMs?: number
    bedrock?: { source?: string; modelId?: string | null; latencyMs?: number; error?: string | null; rejected?: string[] | null }
    ground?: { obsId?: string; s3Key?: string } | null
    followupSchedule?: ScheduleInfo | null
  }
}

export interface Observation {
  obsId: string; at: string; status: string; uploaderRole: string; trusted: boolean
  visibility_class?: string; confidence?: string; lower_bound_m?: number | null
  evidence?: string[]; markers?: { distance_m: number; text: string; confidence: number; box?: BBox }[]
  fog_labels?: string[]; quality?: { brightness?: number; sharpness?: number; contrast?: number }
  labels?: { name: string; confidence: number; instances?: BBox[] }[]
  retake?: boolean; assessmentId?: string; decision?: Decision; photoUrl?: string; method?: string
  rekognitionMs?: number; error?: string
}
export interface BBox { Width: number; Height: number; Left: number; Top: number }

export interface WindowSlot {
  time: string; decision: Decision; score: number | null; aqi?: number; category?: string; color?: string
  pm25?: number; visibility_m?: number; feels_c?: number; fog?: boolean; reasons: string[]
}
export interface WindowResult {
  activity: string; slots: string[]; plannedIndex: number
  grid: { venue: Venue; slots: WindowSlot[] }[]
  best?: WindowSlot & { venueIndex: number; slotIndex: number; venue: Venue }
  recommendation?: string; bestStartIso?: string
}

export interface ProfileInfo {
  id: string; label: string; emoji: string; default_intensity: string; why: string
  vis_delay_m: number; vis_stop_m: number; aqi_delay: string; aqi_stop: string
}
