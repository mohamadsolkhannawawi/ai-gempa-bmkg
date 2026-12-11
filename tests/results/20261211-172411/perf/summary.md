# Seisra performance run 2026-12-11T17:24:12Z

## Host
CPU cores: 16
Mem:           125Gi        15Gi        91Gi        32Mi        18Gi       108Gi
      1 api Up 23 seconds (healthy)
      3 archiver Up 7 hours
      1 association Up 7 hours
      1 fdsn-api Up 7 hours
      1 fdsn Up 7 hours
      1 flusher Up 7 hours
      1 jobs Up 1 second (health: starting)
      1 kafka Up 10 hours (healthy)
      1 locmag Up 7 hours
      1 mongodb Up 53 seconds (healthy)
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
      1 web Up 9 minutes
      1 ws-general Up 23 seconds
      1 ws-waveform Up 23 seconds

## PT-06 Ingest backlog and resources

### Sampel: sebelum uji (17:24:12Z)
p-pick consumer lag total: 0 over 4 partitions
loadavg: 15.81 5.73 3.80 30/4083 178662
blissful_wozniak cpu=14.77% mem=46.87MiB / 125.7GiB
gifted_hertz cpu=15.20% mem=43.62MiB / 125.7GiB
k8s_calico-node_calico-node-qgs22_kube-system_e4e9e5fa-7349-48c1-9f63-d3ef0029c3e2_34 cpu=2.59% mem=86.06MiB / 476.8MiB
k8s_kube-proxy_kube-proxy-kwqpx_kube-system_9ff69d50-18a2-42bd-8318-a76a77c81748_27 cpu=0.03% mem=17.91MiB / 125.7GiB
k8s_nginx-proxy_nginx-proxy-riset-01_kube-system_af7d95c8abacb332896a6ef113d30d0d_32 cpu=0.01% mem=17.7MiB / 125.7GiB
k8s_node-cache_nodelocaldns-qg5s2_kube-system_e1118f77-f53d-4091-9dbe-d3cf2d4ffa53_6 cpu=0.11% mem=8.223MiB / 170MiB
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
multihazard-sso-db-1 cpu=0.00% mem=41.16MiB / 125.7GiB
multihazard-sso-keycloak-1 cpu=0.20% mem=1.405GiB / 125.7GiB
seisra-api-1 cpu=419.29% mem=1.372GiB / 125.7GiB
seisra-archiver-1 cpu=0.01% mem=8.145MiB / 125.7GiB
seisra-archiver-2 cpu=0.00% mem=7.602MiB / 125.7GiB
seisra-archiver-3 cpu=0.00% mem=7.875MiB / 125.7GiB
seisra-association-1 cpu=0.51% mem=83.18MiB / 125.7GiB
seisra-cloudflared cpu=0.19% mem=18.46MiB / 125.7GiB
seisra-fdsn-1 cpu=1.07% mem=134.3MiB / 125.7GiB
seisra-fdsn-api-1 cpu=0.12% mem=47.6MiB / 125.7GiB
seisra-flusher-1 cpu=0.70% mem=69.61MiB / 125.7GiB
seisra-jobs-1 cpu=28.30% mem=56.57MiB / 125.7GiB
seisra-kafka-1 cpu=1.16% mem=744MiB / 125.7GiB
seisra-locmag-1 cpu=0.61% mem=312.9MiB / 125.7GiB
seisra-mongodb-1 cpu=76.69% mem=158.3MiB / 125.7GiB
seisra-phase-arrival-1 cpu=3.02% mem=92.42MiB / 125.7GiB
seisra-p-pick-1 cpu=0.20% mem=965.1MiB / 2GiB
seisra-p-pick-2 cpu=0.24% mem=946.2MiB / 2GiB
seisra-p-pick-3 cpu=0.22% mem=931.6MiB / 2GiB
seisra-p-pick-4 cpu=0.21% mem=960.2MiB / 2GiB
seisra-p-pick-consumer-1 cpu=0.23% mem=34.05MiB / 125.7GiB
seisra-p-pick-consumer-2 cpu=0.26% mem=27.99MiB / 125.7GiB
seisra-p-pick-consumer-3 cpu=0.30% mem=28.19MiB / 125.7GiB
seisra-p-pick-consumer-4 cpu=20.62% mem=30.94MiB / 125.7GiB
seisra-p-pick-lb-1 cpu=0.00% mem=2.484MiB / 125.7GiB
seisra-public-api-1 cpu=0.22% mem=80.96MiB / 125.7GiB
seisra-record-stream-1 cpu=0.17% mem=81.8MiB / 125.7GiB
seisra-redis-1 cpu=1.69% mem=222MiB / 125.7GiB
seisra-redis-ai-1 cpu=0.13% mem=10.12MiB / 125.7GiB
seisra-runner-1 cpu=0.31% mem=118.9MiB / 125.7GiB
seisra-seedlink-1 cpu=0.00% mem=5.824MiB / 125.7GiB
seisra-seedlink-2 cpu=0.00% mem=5.723MiB / 125.7GiB
seisra-web-1 cpu=22.16% mem=17.6MiB / 125.7GiB
seisra-ws-general-1 cpu=3.65% mem=839.9MiB / 125.7GiB
seisra-ws-waveform-1 cpu=7.63% mem=4.435GiB / 125.7GiB

