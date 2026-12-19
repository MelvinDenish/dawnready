import type { Status } from './types'

export interface StatusMeta { word: string; long: string; color: string; ink: string; tint: string }

export const STATUS: Record<Status, StatusMeta> = {
  GREEN: { word: 'Go', long: 'Go — no configured critical risk detected', color: '#17915A', ink: '#ffffff', tint: '#E3F3EA' },
  DELAY: { word: 'Hold', long: 'Hold the start and reassess', color: '#F2A33A', ink: '#1C2142', tint: '#FDF1DE' },
  STOP: { word: 'Stop', long: 'Do not start under current conditions', color: '#CF2E3E', ink: '#ffffff', tint: '#F9E1E3' },
  REASSESS: { word: 'Recheck', long: 'Conditions could not be verified', color: '#64748B', ink: '#ffffff', tint: '#E6EAF0' },
  SCHEDULED: { word: 'Pending', long: 'Waiting for the first check', color: '#4A5470', ink: '#ffffff', tint: '#E6EAF0' },
  CANCELLED: { word: 'Cancelled', long: 'Cancelled by the organiser', color: '#4A5470', ink: '#ffffff', tint: '#E6EAF0' },
}

export const meta = (s?: string) => STATUS[(s as Status) ?? 'SCHEDULED'] ?? STATUS.SCHEDULED

export const TRIGGER_LABEL: Record<string, string> = {
  preview: 'Preview at creation',
  manual: 'Manual check',
  'manual:edit': 'After edit',
  simulation: 'Drill (simulated)',
  groundcheck: 'Ground photo',
  crowd: 'Crowd reports',
  'scheduled:t-180': 'Scheduled · T-3h',
  'scheduled:t-60': 'Scheduled · T-60',
  'scheduled:t-30': 'Scheduled · T-30',
  'scheduled:t-0': 'Scheduled · T-0',
  'scheduled:reassess': 'Scheduled · auto-recheck',
  'scheduled:test': 'Scheduled · test run',
  'scheduled:roll': 'Daily demo refresh',
}
export const triggerLabel = (t: string) => TRIGGER_LABEL[t] ?? t

export const VIS_LABEL: Record<string, string> = {
  clear: 'Clear', reduced: 'Reduced', severely_obscured: 'Severely obscured', inconclusive: 'Inconclusive',
}
