# Seisra performance run 2026-12-11T17:21:37Z

## Host
CPU cores: 16
Mem:           125Gi        16Gi        92Gi        32Mi        17Gi       108Gi
      1 api Up 53 seconds (healthy)
      3 archiver Up 7 hours
      1 association Up 7 hours
      1 fdsn-api Up 7 hours
      1 fdsn Up 7 hours
      1 flusher Up 7 hours
      1 jobs Up 7 hours (healthy)
      1 kafka Up 10 hours (healthy)
      1 locmag Up 7 hours
      1 mongodb Up 20 minutes (healthy)
      1 phase-arrival Up 2 hours
      4 p-pick-consumer Up 7 hours
      1 p-pick-lb Up 7 hours
      4 p-pick Up 7 hours
      1 public-api Up About an hour
      1 record-stream Up 7 hours
      1 redis-ai Up 10 hours (healthy)
      1 redis Up 10 hours (healthy)
      1 runner Up 7 hours
      2 seedlink Up 7 hours
      1 web Up 7 minutes
      1 ws-general Up 28 minutes
      1 ws-waveform Up 7 hours

## PT-06 Ingest backlog and resources

### Sampel: sebelum uji (17:21:37Z)
p-pick consumer lag total: 0 over 4 partitions
loadavg: 1.67 1.61 2.52 7/4683 161227
blissful_wozniak cpu=4.72% mem=22.09MiB / 125.7GiB
k8s_calico-node_calico-node-qgs22_kube-system_e4e9e5fa-7349-48c1-9f63-d3ef0029c3e2_34 cpu=27.37% mem=99.13MiB / 476.8MiB
k8s_kube-proxy_kube-proxy-kwqpx_kube-system_9ff69d50-18a2-42bd-8318-a76a77c81748_27 cpu=0.03% mem=17.79MiB / 125.7GiB
k8s_nginx-proxy_nginx-proxy-riset-01_kube-system_af7d95c8abacb332896a6ef113d30d0d_32 cpu=0.00% mem=17.7MiB / 125.7GiB
k8s_node-cache_nodelocaldns-qg5s2_kube-system_e1118f77-f53d-4091-9dbe-d3cf2d4ffa53_6 cpu=0.32% mem=8.227MiB / 170MiB
k8s_POD_calico-node-qgs22_kube-system_e4e9e5fa-7349-48c1-9f63-d3ef0029c3e2_32 cpu=0.00% mem=448KiB / 125.7GiB
k8s_POD_gpu-feature-discovery-njbz5_node-feature-discovery_76c3d16b-4e83-40fd-b078-7c7c195ee2cb_6 cpu=0.00% mem=552KiB / 125.7GiB
k8s_POD_kube-proxy-kwqpx_kube-system_9ff69d50-18a2-42bd-8318-a76a77c81748_27 cpu=0.00% mem=440KiB / 125.7GiB
k8s_POD_nfd-worker-pwspc_node-feature-discovery_19b289cc-170d-4299-8065-6a9437b2452f_5 cpu=0.00% mem=372KiB / 125.7GiB
k8s_POD_nginx-proxy-riset-01_kube-system_af7d95c8abacb332896a6ef113d30d0d_32 cpu=0.00% mem=220KiB / 125.7GiB
k8s_POD_nodelocaldns-qg5s2_kube-system_e1118f77-f53d-4091-9dbe-d3cf2d4ffa53_6 cpu=0.00% mem=448KiB / 125.7GiB
k8s_POD_quakeflow-kafka-controller-0_gempa_8c80e0cf-37d3-4225-a1e8-84b25e52da37_1 cpu=0.00% mem=364KiB / 125.7GiB
k8s_POD_quakeflow-kafka-controller-1_gempa_8e4a67c3-9cfb-4bdb-8985-9c87614c5160_1 cpu=0.00% mem=364KiB / 125.7GiB
k8s_POD_quakeflow-kafka-controller-2_gempa_db53e28d-d2dc-41a3-b0dc-f10a868c6fcb_1 cpu=0.00% mem=364KiB / 125.7GiB
k8s_POD_quakeflow-mongodb-0_gempa_7e600888-b19e-4c2a-83a5-502a5153f732_1 cpu=0.00% mem=360KiB / 125.7GiB
k8s_worker_nfd-worker-pwspc_node-feature-discovery_19b289cc-170d-4299-8065-6a9437b2452f_137 cpu=0.00% mem=5.266MiB / 125.7GiB
multihazard-sso-db-1 cpu=0.00% mem=42.88MiB / 125.7GiB
multihazard-sso-keycloak-1 cpu=0.24% mem=1.401GiB / 125.7GiB
seisra-api-1 cpu=45.26% mem=1.357GiB / 125.7GiB
seisra-archiver-1 cpu=0.01% mem=8.145MiB / 125.7GiB
seisra-archiver-2 cpu=0.01% mem=7.602MiB / 125.7GiB
seisra-archiver-3 cpu=0.00% mem=7.875MiB / 125.7GiB
seisra-association-1 cpu=0.72% mem=83.18MiB / 125.7GiB
seisra-cloudflared cpu=0.28% mem=18.43MiB / 125.7GiB
seisra-fdsn-1 cpu=1.44% mem=134MiB / 125.7GiB
seisra-fdsn-api-1 cpu=0.21% mem=47.6MiB / 125.7GiB
seisra-flusher-1 cpu=0.94% mem=69.61MiB / 125.7GiB
seisra-jobs-1 cpu=7.87% mem=36.39MiB / 125.7GiB
seisra-kafka-1 cpu=1.74% mem=744MiB / 125.7GiB
seisra-locmag-1 cpu=0.57% mem=312.9MiB / 125.7GiB
seisra-mongodb-1 cpu=9.08% mem=143.8MiB / 125.7GiB
seisra-phase-arrival-1 cpu=0.71% mem=92.39MiB / 125.7GiB
seisra-p-pick-1 cpu=0.32% mem=965.1MiB / 2GiB
seisra-p-pick-2 cpu=0.30% mem=946.2MiB / 2GiB
seisra-p-pick-3 cpu=0.35% mem=931.6MiB / 2GiB
seisra-p-pick-4 cpu=0.29% mem=960.2MiB / 2GiB
seisra-p-pick-consumer-1 cpu=0.67% mem=34.04MiB / 125.7GiB
seisra-p-pick-consumer-2 cpu=0.77% mem=27.99MiB / 125.7GiB
seisra-p-pick-consumer-3 cpu=0.71% mem=28.19MiB / 125.7GiB
seisra-p-pick-consumer-4 cpu=0.53% mem=30.94MiB / 125.7GiB
seisra-p-pick-lb-1 cpu=0.00% mem=2.484MiB / 125.7GiB
seisra-public-api-1 cpu=0.30% mem=80.86MiB / 125.7GiB
seisra-record-stream-1 cpu=0.21% mem=81.8MiB / 125.7GiB
seisra-redis-1 cpu=0.35% mem=221.8MiB / 125.7GiB
seisra-redis-ai-1 cpu=0.18% mem=10.12MiB / 125.7GiB
seisra-runner-1 cpu=0.41% mem=118.8MiB / 125.7GiB
seisra-seedlink-1 cpu=0.01% mem=5.824MiB / 125.7GiB
seisra-seedlink-2 cpu=0.01% mem=5.723MiB / 125.7GiB
seisra-web-1 cpu=2.53% mem=13.82MiB / 125.7GiB
seisra-ws-general-1 cpu=7.72% mem=1.428GiB / 125.7GiB
seisra-ws-waveform-1 cpu=11.02% mem=4.531GiB / 125.7GiB