## PT-01/PT-02 API read (k6)
time="2026-12-11T17:24:29Z" level=warning msg="Error from API server" error="listen tcp 127.0.0.1:6565: bind: address already in use"

     ✓ web 200
     ✗ api status true
      ↳  96% — ✓ 56529 / ✗ 2181

     checks.........................: 96.90% 68271 out of 70452
     data_received..................: 207 MB 557 kB/s
     data_sent......................: 24 MB  65 kB/s
     http_req_blocked...............: avg=16.61µs min=1.72µs   med=6.83µs   p(90)=21.9µs   p(95)=69.59µs  max=16.1ms  
     http_req_connecting............: avg=1.72µs  min=0s       med=0s       p(90)=0s       p(95)=0s       max=11.62ms 
     http_req_duration..............: avg=31.8ms  min=268.45µs med=22.15ms  p(90)=68.52ms  p(95)=93.07ms  max=555.56ms
       { expected_response:true }...: avg=32.38ms min=268.45µs med=22.69ms  p(90)=69.51ms  p(95)=94ms     max=555.56ms
     ✓ { name:billing/summary }.....: avg=41.78ms min=3.56ms   med=29.82ms  p(90)=82.65ms  p(95)=109.72ms max=551.53ms
     ✓ { name:event/getall }........: avg=31.54ms min=3.1ms    med=21.24ms  p(90)=63.12ms  p(95)=86.47ms  max=508.11ms
     ✓ { name:pipeline/catalog }....: avg=34.69ms min=3.19ms   med=23.9ms   p(90)=69.27ms  p(95)=94.21ms  max=542.44ms
     ✓ { name:station/org }.........: avg=35.7ms  min=3.22ms   med=26.66ms  p(90)=67.11ms  p(95)=89.27ms  max=538.96ms
     ✓ { name:user/me }.............: avg=44.94ms min=3.05ms   med=32.78ms  p(90)=87.47ms  p(95)=116.31ms max=555.56ms
     ✓ { name:web/index }...........: avg=2.16ms  min=268.45µs med=855.53µs p(90)=5.17ms   p(95)=9.71ms   max=94.49ms 
     ✓ { test:PT-01 }...............: avg=42.49ms min=298.31µs med=30.16ms  p(90)=98.53ms  p(95)=128.82ms max=388.01ms
     ✓ { test:PT-02 }...............: avg=31.54ms min=268.45µs med=22.02ms  p(90)=67.63ms  p(95)=91.96ms  max=555.56ms
     http_req_failed................: 3.09%  2181 out of 70453
     ✗ { name:billing/summary }.....: 3.71%  436 out of 11742
     ✗ { name:event/getall }........: 3.66%  430 out of 11742
     ✗ { name:pipeline/catalog }....: 3.78%  445 out of 11742
     ✗ { name:station/org }.........: 3.70%  435 out of 11742
     ✗ { name:user/me }.............: 3.70%  435 out of 11742
     ✓ { name:web/index }...........: 0.00%  0 out of 11742
     ✗ { test:PT-01 }...............: 1.29%  22 out of 1698
     ✗ { test:PT-02 }...............: 3.14%  2159 out of 68754
     http_req_receiving.............: avg=87.8µs  min=17.41µs  med=70.08µs  p(90)=135.17µs p(95)=160.06µs max=12.07ms 
     http_req_sending...............: avg=21.08µs min=5.23µs   med=16.52µs  p(90)=31.03µs  p(95)=34.84µs  max=8.96ms  
     http_req_tls_handshaking.......: avg=0s      min=0s       med=0s       p(90)=0s       p(95)=0s       max=0s      
     http_req_waiting...............: avg=31.69ms min=216.7µs  med=22.03ms  p(90)=68.42ms  p(95)=92.96ms  max=555.47ms
     http_reqs......................: 70453  189.93946/s
     ✓ { test:PT-01 }...............: 1698   4.577764/s
     ✓ { test:PT-02 }...............: 68754  185.359/s
     iteration_duration.............: avg=1.05s   min=1s       med=1.03s    p(90)=1.09s    p(95)=1.13s    max=1.55s   
     iterations.....................: 11742  31.656127/s
     vus............................: 1      min=0              max=50
     vus_max........................: 50     min=50             max=50

