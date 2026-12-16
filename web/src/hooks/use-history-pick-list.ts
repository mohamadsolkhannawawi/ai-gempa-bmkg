import { APIResponse } from '@src/types/api'
import { RealtimeArrival, RealtimePick } from '@src/types/waveform'
import api from '@src/utils/api'
import { useQuery } from '@tanstack/vue-query'
import { watch } from 'vue'

// Mongo datetimes in REST history can be UTC without a suffix. WebSocket times may already have one.
export const markerTime = (value: string) => Date.parse(/(Z|[+-]\d\d:\d\d)$/i.test(value) ? value : value + 'Z')

const useHistoryPickList = (stationId: string, channelName: string) => {
  const { data, refetch, isError } = useQuery({
    queryKey: ['trace-markers', stationId],
    staleTime: 0,
    refetchInterval: 120_000,
    queryFn: async ({ signal }) => {
      const end = Date.now()
      const start = end - 30 * 60_000
      const params = {
        station_id: stationId,
        start_date: new Date(start).toISOString(),
        end_date: new Date(end).toISOString()
      }
      const [picks, arrivals] = await Promise.all([
        api.get<APIResponse<RealtimePick[]>>('/pick/getbystation', { params, signal }),
        api.get<APIResponse<RealtimeArrival[]>>('/arrival/getbystation', { params, signal })
      ])
      return { start, picks: picks.data.data ?? [], arrivals: arrivals.data.data ?? [] }
    }
  })

  watch(
    data,
    (history) => {
      if (!history) return
      // A WS message can arrive while history is in flight. Merge by id rather than replacing it.
      const stream = (window.socketData[channelName] ??= { picks: {}, arrivals: {} })
      for (const arrival of history.arrivals) {
        const group = (stream.arrivals[arrival.pick_source_id] ??= [])
        if (!group.some((item) => item._id === arrival._id)) group.push(arrival)
      }
      for (const pick of history.picks) stream.picks[pick._id] = pick
      for (const [id, arrivals] of Object.entries(stream.arrivals)) {
        const recent = arrivals.filter((a) => markerTime(a.timestamp) >= history.start)
        if (recent.length) stream.arrivals[id] = recent
        else delete stream.arrivals[id]
      }
      for (const [id, pick] of Object.entries(stream.picks)) {
        if (stream.arrivals[id] || markerTime(pick.timestamp) < history.start) delete stream.picks[id]
      }
    },
    { immediate: true }
  )

  return { refetch, isError }
}

export default useHistoryPickList
