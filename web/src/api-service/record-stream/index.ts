import { API_STREAM_URL } from '@src/constants/env'
import { APIResponse } from '@src/types/api'
import { StationWaveForm } from '@src/types/waveform'
import api from '@src/utils/api'
import { newISODate } from '@src/utils/string'

import { GetRecordStreamAPIProps } from './types'

export interface RecordStreamResponse extends Pick<
  StationWaveForm,
  'network' | 'station' | 'location' | 'channel' | 'delta' | 'sampling_rate' | 'npts'
> {
  time_start: string
  time_end: string
  waveform: Array<number | null>
}

export const getRecordStreamAPI = async ({
  network,
  station,
  channel,
  location,
  originTime,
  startTime,
  endTime,
  signal
}: GetRecordStreamAPIProps): Promise<RecordStreamResponse | null> => {
  const year = originTime.getUTCFullYear()
  const doy = 1 + Math.floor((originTime.getTime() - Date.UTC(year, 0, 1)) / 86_400_000)
  const { data } = await api.get<APIResponse<RecordStreamResponse> | []>('/recordstream/get', {
    baseURL: API_STREAM_URL,
    signal,
    timeout: 30_000,
    params: {
      year,
      network,
      station,
      // The route requires location= even for the empty SDS location. Axios omits null parameters.
      location: location ?? '',
      channel,
      sds_type: 'D',
      doy,
      starttime: startTime.toISOString(),
      endtime: endTime.toISOString()
    }
  })
  // record-stream returns [] for a successful read without samples.
  if (Array.isArray(data)) return null
  if (!data.status) throw new Error('Gagal mengambil rekaman stasiun')
  const record = data.data
  if (!record?.waveform?.some(Number.isFinite)) return null
  if (!(record.delta > 0) || !Number.isFinite(newISODate(record.time_start).getTime())) {
    throw new Error('Waktu sampel tidak valid')
  }
  return record
}
