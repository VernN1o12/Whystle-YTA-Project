import { CastAudition, CastAuditionBoard, TOTAL as CAST_AUDITION_TOTAL } from './cast-audition';
import { MoonFingernails, MoonFingernailsBoard, TOTAL as MOON_FINGERNAILS_TOTAL } from './moon-fingernails';
import { StopTime, StopTimeBoard, TOTAL as STOP_TIME_TOTAL } from './stop-time';
import { PaperMoon, PaperMoonBoard, TOTAL as PAPER_MOON_TOTAL } from './paper-moon';
import { GlassRain, GlassRainBoard, TOTAL as GLASS_RAIN_TOTAL } from './glass-rain';
import { ColdSun, ColdSunBoard, TOTAL as COLD_SUN_TOTAL } from './cold-sun';
import { VenusYear, VenusYearBoard, TOTAL as VENUS_YEAR_TOTAL } from './venus-year';
import { MoonFingernailsV2, MoonFingernailsV2Board, TOTAL as MOON_FINGERNAILS_V2_TOTAL } from './moon-fingernails-v2';
import { LongerDays, LongerDaysBoard, TOTAL as LONGER_DAYS_TOTAL } from './longer-days';
import { LightningHeat, LightningHeatBoard, TOTAL as LIGHTNING_HEAT_TOTAL } from './lightning-heat';
import { ClosestToSpace, ClosestToSpaceBoard, TOTAL as CLOSEST_TO_SPACE_TOTAL } from './closest-to-space';
import type React from 'react';

// The live catalogue. Each entry is created by scripts/new_episode.py --register.
// 'shorts' renders 1080x1920 at 30 fps; 'landscape' renders 1920x1080.
export type EpisodeEntry = {
  id: string;
  format: 'shorts' | 'landscape';
  total: number;
  shotCount: number;
  Main: React.FC;
  Board: React.FC;
};


export const CastAuditionEpisode = {
  id: 'CastAudition',
  format: 'shorts' as const,
  total: CAST_AUDITION_TOTAL,
  shotCount: 21,
  Main: CastAudition,
  Board: CastAuditionBoard,
};


export const MoonFingernailsEpisode = {
  id: 'MoonFingernails',
  format: 'shorts' as const,
  total: MOON_FINGERNAILS_TOTAL,
  shotCount: 10,
  Main: MoonFingernails,
  Board: MoonFingernailsBoard,
};


export const StopTimeEpisode = {
  id: 'StopTime',
  format: 'shorts' as const,
  total: STOP_TIME_TOTAL,
  shotCount: 20,
  Main: StopTime,
  Board: StopTimeBoard,
};


export const PaperMoonEpisode = {
  id: 'PaperMoon',
  format: 'shorts' as const,
  total: PAPER_MOON_TOTAL,
  shotCount: 12,
  Main: PaperMoon,
  Board: PaperMoonBoard,
};


export const GlassRainEpisode = {
  id: 'GlassRain',
  format: 'shorts' as const,
  total: GLASS_RAIN_TOTAL,
  shotCount: 9,
  Main: GlassRain,
  Board: GlassRainBoard,
};


export const ColdSunEpisode = {
  id: 'ColdSun',
  format: 'shorts' as const,
  total: COLD_SUN_TOTAL,
  shotCount: 10,
  Main: ColdSun,
  Board: ColdSunBoard,
};


export const VenusYearEpisode = {
  id: 'VenusYear',
  format: 'shorts' as const,
  total: VENUS_YEAR_TOTAL,
  shotCount: 9,
  Main: VenusYear,
  Board: VenusYearBoard,
};


export const MoonFingernailsV2Episode = {
  id: 'MoonFingernailsV2',
  format: 'shorts' as const,
  total: MOON_FINGERNAILS_V2_TOTAL,
  shotCount: 12,
  Main: MoonFingernailsV2,
  Board: MoonFingernailsV2Board,
};


export const LongerDaysEpisode = {
  id: 'LongerDays',
  format: 'shorts' as const,
  total: LONGER_DAYS_TOTAL,
  shotCount: 11,
  Main: LongerDays,
  Board: LongerDaysBoard,
};


export const LightningHeatEpisode = {
  id: 'LightningHeat',
  format: 'shorts' as const,
  total: LIGHTNING_HEAT_TOTAL,
  shotCount: 10,
  Main: LightningHeat,
  Board: LightningHeatBoard,
};


export const ClosestToSpaceEpisode = {
  id: 'ClosestToSpace',
  format: 'shorts' as const,
  total: CLOSEST_TO_SPACE_TOTAL,
  shotCount: 9,
  Main: ClosestToSpace,
  Board: ClosestToSpaceBoard,
};

export const EPISODES: EpisodeEntry[] = [CastAuditionEpisode, MoonFingernailsEpisode, StopTimeEpisode, PaperMoonEpisode, GlassRainEpisode, ColdSunEpisode, VenusYearEpisode, MoonFingernailsV2Episode, LongerDaysEpisode, LightningHeatEpisode, ClosestToSpaceEpisode];