## PT-01/PT-02 API read (k6)
time="2026-12-11T17:21:44Z" level=warning msg="Error from API server" error="listen tcp 127.0.0.1:6565: bind: address already in use"

     ✓ web 200
     ✗ api status true
      ↳  88% — ✓ 49212 / ✗ 6628

     checks.........................: 90.10% 60380 out of 67008
     data_received..................: 186 MB 500 kB/s
     data_sent......................: 23 MB  61 kB/s
     http_req_blocked...............: avg=15.38µs min=1.83µs   med=5.63µs   p(90)=16.81µs  p(95)=65.76µs  max=11.94ms
     http_req_connecting............: avg=1.98µs  min=0s       med=0s       p(90)=0s       p(95)=0s       max=5.15ms 
     http_req_duration..............: avg=72.85ms min=255.51µs med=23.94ms  p(90)=96.59ms  p(95)=131.93ms max=7.2s   
       { expected_response:true }...: avg=55.22ms min=255.51µs med=27.13ms  p(90)=99.86ms  p(95)=133.68ms max=5.91s  
     ✓ { name:billing/summary }.....: avg=91.43ms min=364.41µs med=34.66ms  p(90)=116.78ms p(95)=152.92ms max=7.2s   
     ✓ { name:event/getall }........: avg=81.07ms min=380.27µs med=24.89ms  p(90)=89.81ms  p(95)=124.04ms max=7.2s   
     ✓ { name:pipeline/catalog }....: avg=83ms    min=285.22µs med=28.2ms   p(90)=98.97ms  p(95)=132.8ms  max=7.2s   
     ✓ { name:station/org }.........: avg=82.75ms min=351.16µs med=29.08ms  p(90)=94.2ms   p(95)=128.93ms max=7.2s   
     ✓ { name:user/me }.............: avg=95.87ms min=421.37µs med=38.3ms   p(90)=122.16ms p(95)=159.77ms max=7.2s   
     ✓ { name:web/index }...........: avg=3.01ms  min=255.51µs med=868.59µs p(90)=8.76ms   p(95)=13.43ms  max=68.02ms
     ✓ { test:PT-01 }...............: avg=99.56ms min=402.48µs med=18.43ms  p(90)=36.63ms  p(95)=51.47ms  max=4.76s  
     ✓ { test:PT-02 }...............: avg=72.22ms min=255.51µs med=24.4ms   p(90)=97.41ms  p(95)=132.31ms max=7.2s   
     http_req_failed................: 9.89%  6628 out of 67009
     ✗ { name:billing/summary }.....: 11.90% 1329 out of 11168
     ✗ { name:event/getall }........: 11.81% 1320 out of 11168
     ✗ { name:pipeline/catalog }....: 11.90% 1329 out of 11168
     ✗ { name:station/org }.........: 11.92% 1332 out of 11168
     ✗ { name:user/me }.............: 11.80% 1318 out of 11168
     ✓ { name:web/index }...........: 0.00%  0 out of 11168
     ✓ { test:PT-01 }...............: 0.00%  0 out of 1554
     ✗ { test:PT-02 }...............: 10.12% 6628 out of 65454
     http_req_receiving.............: avg=81.76µs min=16µs     med=64.31µs  p(90)=116.22µs p(95)=149.09µs max=18.02ms
     http_req_sending...............: avg=18.53µs min=5.23µs   med=14.34µs  p(90)=26.74µs  p(95)=31.94µs  max=9ms    
     http_req_tls_handshaking.......: avg=0s      min=0s       med=0s       p(90)=0s       p(95)=0s       max=0s     
     http_req_waiting...............: avg=72.75ms min=200.29µs med=23.84ms  p(90)=96.51ms  p(95)=131.85ms max=7.2s   
     http_reqs......................: 67009  180.745987/s
     ✓ { test:PT-01 }...............: 1554   4.191665/s
     ✓ { test:PT-02 }...............: 65454  176.551625/s
     iteration_duration.............: avg=1.1s    min=1s       med=1.04s    p(90)=1.13s    p(95)=1.18s    max=8.21s  
     iterations.....................: 11168  30.123882/s
     vus............................: 1      min=0              max=50
     vus_max........................: 50     min=50             max=50

