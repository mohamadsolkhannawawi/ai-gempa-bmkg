# Seisra performance run 2026-12-11T17:21:05Z

## Host
CPU cores: 16
Mem:           125Gi        16Gi        92Gi        32Mi        17Gi       108Gi
      1 api Up 21 seconds (healthy)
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
      1 web Up 6 minutes
      1 ws-general Up 27 minutes
      1 ws-waveform Up 7 hours

## PT-06 Ingest backlog and resources

### Sampel: sebelum uji (17:21:05Z)
p-pick consumer lag total: 0 over 4 partitions
loadavg: 1.50 1.59 2.54 1/4500 157783
k8s_calico-node_calico-node-qgs22_kube-system_e4e9e5fa-7349-48c1-9f63-d3ef0029c3e2_34 cpu=2.68% mem=86.34MiB / 476.8MiB
k8s_kube-proxy_kube-proxy-kwqpx_kube-system_9ff69d50-18a2-42bd-8318-a76a77c81748_27 cpu=0.00% mem=17.69MiB / 125.7GiB
k8s_nginx-proxy_nginx-proxy-riset-01_kube-system_af7d95c8abacb332896a6ef113d30d0d_32 cpu=0.11% mem=17.71MiB / 125.7GiB
k8s_node-cache_nodelocaldns-qg5s2_kube-system_e1118f77-f53d-4091-9dbe-d3cf2d4ffa53_6 cpu=0.21% mem=8.227MiB / 170MiB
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
multihazard-sso-db-1 cpu=0.00% mem=42.89MiB / 125.7GiB
multihazard-sso-keycloak-1 cpu=0.33% mem=1.4GiB / 125.7GiB
seisra-api-1 cpu=5.65% mem=1.298GiB / 125.7GiB
seisra-archiver-1 cpu=0.01% mem=8.145MiB / 125.7GiB
seisra-archiver-2 cpu=0.01% mem=7.602MiB / 125.7GiB
seisra-archiver-3 cpu=0.01% mem=7.875MiB / 125.7GiB
seisra-association-1 cpu=0.68% mem=83.18MiB / 125.7GiB
seisra-cloudflared cpu=0.43% mem=18.43MiB / 125.7GiB
seisra-fdsn-1 cpu=1.52% mem=134MiB / 125.7GiB
seisra-fdsn-api-1 cpu=0.21% mem=47.6MiB / 125.7GiB
seisra-flusher-1 cpu=0.97% mem=69.61MiB / 125.7GiB
seisra-jobs-1 cpu=24.56% mem=57.55MiB / 125.7GiB
seisra-kafka-1 cpu=1.73% mem=744MiB / 125.7GiB
seisra-locmag-1 cpu=0.82% mem=312.9MiB / 125.7GiB
seisra-mongodb-1 cpu=1.58% mem=135.1MiB / 125.7GiB
seisra-phase-arrival-1 cpu=0.96% mem=92.39MiB / 125.7GiB
seisra-p-pick-1 cpu=0.38% mem=965.1MiB / 2GiB
seisra-p-pick-2 cpu=0.32% mem=946.2MiB / 2GiB
seisra-p-pick-3 cpu=0.32% mem=931.6MiB / 2GiB
seisra-p-pick-4 cpu=0.31% mem=960.2MiB / 2GiB
seisra-p-pick-consumer-1 cpu=0.43% mem=34.04MiB / 125.7GiB
seisra-p-pick-consumer-2 cpu=0.50% mem=27.99MiB / 125.7GiB
seisra-p-pick-consumer-3 cpu=0.73% mem=28.19MiB / 125.7GiB
seisra-p-pick-consumer-4 cpu=0.56% mem=30.94MiB / 125.7GiB
seisra-p-pick-lb-1 cpu=0.00% mem=2.484MiB / 125.7GiB
seisra-public-api-1 cpu=0.34% mem=80.86MiB / 125.7GiB
seisra-record-stream-1 cpu=0.22% mem=81.8MiB / 125.7GiB
seisra-redis-1 cpu=0.20% mem=221.8MiB / 125.7GiB
seisra-redis-ai-1 cpu=0.19% mem=10.12MiB / 125.7GiB
seisra-runner-1 cpu=0.41% mem=118.8MiB / 125.7GiB
seisra-seedlink-1 cpu=0.01% mem=5.824MiB / 125.7GiB
seisra-seedlink-2 cpu=0.01% mem=5.723MiB / 125.7GiB
seisra-web-1 cpu=0.12% mem=12.64MiB / 125.7GiB
seisra-ws-general-1 cpu=8.00% mem=1.428GiB / 125.7GiB
seisra-ws-waveform-1 cpu=11.43% mem=4.531GiB / 125.7GiB