time="2026-12-11T17:30:40Z" level=error msg="thresholds on metrics 'http_req_failed{name:billing/summary}, http_req_failed{name:event/getall}, http_req_failed{name:pipeline/catalog}, http_req_failed{name:station/org}, http_req_failed{name:user/me}, http_req_failed{test:PT-01}, http_req_failed{test:PT-02}' have been crossed"
FAILED: PT-01/PT-02 (k6 run or threshold)

### Sampel: setelah PT-02 (17:30:41Z)
p-pick consumer lag total: 0 over 4 partitions
loadavg: 4.30 6.69 5.18 1/4295 210826
k8s_calico-node_calico-node-qgs22_kube-system_e4e9e5fa-7349-48c1-9f63-d3ef0029c3e2_34 cpu=2.32% mem=86.07MiB / 476.8MiB
k8s_kube-proxy_kube-proxy-kwqpx_kube-system_9ff69d50-18a2-42bd-8318-a76a77c81748_27 cpu=0.00% mem=18.01MiB / 125.7GiB
k8s_nginx-proxy_nginx-proxy-riset-01_kube-system_af7d95c8abacb332896a6ef113d30d0d_32 cpu=0.02% mem=17.7MiB / 125.7GiB
k8s_node-cache_nodelocaldns-qg5s2_kube-system_e1118f77-f53d-4091-9dbe-d3cf2d4ffa53_6 cpu=0.20% mem=8.227MiB / 170MiB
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
multihazard-sso-db-1 cpu=0.00% mem=41.3MiB / 125.7GiB
multihazard-sso-keycloak-1 cpu=0.22% mem=1.454GiB / 125.7GiB
seisra-api-1 cpu=3.76% mem=1.39GiB / 125.7GiB
seisra-archiver-1 cpu=0.01% mem=8.145MiB / 125.7GiB
seisra-archiver-2 cpu=0.01% mem=7.602MiB / 125.7GiB
seisra-archiver-3 cpu=0.01% mem=7.875MiB / 125.7GiB
seisra-association-1 cpu=0.70% mem=83.18MiB / 125.7GiB
seisra-cloudflared cpu=0.28% mem=18.4MiB / 125.7GiB
seisra-fdsn-1 cpu=1.47% mem=134.9MiB / 125.7GiB
seisra-fdsn-api-1 cpu=0.21% mem=47.6MiB / 125.7GiB
seisra-flusher-1 cpu=1.00% mem=69.61MiB / 125.7GiB
seisra-jobs-1 cpu=0.07% mem=35.49MiB / 125.7GiB
seisra-kafka-1 cpu=37.54% mem=746.3MiB / 125.7GiB
seisra-locmag-1 cpu=0.93% mem=313.2MiB / 125.7GiB
seisra-mongodb-1 cpu=1.10% mem=169.9MiB / 125.7GiB
seisra-phase-arrival-1 cpu=0.82% mem=92.42MiB / 125.7GiB
seisra-p-pick-1 cpu=0.31% mem=965.1MiB / 2GiB
seisra-p-pick-2 cpu=0.34% mem=946.2MiB / 2GiB
seisra-p-pick-3 cpu=0.30% mem=931.6MiB / 2GiB
seisra-p-pick-4 cpu=0.28% mem=960.2MiB / 2GiB
seisra-p-pick-consumer-1 cpu=0.47% mem=34.04MiB / 125.7GiB
seisra-p-pick-consumer-2 cpu=0.46% mem=27.99MiB / 125.7GiB
seisra-p-pick-consumer-3 cpu=0.64% mem=28.19MiB / 125.7GiB
seisra-p-pick-consumer-4 cpu=0.59% mem=30.94MiB / 125.7GiB
seisra-p-pick-lb-1 cpu=0.00% mem=2.484MiB / 125.7GiB
seisra-public-api-1 cpu=0.28% mem=80.96MiB / 125.7GiB
seisra-record-stream-1 cpu=0.21% mem=81.8MiB / 125.7GiB
seisra-redis-1 cpu=0.17% mem=221.7MiB / 125.7GiB
seisra-redis-ai-1 cpu=0.19% mem=10.12MiB / 125.7GiB
seisra-runner-1 cpu=0.42% mem=118.9MiB / 125.7GiB
seisra-seedlink-1 cpu=0.01% mem=5.824MiB / 125.7GiB
seisra-seedlink-2 cpu=0.01% mem=5.723MiB / 125.7GiB
seisra-web-1 cpu=0.00% mem=15.49MiB / 125.7GiB
seisra-ws-general-1 cpu=7.40% mem=1.433GiB / 125.7GiB
seisra-ws-waveform-1 cpu=11.35% mem=4.436GiB / 125.7GiB