time="2026-12-11T17:27:55Z" level=error msg="thresholds on metrics 'http_req_failed{name:billing/summary}, http_req_failed{name:event/getall}, http_req_failed{name:pipeline/catalog}, http_req_failed{name:station/org}, http_req_failed{name:user/me}, http_req_failed{test:PT-02}' have been crossed"
FAILED: PT-01/PT-02 (k6 run or threshold)

### Sampel: setelah PT-02 (17:27:56Z)
p-pick consumer lag total: 0 over 4 partitions
loadavg: 9.32 8.08 5.22 11/4483 195515
compassionate_morse cpu=0.50% mem=35.02MiB / 125.7GiB
k8s_calico-node_calico-node-qgs22_kube-system_e4e9e5fa-7349-48c1-9f63-d3ef0029c3e2_34 cpu=1.67% mem=86.05MiB / 476.8MiB
k8s_kube-proxy_kube-proxy-kwqpx_kube-system_9ff69d50-18a2-42bd-8318-a76a77c81748_27 cpu=0.00% mem=17.81MiB / 125.7GiB
k8s_nginx-proxy_nginx-proxy-riset-01_kube-system_af7d95c8abacb332896a6ef113d30d0d_32 cpu=0.00% mem=17.7MiB / 125.7GiB
k8s_node-cache_nodelocaldns-qg5s2_kube-system_e1118f77-f53d-4091-9dbe-d3cf2d4ffa53_6 cpu=0.12% mem=8.223MiB / 170MiB
k8s_POD_calico-node-qgs22_kube-system_e4e9e5fa-7349-48c1-9f63-d3ef0029c3e2_32 cpu=0.00% mem=448KiB / 125.7GiB
k8s_POD_gpu-feature-discovery-njbz5_node-feature-discovery_76c3d16b-4e83-40fd-b078-7c7c195ee2cb_6 cpu=0.00% mem=552KiB / 125.7GiB
k8s_POD_kube-proxy-kwqpx_kube-system_9ff69d50-18a2-42bd-8318-a76a77c81748_27 cpu=0.00% mem=440KiB / 125.7GiB
k8s_POD_nfd-worker-pwspc_node-feature-discovery_19b289cc-170d-4299-8065-6a9437b2452f_5 cpu=0.00% mem=372KiB / 125.7GiB
k8s_POD_nginx-proxy-riset-01_kube-system_af7d95c8abacb332896a6ef113d30d0d_32 cpu=0.00% mem=220KiB / 125.7GiB
k8s_POD_nodelocaldns-qg5s2_kube-system_e1118f77-f53d-4091-9dbe-d3cf2d4ffa53_6 cpu=0.00% mem=448KiB / 125.7GiB
k8s_POD_quakeflow-kafka-controller-0_gempa_8c80e0cf-37d3-4225-a1e8-84b25e52da37_1 cpu=0.00% mem=364KiB / 125.7GiB
k8s_POD_quakeflow-kafka-controller-1_gempa_8e4a67c3-9cfb-4bdb-8985-9c87614c5160_1 cpu=0.00% mem=364KiB / 125.7GiB
k8s_POD_quakeflow-kafka-controller-2_gempa_db53e28d-d2dc-41a3-b0dc-f10a868c6fcb_1 cpu=0.00% mem=364KiB / 125.7GiB
k8s_POD_quakeflow-mongodb-0_gempa_7e600888-b19e-4c2a-83a5-502a5153f732_1 cpu=0.00% mem=360KiB / 125.7GiB
k8s_worker_nfd-worker-pwspc_node-feature-discovery_19b289cc-170d-4299-8065-6a9437b2452f_137 cpu=0.00% mem=5.262MiB / 125.7GiB
magical_mirzakhani cpu=16.49% mem=47.57MiB / 125.7GiB
multihazard-sso-db-1 cpu=0.00% mem=41.29MiB / 125.7GiB
multihazard-sso-keycloak-1 cpu=6.65% mem=1.45GiB / 125.7GiB
seisra-api-1 cpu=252.41% mem=1.393GiB / 125.7GiB
seisra-archiver-1 cpu=0.01% mem=8.145MiB / 125.7GiB
seisra-archiver-2 cpu=0.00% mem=7.602MiB / 125.7GiB
seisra-archiver-3 cpu=0.01% mem=7.875MiB / 125.7GiB
seisra-association-1 cpu=0.49% mem=83.18MiB / 125.7GiB
seisra-cloudflared cpu=0.27% mem=18.46MiB / 125.7GiB
seisra-fdsn-1 cpu=1.19% mem=134.6MiB / 125.7GiB
seisra-fdsn-api-1 cpu=0.18% mem=47.6MiB / 125.7GiB
seisra-flusher-1 cpu=0.73% mem=69.61MiB / 125.7GiB
seisra-jobs-1 cpu=0.03% mem=35.46MiB / 125.7GiB
seisra-kafka-1 cpu=263.27% mem=837.7MiB / 125.7GiB
seisra-locmag-1 cpu=0.55% mem=312.9MiB / 125.7GiB
seisra-mongodb-1 cpu=50.43% mem=164.4MiB / 125.7GiB
seisra-phase-arrival-1 cpu=0.76% mem=92.42MiB / 125.7GiB
seisra-p-pick-1 cpu=0.27% mem=965.1MiB / 2GiB
seisra-p-pick-2 cpu=0.24% mem=946.2MiB / 2GiB
seisra-p-pick-3 cpu=0.26% mem=931.6MiB / 2GiB
seisra-p-pick-4 cpu=0.26% mem=960.2MiB / 2GiB
seisra-p-pick-consumer-1 cpu=0.47% mem=34.04MiB / 125.7GiB
seisra-p-pick-consumer-2 cpu=0.48% mem=27.99MiB / 125.7GiB
seisra-p-pick-consumer-3 cpu=9.34% mem=28.19MiB / 125.7GiB
seisra-p-pick-consumer-4 cpu=0.40% mem=30.94MiB / 125.7GiB
seisra-p-pick-lb-1 cpu=0.00% mem=2.484MiB / 125.7GiB
seisra-public-api-1 cpu=0.34% mem=80.96MiB / 125.7GiB
seisra-record-stream-1 cpu=0.19% mem=81.8MiB / 125.7GiB
seisra-redis-1 cpu=5.90% mem=221.7MiB / 125.7GiB
seisra-redis-ai-1 cpu=5.10% mem=10.12MiB / 125.7GiB
seisra-runner-1 cpu=0.31% mem=118.9MiB / 125.7GiB
seisra-seedlink-1 cpu=0.01% mem=5.824MiB / 125.7GiB
seisra-seedlink-2 cpu=0.01% mem=5.723MiB / 125.7GiB
seisra-web-1 cpu=14.24% mem=23.21MiB / 125.7GiB
seisra-ws-general-1 cpu=22.23% mem=1.423GiB / 125.7GiB
seisra-ws-waveform-1 cpu=9.48% mem=4.436GiB / 125.7GiB

