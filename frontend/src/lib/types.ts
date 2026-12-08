export type UserRole =
  | "visitor"
  | "explorer"
  | "contributor"
  | "knowledge_keeper"
  | "researcher"
  | "reviewer"
  | "admin";

export interface UserProfile {
  display_name: string;
  bio: string;
  preferred_language: string;
  interests: string[];
  preferred_categories: string[];
  onboarding_path: string;
  onboarding_completed: boolean;
  region: string | null;
  attribution_preference: string;
}

export interface AuthUser {
  id: string;
  email: string;
  role: UserRole;
  is_verified: boolean;
  mfa_enabled: boolean;
  auth_provider: string;
  profile: UserProfile;
}

export interface SourceRef {
  id: string;
  title: string;
  author?: string;
  institution?: string;
  source_type?: string;
  url_or_identifier?: string;
  verification_status?: string;
}

export interface CulturalRecordItem {
  id: string;
  slug: string;
  name: string;
  category: string;
  region: string;
  language: string;
  description: string;
  historical_context: string;
  date_precision: string;
  period_label: string;
  start_year: number | null;
  end_year: number | null;
  materials: string[];
  techniques: string[];
  communities: string[];
  people: string[];
  verification_status: string;
  review_status: string;
  is_demonstration: boolean;
  place?: {
    id: string;
    name: string;
    region: string;
    latitude: number | null;
    longitude: number | null;
    is_approximate_location: boolean;
  } | null;
  source?: SourceRef | null;
}

export interface GraphNodeDTO {
  id: string;
  node_type: string;
  module: string;
  ref_id: string | null;
  label: string;
  region: string;
  summary: string;
}

export interface GraphEdgeDTO {
  id: string;
  source: string;
  target: string;
  relationship_type: string;
  description: string;
  source_id: string | null;
  verification_label: string;
  confidence: number;
}