## PT-01/PT-02 API read (k6)

     ✓ web 200
     ✗ api status true
      ↳  88% — ✓ 48362 / ✗ 6143

     checks.........................: 90.60% 59263 out of 65406
     data_received..................: 182 MB 490 kB/s
     data_sent......................: 22 MB  60 kB/s
     http_req_blocked...............: avg=16.22µs  min=1.77µs   med=5.71µs  p(90)=16.2µs   p(95)=63.8µs   max=14.31ms
     http_req_connecting............: avg=2.57µs   min=0s       med=0s      p(90)=0s       p(95)=0s       max=14.01ms
     http_req_duration..............: avg=94.85ms  min=250.31µs med=22.81ms p(90)=97.96ms  p(95)=142.18ms max=7.22s  
       { expected_response:true }...: avg=73.59ms  min=250.31µs med=25.27ms p(90)=101.16ms p(95)=143ms    max=5.95s  
     ✓ { name:billing/summary }.....: avg=116.78ms min=305.88µs med=32.28ms p(90)=118.84ms p(95)=170ms    max=7.22s  
     ✓ { name:event/getall }........: avg=108.27ms min=342.01µs med=23.23ms p(90)=93.1ms   p(95)=137.98ms max=7.22s  
     ✓ { name:pipeline/catalog }....: avg=108.39ms min=335.78µs med=26.32ms p(90)=101.17ms p(95)=147.01ms max=7.22s  
     ✓ { name:station/org }.........: avg=109.48ms min=401.58µs med=27.9ms  p(90)=97.88ms  p(95)=142.11ms max=7.22s  
     ✓ { name:user/me }.............: avg=123.6ms  min=415.44µs med=35.64ms p(90)=125.75ms p(95)=176.14ms max=7.22s  
     ✓ { name:web/index }...........: avg=2.61ms   min=250.31µs med=856.7µs p(90)=7.3ms    p(95)=12.08ms  max=82.41ms
     ✓ { test:PT-01 }...............: avg=116.36ms min=385.46µs med=17.31ms p(90)=39.8ms   p(95)=95.67ms  max=4.28s  
     ✓ { test:PT-02 }...............: avg=94.34ms  min=250.31µs med=23.17ms p(90)=98.61ms  p(95)=142.45ms max=7.22s  
     http_req_failed................: 9.39%  6143 out of 65407
     ✗ { name:billing/summary }.....: 11.25% 1227 out of 10901
     ✗ { name:event/getall }........: 11.21% 1223 out of 10901
     ✗ { name:pipeline/catalog }....: 11.29% 1231 out of 10901
     ✗ { name:station/org }.........: 11.22% 1224 out of 10901
     ✗ { name:user/me }.............: 11.35% 1238 out of 10901
     ✓ { name:web/index }...........: 0.00%  0 out of 10901
     ✓ { test:PT-01 }...............: 0.00%  0 out of 1524
     ✗ { test:PT-02 }...............: 9.61%  6143 out of 63882
     http_req_receiving.............: avg=83.16µs  min=16.8µs   med=64.96µs p(90)=124.55µs p(95)=155.14µs max=20.03ms
     http_req_sending...............: avg=18.71µs  min=5.57µs   med=14.59µs p(90)=28.11µs  p(95)=32.88µs  max=5.51ms 
     http_req_tls_handshaking.......: avg=0s       min=0s       med=0s      p(90)=0s       p(95)=0s       max=0s     
     http_req_waiting...............: avg=94.75ms  min=199.01µs med=22.7ms  p(90)=97.85ms  p(95)=142.09ms max=7.22s  
     http_reqs......................: 65407  176.271304/s
     ✓ { test:PT-01 }...............: 1524   4.107167/s
     ✓ { test:PT-02 }...............: 63882  172.161442/s
     iteration_duration.............: avg=1.13s    min=1s       med=1.04s   p(90)=1.14s    p(95)=1.19s    max=8.22s  
     iterations.....................: 10901  29.378101/s
     vus............................: 1      min=0              max=50
     vus_max........................: 50     min=50             max=50