## PT-03 WebSocket 100 clients (k6)

     ✓ first message status connected

     checks.........................: 100.00% 100 out of 100
     data_received..................: 80 kB   1.3 kB/s
     data_sent......................: 50 kB   824 B/s
     http_req_blocked...............: avg=311.58µs min=311.58µs med=311.58µs p(90)=311.58µs p(95)=311.58µs max=311.58µs
     http_req_connecting............: avg=208.59µs min=208.59µs med=208.59µs p(90)=208.59µs p(95)=208.59µs max=208.59µs
     http_req_duration..............: avg=25.28ms  min=25.28ms  med=25.28ms  p(90)=25.28ms  p(95)=25.28ms  max=25.28ms 
       { expected_response:true }...: avg=25.28ms  min=25.28ms  med=25.28ms  p(90)=25.28ms  p(95)=25.28ms  max=25.28ms 
     http_req_failed................: 0.00%   0 out of 1
     http_req_receiving.............: avg=188.6µs  min=188.6µs  med=188.6µs  p(90)=188.6µs  p(95)=188.6µs  max=188.6µs 
     http_req_sending...............: avg=72.79µs  min=72.79µs  med=72.79µs  p(90)=72.79µs  p(95)=72.79µs  max=72.79µs 
     http_req_tls_handshaking.......: avg=0s       min=0s       med=0s       p(90)=0s       p(95)=0s       max=0s      
     http_req_waiting...............: avg=25.02ms  min=25.02ms  med=25.02ms  p(90)=25.02ms  p(95)=25.02ms  max=25.02ms 
     http_reqs......................: 1       0.016645/s
     iteration_duration.............: avg=1m0s     min=1m0s     med=1m0s     p(90)=1m0s     p(95)=1m0s     max=1m0s    
     iterations.....................: 100     1.664534/s
     vus............................: 100     min=100        max=100
     vus_max........................: 100     min=100        max=100
     ws_closes......................: 100     1.664534/s
     ✓ { code:4401 }................: 0       0/s
   ✓ ws_connected...................: 100.00% 100 out of 100
   ✓ ws_connecting..................: avg=20.8ms   min=6.08ms   med=17.37ms  p(90)=31.34ms  p(95)=38.35ms  max=45.39ms 
     ws_msgs_received...............: 100     1.664534/s
     ws_session_duration............: avg=1m0s     min=1m0s     med=1m0s     p(90)=1m0s     p(95)=1m0s     max=1m0s    
     ws_sessions....................: 100     1.664534/s


## PT-04/PT-05 Pipeline latency and Workbench duration
Live results since 2026-12-10 17:31 UTC (24 h)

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

