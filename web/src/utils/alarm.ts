import soundFile from '@src/assets/sound/ding.mp3'
import { WSEvent } from '@src/types/ws-event'

export function playAlarmSound() {
  const audio = new Audio(soundFile)
  // A browser may require interaction before it permits audio. The map alert still works.
  void audio.play().catch(() => {})
}

export function speakAlarm(event: WSEvent) {
  try {
    playAlarmSound()
    const place = [event.sub_region, event.region].filter(Boolean).join(', ')
    const utterance = new SpeechSynthesisUtterance()

    const voices = window.speechSynthesis.getVoices()
    const bahasaVoice = voices.find((voice) => voice.lang === 'id-ID')

    if (bahasaVoice) {
      utterance.text = place ? `Kandidat gempa terdeteksi di ${place}` : 'Kandidat gempa terdeteksi'
      utterance.lang = 'id-ID'
      utterance.voice = bahasaVoice
    } else {
      utterance.text = place ? `Possible earthquake detected in ${place}` : 'Possible earthquake detected'
      utterance.lang = 'en-US'
    }

    window.speechSynthesis.speak(utterance)
  } catch (e) {
    console.log('speak alarm failed', e)
  }
}