time="2026-12-11T17:27:22Z" level=error msg="thresholds on metrics 'http_req_failed{name:billing/summary}, http_req_failed{name:event/getall}, http_req_failed{name:pipeline/catalog}, http_req_failed{name:station/org}, http_req_failed{name:user/me}, http_req_failed{test:PT-02}' have been crossed"
FAILED: PT-01/PT-02 (k6 run or threshold)

### Sampel: setelah PT-02 (17:27:23Z)
p-pick consumer lag total: 0 over 4 partitions
loadavg: 10.59 8.10 5.12 12/3977 192412
gifted_hertz cpu=11.62% mem=51.97MiB / 125.7GiB
k8s_calico-node_calico-node-qgs22_kube-system_e4e9e5fa-7349-48c1-9f63-d3ef0029c3e2_34 cpu=1.91% mem=86.06MiB / 476.8MiB
k8s_kube-proxy_kube-proxy-kwqpx_kube-system_9ff69d50-18a2-42bd-8318-a76a77c81748_27 cpu=0.02% mem=17.82MiB / 125.7GiB
k8s_nginx-proxy_nginx-proxy-riset-01_kube-system_af7d95c8abacb332896a6ef113d30d0d_32 cpu=0.00% mem=17.7MiB / 125.7GiB
k8s_node-cache_nodelocaldns-qg5s2_kube-system_e1118f77-f53d-4091-9dbe-d3cf2d4ffa53_6 cpu=0.25% mem=8.227MiB / 170MiB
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
magical_mirzakhani cpu=21.88% mem=46.28MiB / 125.7GiB
multihazard-sso-db-1 cpu=0.00% mem=41.3MiB / 125.7GiB
multihazard-sso-keycloak-1 cpu=0.20% mem=1.449GiB / 125.7GiB
seisra-api-1 cpu=421.95% mem=1.394GiB / 125.7GiB
seisra-archiver-1 cpu=0.01% mem=8.145MiB / 125.7GiB
seisra-archiver-2 cpu=0.01% mem=7.602MiB / 125.7GiB
seisra-archiver-3 cpu=0.01% mem=7.875MiB / 125.7GiB
seisra-association-1 cpu=0.77% mem=83.18MiB / 125.7GiB
seisra-cloudflared cpu=0.36% mem=18.46MiB / 125.7GiB
seisra-fdsn-1 cpu=1.52% mem=134.6MiB / 125.7GiB
seisra-fdsn-api-1 cpu=0.21% mem=47.6MiB / 125.7GiB
seisra-flusher-1 cpu=1.04% mem=69.61MiB / 125.7GiB
seisra-jobs-1 cpu=0.04% mem=35.46MiB / 125.7GiB
seisra-kafka-1 cpu=1.74% mem=744MiB / 125.7GiB
seisra-locmag-1 cpu=0.63% mem=312.9MiB / 125.7GiB
seisra-mongodb-1 cpu=80.57% mem=143MiB / 125.7GiB
seisra-phase-arrival-1 cpu=0.72% mem=92.42MiB / 125.7GiB
seisra-p-pick-1 cpu=0.31% mem=965.1MiB / 2GiB
seisra-p-pick-2 cpu=0.31% mem=946.2MiB / 2GiB
seisra-p-pick-3 cpu=0.31% mem=931.6MiB / 2GiB
seisra-p-pick-4 cpu=0.32% mem=960.2MiB / 2GiB
seisra-p-pick-consumer-1 cpu=0.71% mem=34.04MiB / 125.7GiB
seisra-p-pick-consumer-2 cpu=1.01% mem=27.99MiB / 125.7GiB
seisra-p-pick-consumer-3 cpu=0.70% mem=28.19MiB / 125.7GiB
seisra-p-pick-consumer-4 cpu=0.57% mem=30.94MiB / 125.7GiB
seisra-p-pick-lb-1 cpu=0.00% mem=2.484MiB / 125.7GiB
seisra-public-api-1 cpu=0.34% mem=80.96MiB / 125.7GiB
seisra-record-stream-1 cpu=0.22% mem=81.8MiB / 125.7GiB
seisra-redis-1 cpu=1.59% mem=221.8MiB / 125.7GiB
seisra-redis-ai-1 cpu=0.18% mem=10.12MiB / 125.7GiB
seisra-runner-1 cpu=0.28% mem=118.9MiB / 125.7GiB
seisra-seedlink-1 cpu=0.00% mem=5.824MiB / 125.7GiB
seisra-seedlink-2 cpu=0.01% mem=5.723MiB / 125.7GiB
seisra-web-1 cpu=24.93% mem=22.55MiB / 125.7GiB
seisra-ws-general-1 cpu=5.67% mem=840.2MiB / 125.7GiB
seisra-ws-waveform-1 cpu=9.67% mem=4.436GiB / 125.7GiB

