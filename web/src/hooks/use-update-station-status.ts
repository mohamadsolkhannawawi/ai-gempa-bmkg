import { putUpdateStationStatusAPI } from '@src/api-service/station'
import { useMutation } from '@tanstack/vue-query'

interface UpdateStatusPayload {
  stationId: string
  enabled: boolean
}

const useUpdateStationStatus = () =>
  useMutation({
    mutationFn: async (payload: UpdateStatusPayload) => {
      const result = await putUpdateStationStatusAPI({
        station_id: payload.stationId,
        status: payload.enabled ? 'enable' : 'disable'
      })
      if (!result.status) throw new Error('Gagal mengubah status stasiun')
    }
  })

export default useUpdateStationStatus
