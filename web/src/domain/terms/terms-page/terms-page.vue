<script setup lang="ts">
import { SynerraLink } from '@src/components/synerra-link'
import { ThemeToggle } from '@src/components/theme-toggle'
import useGetProfile from '@src/hooks/use-get-profile'
import { RouterLink } from 'vue-router'

const { data: profile } = useGetProfile()

const SECTIONS = [
  { id: 'ruang-lingkup', title: '1. Ruang lingkup layanan' },
  { id: 'akun-peran', title: '2. Akun dan peran' },
  { id: 'paket-periode', title: '3. Paket langganan dan periode 30 hari' },
  { id: 'kredit', title: '4. Kredit' },
  { id: 'pembayaran-perubahan', title: '5. Pembayaran, perpanjangan, upgrade, dan pindah paket' },
  { id: 'kredit-habis-fallback', title: '6. Kredit habis dan mode fallback' },
  { id: 'masa-berlaku-topup', title: '7. Masa berlaku top-up' },
  { id: 'kerahasiaan-data', title: '8. Kerahasiaan dan klasifikasi data' },
  { id: 'batasan-layanan', title: '9. Batasan layanan' },
  { id: 'perubahan-ketentuan', title: '10. Perubahan ketentuan' }
] as const
</script>

<template>
  <div class="min-h-full bg-base-200/40 text-base-content">
    <header class="border-b border-base-300 bg-base-100/95 backdrop-blur">
      <div class="mx-auto flex h-14 max-w-5xl items-center justify-between gap-3 px-4 md:px-8">
        <div class="flex min-w-0 items-center gap-3">
          <RouterLink to="/" class="flex shrink-0 items-center gap-2.5" aria-label="Seisra beranda">
            <img src="/seisra.svg" alt="" class="h-7 w-7 object-contain" />
            <span class="text-[15px] font-bold tracking-tight">Seisra</span>
          </RouterLink>
          <span class="text-base-content/30" aria-hidden="true">/</span>
          <span class="truncate text-sm font-medium text-base-content/70">Ketentuan Layanan</span>
        </div>

        <div class="flex shrink-0 items-center gap-1.5">
          <RouterLink v-if="profile" to="/config/plan" class="btn btn-outline btn-sm max-sm:hidden">
            Plan &amp; Kredit
          </RouterLink>
          <RouterLink to="/" class="btn btn-ghost btn-sm">
            <v-icon name="ri-arrow-left-line" scale="0.9" />
            <span class="max-sm:hidden">{{ profile ? 'Kembali ke dashboard' : 'Halaman masuk' }}</span>
          </RouterLink>
          <SynerraLink v-if="!profile" compact />
          <ThemeToggle />
        </div>
      </div>
    </header>

    <main class="mx-auto max-w-5xl px-4 py-8 md:px-8 md:py-10">
      <div class="mb-8">
        <h1 class="text-2xl font-bold tracking-tight md:text-3xl">Ketentuan Layanan</h1>
        <p class="mt-2 max-w-2xl text-sm text-base-content/65">
          Aturan penggunaan layanan pemantauan seismik Seisra, paket langganan, perhitungan kredit, dan pengelolaan data
          organisasi.
        </p>
      </div>

      <div class="grid gap-6 lg:grid-cols-[240px_minmax(0,1fr)]">
        <aside class="lg:sticky lg:top-6 lg:h-fit">
          <nav class="app-card p-4" aria-label="Daftar isi ketentuan">
            <div class="app-section-title mb-2.5">Daftar isi</div>
            <ul class="space-y-1 text-sm">
              <li v-for="sec in SECTIONS" :key="sec.id">
                <a
                  :href="`#${sec.id}`"
                  class="block rounded-md px-2 py-1 text-base-content/70 transition-colors hover:bg-base-200 hover:text-base-content">
                  {{ sec.title }}
                </a>
              </li>
            </ul>
          </nav>
        </aside>

        <article class="app-card divide-y divide-base-300 p-6 sm:p-8">
          <section id="ruang-lingkup" class="scroll-mt-6 pb-6">
            <h2 class="text-base font-semibold text-base-content">1. Ruang lingkup layanan</h2>
            <p class="mt-2 text-sm leading-relaxed text-base-content/80">
              Seisra menyediakan pemantauan aktivitas seismik berbasis web yang memproses data waveform stasiun secara
              otomatis melalui empat fase pipeline AI (P-Pick, Phase Arrival, Association, dan LocMag), serta Data
              Workbench untuk mengolah rekaman Anda secara terpisah dari katalog live.
            </p>
          </section>

          <section id="akun-peran" class="scroll-mt-6 py-6">
            <h2 class="text-base font-semibold text-base-content">2. Akun dan peran</h2>
            <p class="mt-2 text-sm leading-relaxed text-base-content/80">
              Setiap pengguna mengakses Seisra melalui akun yang tergabung dalam organisasi. Data pemantauan, stasiun,
              kredit, dan hasil analisis terisolasi antarorganisasi. Peran pengguna meliputi:
            </p>
            <ul class="mt-2 list-disc space-y-1 pl-5 text-sm leading-relaxed text-base-content/80">
              <li><strong>Admin organisasi</strong>: mengatur paket langganan, pipeline live, stasiun, dan anggota.</li>
              <li><strong>Operator</strong>: memantau data, mengoreksi fase, dan menjalankan analisis di Workbench.</li>
              <li><strong>Viewer</strong>: melihat peta, daftar kejadian, dan trace tanpa mengubah konfigurasi.</li>
              <li><strong>Superadmin</strong>: mengelola katalog platform, status model, dan konfirmasi invoice manual.</li>
            </ul>
          </section>

          <section id="paket-periode" class="scroll-mt-6 py-6">
            <h2 class="text-base font-semibold text-base-content">3. Paket langganan dan periode 30 hari</h2>
            <p class="mt-2 text-sm leading-relaxed text-base-content/80">
              Setiap organisasi baru dimulai pada paket Gratis dengan pipeline default Standard. Paket langganan
              menentukan alokasi kredit bulanan, kuota stasiun aktif, dan batas tier tertinggi yang dapat dipakai. Satu
              periode langganan berlangsung selama 30 hari (720 jam). Kredit paket bulanan berlaku hanya pada periode
              berjalan dan tidak diakumulasikan ke periode berikutnya. Rincian kuota, batas tier, dan harga masing-masing
              paket dapat dilihat di halaman
              <RouterLink v-if="profile" to="/config/plan" class="link link-primary">Plan &amp; Kredit</RouterLink>
              <strong v-else>Plan &amp; Kredit</strong>.
            </p>
          </section>

          <section id="kredit" class="scroll-mt-6 py-6">
            <h2 class="text-base font-semibold text-base-content">4. Kredit</h2>
            <ul class="mt-2 list-disc space-y-1.5 pl-5 text-sm leading-relaxed text-base-content/80">
              <li>
                <strong>Satuan kredit</strong>: 1 kredit setara dengan pemrosesan 1 jam-stasiun pada 1 fase di tier
                Low. Tier yang lebih tinggi memakai bobot kredit lebih besar sesuai konfigurasi di AI Pipeline, sedangkan
                fase yang dimatikan tidak memakan kredit. Tier dengan status Preview memakai bobot tier tersedia
                terdekat di bawahnya.
              </li>
              <li>
                <strong>Urutan pemakaian</strong>: kredit paket bulanan selalu digunakan lebih dahulu sebelum kredit
                top-up.
              </li>
              <li>
                <strong>Pemakaian live</strong>: diukur per menit dan dicatat per jam, hanya untuk stasiun aktif yang
                mengirim data dalam 5 menit terakhir. Perubahan stasiun atau pipeline dihitung sejak menit perubahannya.
              </li>
              <li>
                <strong>Pemakaian Workbench</strong>: kredit dicadangkan di muka berdasarkan durasi waveform, jumlah
                stasiun, dan tier. Run ditolak jika saldo tidak cukup atau biayanya melebihi batas per run organisasi.
                Mode bandingkan dihitung sebagai dua run.
              </li>
              <li>
                <strong>Pengembalian kredit</strong>: run yang gagal tidak dikenai kredit. Run yang selesai hanya
                membayar waveform yang benar-benar diproses, termasuk jika tidak ditemukan gempa. Sisa cadangan kembali
                ke kredit paket atau top-up asalnya; kredit paket dari periode yang sudah berakhir tidak dikembalikan.
              </li>
            </ul>
          </section>

          <section id="pembayaran-perubahan" class="scroll-mt-6 py-6">
            <h2 class="text-base font-semibold text-base-content">
              5. Pembayaran, perpanjangan, upgrade, dan pindah paket
            </h2>
            <ul class="mt-2 list-disc space-y-1.5 pl-5 text-sm leading-relaxed text-base-content/80">
              <li>
                <strong>Pembayaran</strong>: hanya admin organisasi yang dapat membeli. Penawaran harga berlaku 15 menit
                dan menjadi satu invoice. Pembayaran dikonfirmasi oleh pengelola Seisra atau, untuk organisasi demo,
                melalui Midtrans Sandbox (transaksi uji tanpa uang nyata). Paket dan kredit diberikan satu kali setelah
                invoice lunas. Biaya administrasi penyedia pembayaran tidak menambah kredit.
              </li>
              <li>
                <strong>Masa berlaku paket</strong>: paket yang dibeli berlaku untuk satu periode 30 hari. Tanpa
                perpanjangan yang lunas, organisasi kembali ke paket Gratis pada akhir periode. Paket Gratis dan paket
                kontrak berlanjut otomatis.
              </li>
              <li>
                <strong>Perpanjangan</strong>: berlaku mulai periode berikutnya. Hanya satu periode berikutnya yang dapat
                dibayar di muka.
              </li>
              <li>
                <strong>Upgrade</strong>: berlaku setelah pembayaran lunas dan memulai periode 30 hari baru dengan kredit
                penuh. Harga dipotong nilai sisa paket berbayar sebelumnya, yaitu nilai terkecil antara sisa waktu dan
                sisa kreditnya. Sisa kredit paket sebelumnya berakhir, sedangkan kredit top-up tetap tersedia.
              </li>
              <li>
                <strong>Pindah ke paket lebih kecil</strong>: berlaku pada periode berikutnya. Jika jumlah stasiun
                melebihi kuota baru, stasiun yang paling lama terdaftar dipertahankan dan sisanya dinonaktifkan.
              </li>
              <li>
                <strong>Invoice terbuka</strong>: hanya satu invoice paket yang dapat menunggu pembayaran. Top-up dapat
                dibeli terpisah.
              </li>
            </ul>
          </section>

          <section id="kredit-habis-fallback" class="scroll-mt-6 py-6">
            <h2 class="text-base font-semibold text-base-content">6. Kredit habis dan mode fallback</h2>
            <p class="mt-2 text-sm leading-relaxed text-base-content/80">
              Pemberitahuan ditampilkan saat pemakaian kredit mencapai 80% dan 100%. Apabila saldo kredit habis,
              pemantauan live tidak berhenti melainkan otomatis berjalan dalam mode fallback gratis pada tier Low untuk
              maksimal 5 stasiun prioritas organisasi, sedangkan analisis Workbench dihentikan sementara. Profil pipeline
              semula aktif kembali otomatis saat periode baru dimulai atau setelah Anda melakukan top-up atau upgrade di
              halaman
              <RouterLink v-if="profile" to="/config/plan" class="link link-primary">Plan &amp; Kredit</RouterLink>
              <strong v-else>Plan &amp; Kredit</strong>.
            </p>
          </section>

          <section id="masa-berlaku-topup" class="scroll-mt-6 py-6">
            <h2 class="text-base font-semibold text-base-content">7. Masa berlaku top-up</h2>
            <p class="mt-2 text-sm leading-relaxed text-base-content/80">
              Kredit top-up berlaku selama 12 bulan sejak transaksi top-up terakhir yang berstatus lunas, dan digunakan
              setelah kredit paket bulanan habis. Top-up baru memperpanjang masa berlaku sisa top-up yang belum kedaluwarsa. Top-up tidak menambah kuota stasiun dan tidak membuka tier yang lebih tinggi. Pilihan paket top-up dan tarif per langkah tersedia pada halaman
              <RouterLink v-if="profile" to="/config/plan" class="link link-primary">Plan &amp; Kredit</RouterLink>
              <strong v-else>Plan &amp; Kredit</strong>.
            </p>
          </section>

          <section id="kerahasiaan-data" class="scroll-mt-6 py-6">
            <h2 class="text-base font-semibold text-base-content">8. Kerahasiaan dan klasifikasi data</h2>
            <p class="mt-2 text-sm leading-relaxed text-base-content/80">
              Laporan di layar, riwayat pemakaian kredit, tagihan, log audit, dan hasil pemrosesan organisasi bersifat
              rahasia dan hanya ditujukan bagi anggota organisasi yang berwenang. Anda bertanggung jawab menjaga
              kerahasiaan kredensial akun serta tidak membagikan laporan atau data internal organisasi kepada pihak di
              luar organisasi yang tidak berwenang.
            </p>
          </section>

          <section id="batasan-layanan" class="scroll-mt-6 py-6">
            <h2 class="text-base font-semibold text-base-content">9. Batasan layanan</h2>
            <p class="mt-2 text-sm leading-relaxed text-base-content/80">
              Seluruh hasil deteksi sinyal, waktu tiba gelombang, lokasi hiposenter, kedalaman, dan magnitudo di Seisra
              merupakan estimasi otomatis berbasis AI. Hasil tersebut bukan merupakan informasi gempabumi resmi BMKG dan
              bukan sistem peringatan dini gempabumi. Verifikasi analis dan rujukan terhadap informasi resmi BMKG tetap
              diperlukan sebelum pengambilan keputusan operasional.
            </p>
          </section>

          <section id="perubahan-ketentuan" class="scroll-mt-6 pt-6">
            <h2 class="text-base font-semibold text-base-content">10. Perubahan ketentuan</h2>
            <p class="mt-2 text-sm leading-relaxed text-base-content/80">
              Ketentuan Layanan ini dapat diperbarui sewaktu-waktu menyesuaikan perkembangan layanan dan kebijakan
              operasional. Ketentuan terbaru selalu ditampilkan pada halaman ini.
            </p>
          </section>
        </article>
      </div>
    </main>
  </div>
</template>
