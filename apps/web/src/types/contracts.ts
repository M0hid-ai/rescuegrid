/* Generated from shared/schemas by apps/web/scripts/gen-types.mjs. Do not edit by hand. */

export interface Assignment {
  id: string;
  team_id: string;
  stops: Stop[];
  /**
   * Encoded polyline (Google format) or null.
   */
  route_polyline?: string | null;
  /**
   * Ordered points depot→stops for drawing, with leg mode.
   */
  path?: PathPoint[];
  created_at: string;
  plan_version: number;
}

export interface Stop {
  incident_id: string;
  eta_min: number;
  travel_mode: "road" | "boat";
  lat?: number | null;
  lng?: number | null;
}

export interface PathPoint {
  lat: number;
  lng: number;
  mode: "road" | "boat" | "start";
}

/**
 * Hazard configuration loaded from shared/hazards/*.yaml. Drives triage, verification, priority and dispatch.
 */

export interface HazardConfig {
  id: string;
  display_name_en: string;
  display_name_ur: string;
  status: "live" | "config_preview";
  description_en?: string;
  description_ur?: string;
  icon?: string;
  /**
   * JSON Schema fragment (object with properties/required) for hazard-specific Gemini structured output.
   */
  triage_fields: {
    [k: string]: unknown;
  };
  /**
   * Keys '1'..'5' to a description of that severity.
   */
  severity_rubric: {
    [k: string]: string;
  };
  team_types: TeamType[];
  satellite_layer?: SatelliteLayer | null;
  priority_weights: PriorityWeights;
  access_rules: AccessRule[];
  travel_speeds_kmh?: {
    [k: string]: number;
  };
  intake_hints_en?: string;
  voice_questions_en?: string[];
  voice_questions_ur?: string[];
}

export interface TeamType {
  type: string;
  skills: string[];
  capacity: number;
  travel_modes: ("road" | "boat" | "air" | "foot")[];
}

export interface SatelliteLayer {
  extent_geojson: string;
  buildings_geojson: string;
  extent_mock_geojson?: string;
  buildings_mock_geojson?: string;
  source_en?: string;
}

export interface PriorityWeights {
  severity: number;
  people: number;
  vulnerable: number;
  minutes_waiting: number;
  satellite_confirmed: number;
  people_cap?: number;
  vulnerable_cap?: number;
  waiting_cap_min?: number;
}
/**
 * If `when` holds for an incident, only teams having all `require_skills` may serve it.
 */

export interface AccessRule {
  id: string;
  when: "inside_extent" | "outside_extent" | "hazard_field_equals" | "always";
  field?: string;
  equals?: unknown;
  require_skills: string[];
  travel_mode?: "road" | "boat" | "air" | "foot";
  description_en?: string;
}

/**
 * A single emergency report after intake, verification and prioritisation.
 */

export interface Incident {
  id: string;
  /**
   * Hazard config id, e.g. the key of a file in shared/hazards/.
   */
  hazard: string;
  created_at: string;
  source: "photo" | "voice" | "text";
  media_url?: string | null;
  transcript?: string | null;
  reporter_text?: string | null;
  location: IncidentLocation;
  triage?: Triage | null;
  verification?: Verification | null;
  priority?: Priority | null;
  status: "new" | "verified" | "assigned" | "en_route" | "on_scene" | "resolved";
  assigned_team?: string | null;
}

export interface IncidentLocation {
  lat: number;
  lng: number;
  source: "gps" | "exif" | "manual";
}
/**
 * Common triage fields plus hazard_fields, whose shape is defined by the hazard config's triage_fields.
 */

export interface Triage {
  hazard_fields?: {
    [k: string]: unknown;
  };
  people_count: number;
  vulnerable: ("child" | "elderly" | "pregnant" | "disabled" | "injured" | "sick")[];
  severity: number;
  confidence: number;
  summary_en: string;
  summary_ur: string;
}

export interface Verification {
  satellite_confirmed: boolean;
  buildings_nearby: number;
  /**
   * Which exported layer was used, e.g. 'real' or 'mock'.
   */
  layer: string;
}

export interface Priority {
  score: number;
  rank: number;
  rationale_en: string;
  rationale_ur: string;
}

/**
 * Document meta/plan: the current dispatch plan header.
 */

export interface PlanMeta {
  plan_version: number;
  updated_at: string;
  hazard: string;
  unassigned?: string[];
  /**
   * What caused this re-plan.
   */
  trigger?: string | null;
  objective?: number | null;
}

export interface Sitrep {
  id: string;
  created_at: string;
  hazard: string;
  text_en: string;
  text_ur: string;
  stats: SitrepStats;
}

export interface SitrepStats {
  open: number;
  assigned: number;
  resolved: number;
  people_at_risk: number;
}

export interface Team {
  id: string;
  name: string;
  /**
   * A team_types[].type from the hazard config.
   */
  type: string;
  skills: string[];
  capacity: number;
  location: TeamLocation;
  status: "available" | "en_route" | "on_scene" | "offline";
  fcm_token?: string | null;
}

export interface TeamLocation {
  lat: number;
  lng: number;
}

