import { getPlatformConfig } from '@src/api-service/platform'
import { useQuery } from '@tanstack/vue-query'

/** Partner platform links (DESIGN §4.9). Read once per page load; a failure only hides the links. */
const usePlatformConfig = () =>
  useQuery({
    queryKey: ['platform-config'],
    queryFn: getPlatformConfig,
    staleTime: Infinity,
    retry: false
  })

export default usePlatformConfig
