export interface PutUpdateStationStatusPayload {
  station_id: string
  status: 'enable' | 'disable'
}

export interface GetStationListQuery {
  page: number
  limit: number
  q?: string
}
