<script setup lang="ts">
import 'ol/ol.css'

import { CatalogStation } from '@src/types/platform'
import { createCatalogStationFeatures, createOpenLayerMap } from '@src/utils/ol-map'
import { Map } from 'ol'
import VectorLayer from 'ol/layer/Vector'
import VectorSource from 'ol/source/Vector'
import { onMounted, onUnmounted, ref, watch } from 'vue'

// Markers for the stations of the current catalog page (DESIGN §6.6); green = active for the org.
const props = defineProps<{ stations: CatalogStation[] }>()
const emit = defineEmits<{ (e: 'select', station: CatalogStation): void }>()

const mapRef = ref<HTMLDivElement | null>(null)
const source = new VectorSource()
let map: Map | null = null

const render = (fit = true) => {
  source.clear()
  source.addFeatures(createCatalogStationFeatures(props.stations))
  if (fit && map && props.stations.length) map.getView().fit(source.getExtent(), { padding: [32, 32, 32, 32], maxZoom: 8 })
}

onMounted(() => {
  map = createOpenLayerMap(mapRef.value!).map
  map.getControls().clear()
  map.addLayer(new VectorLayer({ source }))
  map.on('click', (event) => {
    const station = map?.forEachFeatureAtPixel(event.pixel, (feature) => feature.get('station') as CatalogStation)
    if (station) emit('select', station)
  })
  render()
})

onUnmounted(() => map?.setTarget(undefined))

// A new page refits the view; toggling a station (same array) only restyles its marker.
watch(() => props.stations, (now, before) => render(now !== before), { deep: true })
</script>

<template>
  <div>
    <div ref="mapRef" class="h-64 w-full overflow-hidden rounded-lg md:h-80" aria-label="Peta stasiun katalog" />
    <div class="mt-2 flex items-center gap-4 text-xs text-base-content/70">
      <span class="inline-flex items-center gap-1.5"><span class="h-3 w-3 rounded-[3px] bg-[green]" /> Aktif</span>
      <span class="inline-flex items-center gap-1.5"><span class="h-3 w-3 rounded-[3px] bg-[gray]" /> Tidak aktif</span>
    </div>
  </div>
</template>