## PT-03 WebSocket 100 clients (k6)
time="2026-12-11T17:28:02Z" level=warning msg="Error from API server" error="listen tcp 127.0.0.1:6565: bind: address already in use"

     ✓ first message status connected

     checks.........................: 100.00% 100 out of 100
     data_received..................: 80 kB   1.3 kB/s
     data_sent......................: 49 kB   822 B/s
     http_req_blocked...............: avg=394.07µs min=394.07µs med=394.07µs p(90)=394.07µs p(95)=394.07µs max=394.07µs
     http_req_connecting............: avg=221.26µs min=221.26µs med=221.26µs p(90)=221.26µs p(95)=221.26µs max=221.26µs
     http_req_duration..............: avg=24.5ms   min=24.5ms   med=24.5ms   p(90)=24.5ms   p(95)=24.5ms   max=24.5ms  
       { expected_response:true }...: avg=24.5ms   min=24.5ms   med=24.5ms   p(90)=24.5ms   p(95)=24.5ms   max=24.5ms  
     http_req_failed................: 0.00%   0 out of 1
     http_req_receiving.............: avg=119.26µs min=119.26µs med=119.26µs p(90)=119.26µs p(95)=119.26µs max=119.26µs
     http_req_sending...............: avg=120.61µs min=120.61µs med=120.61µs p(90)=120.61µs p(95)=120.61µs max=120.61µs
     http_req_tls_handshaking.......: avg=0s       min=0s       med=0s       p(90)=0s       p(95)=0s       max=0s      
     http_req_waiting...............: avg=24.26ms  min=24.26ms  med=24.26ms  p(90)=24.26ms  p(95)=24.26ms  max=24.26ms 
     http_reqs......................: 1       0.016643/s
     iteration_duration.............: avg=1m0s     min=1m0s     med=1m0s     p(90)=1m0s     p(95)=1m0s     max=1m0s    
     iterations.....................: 100     1.664331/s
     vus............................: 100     min=100        max=100
     vus_max........................: 100     min=100        max=100
     ws_closes......................: 100     1.664331/s
     ✓ { code:4401 }................: 0       0/s
   ✓ ws_connected...................: 100.00% 100 out of 100
   ✓ ws_connecting..................: avg=21.23ms  min=8.51ms   med=19.65ms  p(90)=32.3ms   p(95)=36.34ms  max=48.28ms 
     ws_msgs_received...............: 100     1.664331/s
     ws_session_duration............: avg=1m0s     min=1m0s     med=1m0s     p(90)=1m0s     p(95)=1m0s     max=1m0s    
     ws_sessions....................: 100     1.664331/s


