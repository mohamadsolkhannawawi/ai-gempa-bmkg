import { useQuery } from '@tanstack/vue-query'

import { APIResponse } from '../types/api'
import { Profile } from '../types/platform'
import api from '../utils/api'

/** The signed-in user with organization, plan, credits and pipeline (DESIGN §4.3). */
const useGetProfile = () =>
  useQuery({
    queryKey: ['profile'],
    queryFn: async (): Promise<Profile> => {
      const { data } = await api.get<APIResponse<Profile>>('/user/me')
      return data.data!
    }
  })

export default useGetProfile
