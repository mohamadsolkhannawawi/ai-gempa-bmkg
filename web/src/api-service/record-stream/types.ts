export interface GetRecordStreamAPIProps {
  network: string
  station: string
  location?: string | null
  channel: string
  signal?: AbortSignal
  originTime: Date
  startTime: Date
  endTime: Date
}