## PT-04/PT-05 Pipeline latency and Workbench duration
Live results since 2026-12-10 17:29 UTC (24 h)

| Tahap | n | p50 | p95 | maks |
|---|---|---|---|---|
| p_pick | 916 | 37 ms | 99 ms | 136 ms |
| phase_arrival | 1385 | 0 ms | 3 ms | 84 ms |
| association | 0 | – | – | – |
| locmag | 0 | – | – | – |
| end-to-end origin -> event (live) | 0 | – | – | – |
| baseline (event lama) | 0 | – | – | – |
| durasi run Workbench | 45 | 212 s | 1029 s | 1029 s |

Pick live per jam: 38.2

### Sampel: akhir (17:29:05Z)
p-pick consumer lag total: 0 over 4 partitions
loadavg: 7.65 7.74 5.30 3/4518 202513
k8s_calico-node_calico-node-qgs22_kube-system_e4e9e5fa-7349-48c1-9f63-d3ef0029c3e2_34 cpu=1.75% mem=86.06MiB / 476.8MiB
k8s_kube-proxy_kube-proxy-kwqpx_kube-system_9ff69d50-18a2-42bd-8318-a76a77c81748_27 cpu=20.09% mem=18.47MiB / 125.7GiB
k8s_nginx-proxy_nginx-proxy-riset-01_kube-system_af7d95c8abacb332896a6ef113d30d0d_32 cpu=0.01% mem=17.7MiB / 125.7GiB
k8s_node-cache_nodelocaldns-qg5s2_kube-system_e1118f77-f53d-4091-9dbe-d3cf2d4ffa53_6 cpu=0.12% mem=8.23MiB / 170MiB
k8s_POD_calico-node-qgs22_kube-system_e4e9e5fa-7349-48c1-9f63-d3ef0029c3e2_32 cpu=0.00% mem=448KiB / 125.7GiB
k8s_POD_gpu-feature-discovery-njbz5_node-feature-discovery_76c3d16b-4e83-40fd-b078-7c7c195ee2cb_6 cpu=0.00% mem=552KiB / 125.7GiB
k8s_POD_kube-proxy-kwqpx_kube-system_9ff69d50-18a2-42bd-8318-a76a77c81748_27 cpu=0.00% mem=440KiB / 125.7GiB
k8s_POD_nfd-worker-pwspc_node-feature-discovery_19b289cc-170d-4299-8065-6a9437b2452f_5 cpu=0.00% mem=372KiB / 125.7GiB
k8s_POD_nginx-proxy-riset-01_kube-system_af7d95c8abacb332896a6ef113d30d0d_32 cpu=0.00% mem=220KiB / 125.7GiB
k8s_POD_nodelocaldns-qg5s2_kube-system_e1118f77-f53d-4091-9dbe-d3cf2d4ffa53_6 cpu=0.00% mem=448KiB / 125.7GiB
k8s_POD_quakeflow-kafka-controller-0_gempa_8c80e0cf-37d3-4225-a1e8-84b25e52da37_1 cpu=0.00% mem=364KiB / 125.7GiB
k8s_POD_quakeflow-kafka-controller-1_gempa_8e4a67c3-9cfb-4bdb-8985-9c87614c5160_1 cpu=0.00% mem=364KiB / 125.7GiB
k8s_POD_quakeflow-kafka-controller-2_gempa_db53e28d-d2dc-41a3-b0dc-f10a868c6fcb_1 cpu=0.00% mem=364KiB / 125.7GiB
k8s_POD_quakeflow-mongodb-0_gempa_7e600888-b19e-4c2a-83a5-502a5153f732_1 cpu=0.00% mem=360KiB / 125.7GiB
k8s_worker_nfd-worker-pwspc_node-feature-discovery_19b289cc-170d-4299-8065-6a9437b2452f_137 cpu=0.00% mem=5.262MiB / 125.7GiB
magical_mirzakhani cpu=15.56% mem=51.67MiB / 125.7GiB
multihazard-sso-db-1 cpu=0.00% mem=41.29MiB / 125.7GiB
multihazard-sso-keycloak-1 cpu=0.19% mem=1.451GiB / 125.7GiB
seisra-api-1 cpu=238.96% mem=1.394GiB / 125.7GiB
seisra-archiver-1 cpu=0.01% mem=8.145MiB / 125.7GiB
seisra-archiver-2 cpu=0.01% mem=7.602MiB / 125.7GiB
seisra-archiver-3 cpu=0.01% mem=7.875MiB / 125.7GiB
seisra-association-1 cpu=0.48% mem=83.18MiB / 125.7GiB
seisra-cloudflared cpu=0.21% mem=18.4MiB / 125.7GiB
seisra-fdsn-1 cpu=1.14% mem=134.7MiB / 125.7GiB
seisra-fdsn-api-1 cpu=0.15% mem=47.6MiB / 125.7GiB
seisra-flusher-1 cpu=0.90% mem=69.61MiB / 125.7GiB
seisra-jobs-1 cpu=0.03% mem=35.47MiB / 125.7GiB
seisra-kafka-1 cpu=1.13% mem=744.1MiB / 125.7GiB
seisra-locmag-1 cpu=0.53% mem=312.9MiB / 125.7GiB
seisra-mongodb-1 cpu=46.21% mem=170.5MiB / 125.7GiB
seisra-phase-arrival-1 cpu=0.50% mem=92.42MiB / 125.7GiB
seisra-p-pick-1 cpu=0.22% mem=965.1MiB / 2GiB
seisra-p-pick-2 cpu=0.25% mem=946.2MiB / 2GiB
seisra-p-pick-3 cpu=0.28% mem=931.6MiB / 2GiB
seisra-p-pick-4 cpu=0.22% mem=960.2MiB / 2GiB
seisra-p-pick-consumer-1 cpu=0.57% mem=34.04MiB / 125.7GiB
seisra-p-pick-consumer-2 cpu=0.58% mem=27.99MiB / 125.7GiB
seisra-p-pick-consumer-3 cpu=0.39% mem=28.19MiB / 125.7GiB
seisra-p-pick-consumer-4 cpu=0.28% mem=30.94MiB / 125.7GiB
seisra-p-pick-lb-1 cpu=0.00% mem=2.484MiB / 125.7GiB
seisra-public-api-1 cpu=0.24% mem=80.96MiB / 125.7GiB
seisra-record-stream-1 cpu=0.18% mem=81.8MiB / 125.7GiB
seisra-redis-1 cpu=1.07% mem=221.7MiB / 125.7GiB
seisra-redis-ai-1 cpu=0.17% mem=10.12MiB / 125.7GiB
seisra-runner-1 cpu=0.23% mem=118.9MiB / 125.7GiB
seisra-seedlink-1 cpu=0.01% mem=5.824MiB / 125.7GiB
seisra-seedlink-2 cpu=0.01% mem=5.723MiB / 125.7GiB
seisra-sso-api-sso-1 cpu=0.52% mem=362.4MiB / 125.7GiB
seisra-sso-kc-sso-1 cpu=437.45% mem=483.6MiB / 125.7GiB
seisra-sso-mail-sso-1 cpu=0.00% mem=6.422MiB / 125.7GiB
seisra-web-1 cpu=13.72% mem=18.36MiB / 125.7GiB
seisra-ws-general-1 cpu=5.21% mem=1.432GiB / 125.7GiB
seisra-ws-waveform-1 cpu=8.58% mem=4.436GiB / 125.7GiB

## Ringkasan
| Endpoint | avg ms | p90 ms | p95 ms | maks ms | gagal |
|---|---|---|---|---|---|
| billing/summary | 91 | 117 | 153 | 7209 | 11.90% |
| event/getall | 81 | 90 | 124 | 7208 | 11.82% |
| pipeline/catalog | 83 | 99 | 133 | 7208 | 11.90% |
| station/org | 83 | 94 | 129 | 7208 | 11.93% |
| user/me | 96 | 122 | 160 | 7208 | 11.80% |
| web/index | 3 | 9 | 13 | 68 | 0.00% |
| semua (PT-02) | 72 | 97 | 132 | 7209 | 10.13% |

vus_max API: 50
WebSocket terhubung: 100 dari 100 (rate 1), ws_connecting p95: 36 ms, ditutup 4401: 0