## PT-03 WebSocket 100 clients (k6)

     ✓ first message status connected

     checks.........................: 100.00% 100 out of 100
     data_received..................: 80 kB   1.3 kB/s
     data_sent......................: 49 kB   802 B/s
     http_req_blocked...............: avg=307.45µs min=307.45µs med=307.45µs p(90)=307.45µs p(95)=307.45µs max=307.45µs
     http_req_connecting............: avg=180.12µs min=180.12µs med=180.12µs p(90)=180.12µs p(95)=180.12µs max=180.12µs
     http_req_duration..............: avg=23.79ms  min=23.79ms  med=23.79ms  p(90)=23.79ms  p(95)=23.79ms  max=23.79ms 
       { expected_response:true }...: avg=23.79ms  min=23.79ms  med=23.79ms  p(90)=23.79ms  p(95)=23.79ms  max=23.79ms 
     http_req_failed................: 0.00%   0 out of 1
     http_req_receiving.............: avg=130.34µs min=130.34µs med=130.34µs p(90)=130.34µs p(95)=130.34µs max=130.34µs
     http_req_sending...............: avg=67.48µs  min=67.48µs  med=67.48µs  p(90)=67.48µs  p(95)=67.48µs  max=67.48µs 
     http_req_tls_handshaking.......: avg=0s       min=0s       med=0s       p(90)=0s       p(95)=0s       max=0s      
     http_req_waiting...............: avg=23.59ms  min=23.59ms  med=23.59ms  p(90)=23.59ms  p(95)=23.59ms  max=23.59ms 
     http_reqs......................: 1       0.016307/s
     iteration_duration.............: avg=1m0s     min=1m0s     med=1m0s     p(90)=1m1s     p(95)=1m1s     max=1m1s    
     iterations.....................: 100     1.630738/s
     vus............................: 29      min=29         max=100
     vus_max........................: 100     min=100        max=100
     ws_closes......................: 100     1.630738/s
     ✓ { code:4401 }................: 0       0/s
   ✓ ws_connected...................: 100.00% 100 out of 100
   ✗ ws_connecting..................: avg=686.14ms min=20.72ms  med=878.08ms p(90)=1.19s    p(95)=1.24s    max=1.29s   
     ws_msgs_received...............: 100     1.630738/s
     ws_session_duration............: avg=1m0s     min=1m0s     med=1m0s     p(90)=1m1s     p(95)=1m1s     max=1m1s    
     ws_sessions....................: 100     1.630738/s

time="2026-12-11T17:28:31Z" level=error msg="thresholds on metrics 'ws_connecting' have been crossed"
FAILED: PT-03 (k6 run or threshold)

## PT-04/PT-05 Pipeline latency and Workbench duration
Live results since 2026-12-10 17:28 UTC (24 h)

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