### Sampel: akhir (17:31:48Z)
p-pick consumer lag total: 0 over 4 partitions
loadavg: 2.56 5.74 4.95 2/4270 216101
k8s_calico-node_calico-node-qgs22_kube-system_e4e9e5fa-7349-48c1-9f63-d3ef0029c3e2_34 cpu=3.52% mem=86.07MiB / 476.8MiB
k8s_kube-proxy_kube-proxy-kwqpx_kube-system_9ff69d50-18a2-42bd-8318-a76a77c81748_27 cpu=0.02% mem=17.63MiB / 125.7GiB
k8s_nginx-proxy_nginx-proxy-riset-01_kube-system_af7d95c8abacb332896a6ef113d30d0d_32 cpu=0.11% mem=17.7MiB / 125.7GiB
k8s_node-cache_nodelocaldns-qg5s2_kube-system_e1118f77-f53d-4091-9dbe-d3cf2d4ffa53_6 cpu=2.17% mem=8.227MiB / 170MiB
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
multihazard-sso-db-1 cpu=0.03% mem=41.3MiB / 125.7GiB
multihazard-sso-keycloak-1 cpu=0.93% mem=1.456GiB / 125.7GiB
seisra-api-1 cpu=3.25% mem=1.39GiB / 125.7GiB
seisra-archiver-1 cpu=0.01% mem=8.145MiB / 125.7GiB
seisra-archiver-2 cpu=0.01% mem=7.602MiB / 125.7GiB
seisra-archiver-3 cpu=0.01% mem=7.875MiB / 125.7GiB
seisra-association-1 cpu=0.99% mem=83.18MiB / 125.7GiB
seisra-cloudflared cpu=0.28% mem=18.4MiB / 125.7GiB
seisra-fdsn-1 cpu=1.83% mem=135MiB / 125.7GiB
seisra-fdsn-api-1 cpu=0.21% mem=47.6MiB / 125.7GiB
seisra-flusher-1 cpu=0.98% mem=69.61MiB / 125.7GiB
seisra-jobs-1 cpu=0.14% mem=35.51MiB / 125.7GiB
seisra-kafka-1 cpu=1.74% mem=744.1MiB / 125.7GiB
seisra-locmag-1 cpu=0.67% mem=312.9MiB / 125.7GiB
seisra-mongodb-1 cpu=1.33% mem=170.4MiB / 125.7GiB
seisra-phase-arrival-1 cpu=0.74% mem=92.42MiB / 125.7GiB
seisra-p-pick-1 cpu=0.31% mem=965.1MiB / 2GiB
seisra-p-pick-2 cpu=0.29% mem=946.2MiB / 2GiB
seisra-p-pick-3 cpu=0.31% mem=931.6MiB / 2GiB
seisra-p-pick-4 cpu=0.30% mem=960.2MiB / 2GiB
seisra-p-pick-consumer-1 cpu=0.37% mem=34.04MiB / 125.7GiB
seisra-p-pick-consumer-2 cpu=0.71% mem=27.99MiB / 125.7GiB
seisra-p-pick-consumer-3 cpu=19.13% mem=28.19MiB / 125.7GiB
seisra-p-pick-consumer-4 cpu=0.56% mem=30.94MiB / 125.7GiB
seisra-p-pick-lb-1 cpu=0.00% mem=2.484MiB / 125.7GiB
seisra-public-api-1 cpu=0.27% mem=80.96MiB / 125.7GiB
seisra-record-stream-1 cpu=0.20% mem=81.8MiB / 125.7GiB
seisra-redis-1 cpu=0.16% mem=221.7MiB / 125.7GiB
seisra-redis-ai-1 cpu=0.23% mem=10.12MiB / 125.7GiB
seisra-runner-1 cpu=0.46% mem=118.9MiB / 125.7GiB
seisra-seedlink-1 cpu=0.01% mem=5.824MiB / 125.7GiB
seisra-seedlink-2 cpu=0.01% mem=5.723MiB / 125.7GiB
seisra-web-1 cpu=0.00% mem=13.72MiB / 125.7GiB
seisra-ws-general-1 cpu=7.41% mem=1.436GiB / 125.7GiB
seisra-ws-waveform-1 cpu=10.79% mem=4.436GiB / 125.7GiB

## Ringkasan
| Endpoint | avg ms | p90 ms | p95 ms | maks ms | gagal |
|---|---|---|---|---|---|
| billing/summary | 42 | 83 | 110 | 552 | 3.71% |
| event/getall | 32 | 63 | 86 | 508 | 3.66% |
| pipeline/catalog | 35 | 69 | 94 | 542 | 3.79% |
| station/org | 36 | 67 | 89 | 539 | 3.70% |
| user/me | 45 | 87 | 116 | 556 | 3.70% |
| web/index | 2 | 5 | 10 | 94 | 0.00% |
| semua (PT-02) | 32 | 68 | 92 | 556 | 3.14% |

vus_max API: 50
WebSocket terhubung: 100 dari 100 (rate 1), ws_connecting p95: 38 ms, ditutup 4401: 0
