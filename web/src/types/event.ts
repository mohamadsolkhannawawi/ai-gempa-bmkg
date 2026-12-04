import { Arrival } from './arrival'
import { Cluster } from './cluster'
import { Magnitude } from './magnitude'
import { ExecutionMeta } from './platform'

export interface EarthQuakeEvent {
  _id: string
  name: string
  // cluster_id: Cluster
  cluster_detail: Cluster[]
  arrival_ids: string[]
  arrivals: Arrival[]
  longitude: number
  latitude: number
  depth: number
  region: string
  sub_region: string
  terrain: string
  country: string
  // magnitude_ids: Magnitude[]
  magnitudes: Magnitude[]
  created_at: string
  // Pipeline that made the event and the fields its tiers computed (DESIGN §3.2); absent when not computed
  execution_meta?: ExecutionMeta
  arrival_source?: 'phase_arrival' | 'p_pick'
  depth_fixed?: boolean
  erh_km?: number
  erz_km?: number
  mag_uncertainty?: number
  error_ellipse?: { major_km: number; minor_km: number; azimuth_deg: number }
  confidence_level?: number
}

export interface EventCommitResponse {
  _id: string
}