### Sampel: akhir (17:28:33Z)
p-pick consumer lag total: 0 over 4 partitions
loadavg: 7.52 7.73 5.21 11/4461 199113
k8s_calico-node_calico-node-qgs22_kube-system_e4e9e5fa-7349-48c1-9f63-d3ef0029c3e2_34 cpu=2.88% mem=86.05MiB / 476.8MiB
k8s_kube-proxy_kube-proxy-kwqpx_kube-system_9ff69d50-18a2-42bd-8318-a76a77c81748_27 cpu=0.01% mem=18.75MiB / 125.7GiB
k8s_nginx-proxy_nginx-proxy-riset-01_kube-system_af7d95c8abacb332896a6ef113d30d0d_32 cpu=0.06% mem=17.7MiB / 125.7GiB
k8s_node-cache_nodelocaldns-qg5s2_kube-system_e1118f77-f53d-4091-9dbe-d3cf2d4ffa53_6 cpu=0.28% mem=8.227MiB / 170MiB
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
magical_mirzakhani cpu=23.44% mem=49.34MiB / 125.7GiB
multihazard-sso-db-1 cpu=0.01% mem=41.29MiB / 125.7GiB
multihazard-sso-keycloak-1 cpu=0.22% mem=1.451GiB / 125.7GiB
seisra-api-1 cpu=317.26% mem=1.393GiB / 125.7GiB
seisra-archiver-1 cpu=0.00% mem=8.145MiB / 125.7GiB
seisra-archiver-2 cpu=0.01% mem=7.602MiB / 125.7GiB
seisra-archiver-3 cpu=0.00% mem=7.875MiB / 125.7GiB
seisra-association-1 cpu=0.84% mem=83.18MiB / 125.7GiB
seisra-cloudflared cpu=0.30% mem=18.46MiB / 125.7GiB
seisra-fdsn-1 cpu=1.58% mem=134.7MiB / 125.7GiB
seisra-fdsn-api-1 cpu=0.22% mem=47.6MiB / 125.7GiB
seisra-flusher-1 cpu=1.17% mem=69.61MiB / 125.7GiB
seisra-jobs-1 cpu=0.07% mem=35.47MiB / 125.7GiB
seisra-kafka-1 cpu=10.07% mem=744.2MiB / 125.7GiB
seisra-locmag-1 cpu=0.62% mem=312.9MiB / 125.7GiB
seisra-mongodb-1 cpu=65.27% mem=165.8MiB / 125.7GiB
seisra-phase-arrival-1 cpu=0.92% mem=92.42MiB / 125.7GiB
seisra-p-pick-1 cpu=0.36% mem=965.1MiB / 2GiB
seisra-p-pick-2 cpu=0.36% mem=946.2MiB / 2GiB
seisra-p-pick-3 cpu=0.35% mem=931.6MiB / 2GiB
seisra-p-pick-4 cpu=0.36% mem=960.2MiB / 2GiB
seisra-p-pick-consumer-1 cpu=0.59% mem=34.05MiB / 125.7GiB
seisra-p-pick-consumer-2 cpu=0.53% mem=27.99MiB / 125.7GiB
seisra-p-pick-consumer-3 cpu=13.40% mem=28.19MiB / 125.7GiB
seisra-p-pick-consumer-4 cpu=0.92% mem=30.94MiB / 125.7GiB
seisra-p-pick-lb-1 cpu=0.00% mem=2.484MiB / 125.7GiB
seisra-public-api-1 cpu=0.34% mem=80.96MiB / 125.7GiB
seisra-record-stream-1 cpu=0.24% mem=81.8MiB / 125.7GiB
seisra-redis-1 cpu=1.28% mem=221.7MiB / 125.7GiB
seisra-redis-ai-1 cpu=0.22% mem=10.12MiB / 125.7GiB
seisra-runner-1 cpu=0.31% mem=118.9MiB / 125.7GiB
seisra-seedlink-1 cpu=0.01% mem=5.824MiB / 125.7GiB
seisra-seedlink-2 cpu=0.01% mem=5.723MiB / 125.7GiB
seisra-web-1 cpu=13.77% mem=22.11MiB / 125.7GiB
seisra-ws-general-1 cpu=30.89% mem=1.432GiB / 125.7GiB
seisra-ws-waveform-1 cpu=11.27% mem=4.436GiB / 125.7GiB
sleepy_hypatia cpu=0.52% mem=35.58MiB / 125.7GiB

## Ringkasan
| Endpoint | avg ms | p90 ms | p95 ms | maks ms | gagal |
|---|---|---|---|---|---|
| billing/summary | 117 | 119 | 170 | 7222 | 11.26% |
| event/getall | 108 | 93 | 138 | 7222 | 11.22% |
| pipeline/catalog | 108 | 101 | 147 | 7222 | 11.29% |
| station/org | 109 | 98 | 142 | 7222 | 11.23% |
| user/me | 124 | 126 | 176 | 7222 | 11.36% |
| web/index | 3 | 7 | 12 | 82 | 0.00% |
| semua (PT-02) | 94 | 99 | 142 | 7222 | 9.62% |

vus_max API: 50
WebSocket terhubung: 100 dari 100 (rate 1), ws_connecting p95: 1248 ms, ditutup 4401: 0
