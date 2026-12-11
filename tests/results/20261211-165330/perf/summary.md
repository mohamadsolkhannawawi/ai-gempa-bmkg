# Seisra performance run 2026-12-11T16:53:31Z

## Host
CPU cores: 16
Mem:           125Gi        16Gi        92Gi        74Mi        16Gi       107Gi
      1 api Up 34 minutes (healthy)
      3 archiver Up 7 hours
      1 association Up 7 hours
      1 fdsn-api Up 7 hours
      1 fdsn Up 7 hours
      1 flusher Up 7 hours
      1 jobs Up 7 hours (healthy)
      1 kafka Up 9 hours (healthy)
      1 locmag Up 7 hours
      1 mongodb Up 49 minutes (healthy)
      1 phase-arrival Up About an hour
      4 p-pick-consumer Up 7 hours
      1 p-pick-lb Up 7 hours
      4 p-pick Up 7 hours
      1 public-api Up 34 minutes
      1 record-stream Up 7 hours
      1 redis-ai Up 9 hours (healthy)
      1 redis Up 9 hours (healthy)
      1 runner Up 7 hours
      2 seedlink Up 7 hours
      1 web Up 24 minutes
      1 ws-general Up 1 second
      1 ws-waveform Up 7 hours

## PT-06 Ingest backlog and resources

### Sampel: sebelum uji (16:53:31Z)
p-pick consumer lag total: 0 over 4 partitions
loadavg: 3.89 4.37 3.74 8/4571 31129
k8s_calico-node_calico-node-qgs22_kube-system_e4e9e5fa-7349-48c1-9f63-d3ef0029c3e2_34 cpu=2.21% mem=86.05MiB / 476.8MiB
k8s_kube-proxy_kube-proxy-kwqpx_kube-system_9ff69d50-18a2-42bd-8318-a76a77c81748_27 cpu=0.00% mem=18.01MiB / 125.7GiB
k8s_nginx-proxy_nginx-proxy-riset-01_kube-system_af7d95c8abacb332896a6ef113d30d0d_32 cpu=0.04% mem=17.7MiB / 125.7GiB
k8s_node-cache_nodelocaldns-qg5s2_kube-system_e1118f77-f53d-4091-9dbe-d3cf2d4ffa53_6 cpu=0.23% mem=8.227MiB / 170MiB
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
k8s_worker_nfd-worker-pwspc_node-feature-discovery_19b289cc-170d-4299-8065-6a9437b2452f_137 cpu=0.00% mem=5.277MiB / 125.7GiB
seisra-api-1 cpu=6.33% mem=1.323GiB / 125.7GiB
seisra-archiver-1 cpu=0.01% mem=8.145MiB / 125.7GiB
seisra-archiver-2 cpu=0.01% mem=7.602MiB / 125.7GiB
seisra-archiver-3 cpu=0.00% mem=7.875MiB / 125.7GiB
seisra-association-1 cpu=0.82% mem=83.18MiB / 125.7GiB
seisra-cloudflared cpu=0.28% mem=18.56MiB / 125.7GiB
seisra-fdsn-1 cpu=1.72% mem=131.6MiB / 125.7GiB
seisra-fdsn-api-1 cpu=0.20% mem=47.6MiB / 125.7GiB
seisra-flusher-1 cpu=1.01% mem=69.61MiB / 125.7GiB
seisra-jobs-1 cpu=0.12% mem=36.38MiB / 125.7GiB
seisra-kafka-1 cpu=1.85% mem=743.7MiB / 125.7GiB
seisra-locmag-1 cpu=1.01% mem=312.9MiB / 125.7GiB
seisra-mongodb-1 cpu=1.45% mem=123.9MiB / 125.7GiB
seisra-phase-arrival-1 cpu=1.06% mem=92.38MiB / 125.7GiB
seisra-p-pick-1 cpu=0.32% mem=965.1MiB / 2GiB
seisra-p-pick-2 cpu=0.32% mem=946.2MiB / 2GiB
seisra-p-pick-3 cpu=0.37% mem=931.6MiB / 2GiB
seisra-p-pick-4 cpu=0.32% mem=960.2MiB / 2GiB
seisra-p-pick-consumer-1 cpu=0.44% mem=34.04MiB / 125.7GiB
seisra-p-pick-consumer-2 cpu=0.48% mem=27.99MiB / 125.7GiB
seisra-p-pick-consumer-3 cpu=0.45% mem=28.19MiB / 125.7GiB
seisra-p-pick-consumer-4 cpu=0.39% mem=30.94MiB / 125.7GiB
seisra-p-pick-lb-1 cpu=0.00% mem=2.484MiB / 125.7GiB
seisra-public-api-1 cpu=0.29% mem=80.8MiB / 125.7GiB
seisra-record-stream-1 cpu=0.21% mem=81.8MiB / 125.7GiB
seisra-redis-1 cpu=0.18% mem=221.6MiB / 125.7GiB
seisra-redis-ai-1 cpu=0.21% mem=10.12MiB / 125.7GiB
seisra-runner-1 cpu=0.49% mem=118.8MiB / 125.7GiB
seisra-seedlink-1 cpu=0.01% mem=5.824MiB / 125.7GiB
seisra-seedlink-2 cpu=0.01% mem=5.723MiB / 125.7GiB
seisra-web-1 cpu=0.00% mem=13.82MiB / 125.7GiB
seisra-ws-general-1 cpu=5.83% mem=839.7MiB / 125.7GiB
seisra-ws-waveform-1 cpu=11.72% mem=4.516GiB / 125.7GiB
synerra-tmp-keycloak cpu=0.27% mem=527MiB / 1.5GiB
synerra-wd-api-1 cpu=0.12% mem=67.71MiB / 1.5GiB
synerra-wd-consumer-1 cpu=0.09% mem=43.99MiB / 512MiB
synerra-wd-governance-api-1 cpu=0.14% mem=33.38MiB / 256MiB
synerra-wd-governance-assessor-1 cpu=0.11% mem=39.96MiB / 1GiB
synerra-wd-governance-audit-1 cpu=0.10% mem=34.18MiB / 512MiB
synerra-wd-governance-db-1 cpu=1.34% mem=48.68MiB / 1GiB
synerra-wd-governance-safety-1 cpu=0.15% mem=55.89MiB / 1GiB
synerra-wd-governance-watchdog-1 cpu=1.15% mem=54.59MiB / 1GiB
synerra-wd-governance-xai-1 cpu=0.10% mem=151.8MiB / 8GiB
synerra-wd-kafka-1 cpu=23.75% mem=490.1MiB / 1.5GiB
synerra-wd-minio-1 cpu=0.13% mem=216.6MiB / 1GiB
synerra-wd-ml-1 cpu=0.12% mem=219.9MiB / 1.5GiB
synerra-wd-nowcast-orchestrator-1 cpu=5.67% mem=67.57MiB / 2GiB
synerra-wd-nowcast-replay-1 cpu=0.02% mem=60.67MiB / 1GiB
synerra-wd-nowcast-worker-convgru-1 cpu=0.13% mem=61.46MiB / 4GiB
synerra-wd-nowcast-worker-espresso-1 cpu=0.13% mem=62.62MiB / 3GiB
synerra-wd-nowcast-worker-lightgbm-1 cpu=0.13% mem=60.48MiB / 2GiB
synerra-wd-nowcast-worker-pysteps-1 cpu=0.15% mem=60.42MiB / 2GiB
synerra-wd-postgres-1 cpu=9.72% mem=70.85MiB / 1GiB
synerra-wd-producer-1 cpu=0.02% mem=69.39MiB / 512MiB
synerra-wd-producer-biak-1 cpu=0.02% mem=69.45MiB / 512MiB
synerra-wd-release-gate-1 cpu=13.85% mem=64.05MiB / 768MiB
synerra-wd-trainer-1 cpu=0.00% mem=105.9MiB / 3GiB

## PT-01/PT-02 API read (k6)

     ✓ web 200
     ✓ api status true

     checks.........................: 100.00% 33888 out of 33888
     data_received..................: 102 MB  275 kB/s
     data_sent......................: 12 MB   31 kB/s
     http_req_blocked...............: avg=20.39µs  min=1.72µs   med=6.73µs   p(90)=44.18µs  p(95)=85.62µs  max=12.75ms 
     http_req_connecting............: avg=2.82µs   min=0s       med=0s       p(90)=0s       p(95)=0s       max=7.73ms  
     http_req_duration..............: avg=214.05ms min=273.84µs med=17.9ms   p(90)=248.17ms p(95)=1.59s    max=17.82s  
       { expected_response:true }...: avg=214.05ms min=273.84µs med=17.9ms   p(90)=248.17ms p(95)=1.59s    max=17.82s  
     ✓ { name:billing/summary }.....: avg=26.46ms  min=7.71ms   med=20.18ms  p(90)=48.55ms  p(95)=65.35ms  max=254.61ms
     ✓ { name:event/getall }........: avg=17.99ms  min=5.43ms   med=13.67ms  p(90)=32.27ms  p(95)=42.77ms  max=170.15ms
     ✓ { name:pipeline/catalog }....: avg=20.22ms  min=6.16ms   med=15.64ms  p(90)=36.59ms  p(95)=48.45ms  max=248.55ms
     ✗ { name:station/org }.........: avg=1.18s    min=60.2ms   med=356.84ms p(90)=3.05s    p(95)=3.53s    max=17.82s  
     ✓ { name:user/me }.............: avg=29.2ms   min=8.29ms   med=22.49ms  p(90)=53.94ms  p(95)=71.55ms  max=260.29ms
     ✓ { name:web/index }...........: avg=845.56µs min=273.84µs med=737.1µs  p(90)=1.33ms   p(95)=1.63ms   max=11.54ms 
     ✓ { test:PT-01 }...............: avg=32.94ms  min=312.41µs med=17.42ms  p(90)=106.77ms p(95)=134.77ms max=217.96ms
     ✗ { test:PT-02 }...............: avg=223.14ms min=273.84µs med=17.93ms  p(90)=276.49ms p(95)=1.7s     max=17.82s  
     http_req_failed................: 0.00%   0 out of 33889
     ✓ { name:billing/summary }.....: 0.00%   0 out of 5648
     ✓ { name:event/getall }........: 0.00%   0 out of 5648
     ✓ { name:pipeline/catalog }....: 0.00%   0 out of 5648
     ✓ { name:station/org }.........: 0.00%   0 out of 5648
     ✓ { name:user/me }.............: 0.00%   0 out of 5648
     ✓ { name:web/index }...........: 0.00%   0 out of 5648
     ✓ { test:PT-01 }...............: 0.00%   0 out of 1620
     ✓ { test:PT-02 }...............: 0.00%   0 out of 32268
     http_req_receiving.............: avg=90.61µs  min=20.43µs  med=77.01µs  p(90)=134.5µs  p(95)=159.16µs max=10.92ms 
     http_req_sending...............: avg=19.93µs  min=5.64µs   med=16.05µs  p(90)=30.03µs  p(95)=34.41µs  max=4.06ms  
     http_req_tls_handshaking.......: avg=0s       min=0s       med=0s       p(90)=0s       p(95)=0s       max=0s      
     http_req_waiting...............: avg=213.94ms min=210.28µs med=17.81ms  p(90)=248.09ms p(95)=1.59s    max=17.82s  
     http_reqs......................: 33889   91.30808/s
     ✓ { test:PT-01 }...............: 1620    4.364811/s
     ✓ { test:PT-02 }...............: 32268   86.940574/s
     iteration_duration.............: avg=2.19s    min=1.06s    med=1.35s    p(90)=4.05s    p(95)=4.53s    max=18.82s  
     iterations.....................: 5648    15.217564/s
     vus............................: 1       min=0              max=50
     vus_max........................: 50      min=50             max=50

time="2026-12-11T16:59:48Z" level=error msg="thresholds on metrics 'http_req_duration{name:station/org}, http_req_duration{test:PT-02}' have been crossed"
FAILED: PT-01/PT-02 (k6 run or threshold)

### Sampel: setelah PT-02 (16:59:49Z)
p-pick consumer lag total: 0 over 4 partitions
loadavg: 6.11 5.89 4.61 4/4145 63973
k8s_calico-node_calico-node-qgs22_kube-system_e4e9e5fa-7349-48c1-9f63-d3ef0029c3e2_34 cpu=2.27% mem=86.05MiB / 476.8MiB
k8s_kube-proxy_kube-proxy-kwqpx_kube-system_9ff69d50-18a2-42bd-8318-a76a77c81748_27 cpu=0.00% mem=17.46MiB / 125.7GiB
k8s_nginx-proxy_nginx-proxy-riset-01_kube-system_af7d95c8abacb332896a6ef113d30d0d_32 cpu=0.07% mem=17.7MiB / 125.7GiB
k8s_node-cache_nodelocaldns-qg5s2_kube-system_e1118f77-f53d-4091-9dbe-d3cf2d4ffa53_6 cpu=0.30% mem=8.23MiB / 170MiB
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
k8s_worker_nfd-worker-pwspc_node-feature-discovery_19b289cc-170d-4299-8065-6a9437b2452f_137 cpu=9.31% mem=5.27MiB / 125.7GiB
seisra-api-1 cpu=17.10% mem=1.528GiB / 125.7GiB
seisra-archiver-1 cpu=0.01% mem=8.145MiB / 125.7GiB
seisra-archiver-2 cpu=0.01% mem=7.602MiB / 125.7GiB
seisra-archiver-3 cpu=0.01% mem=7.875MiB / 125.7GiB
seisra-association-1 cpu=0.64% mem=83.18MiB / 125.7GiB
seisra-cloudflared cpu=0.26% mem=18.6MiB / 125.7GiB
seisra-fdsn-1 cpu=1.55% mem=132.1MiB / 125.7GiB
seisra-fdsn-api-1 cpu=0.21% mem=47.6MiB / 125.7GiB
seisra-flusher-1 cpu=1.04% mem=69.61MiB / 125.7GiB
seisra-jobs-1 cpu=0.10% mem=36.38MiB / 125.7GiB
seisra-kafka-1 cpu=1.90% mem=743.7MiB / 125.7GiB
seisra-locmag-1 cpu=0.63% mem=312.9MiB / 125.7GiB
seisra-mongodb-1 cpu=0.72% mem=139.5MiB / 125.7GiB
seisra-phase-arrival-1 cpu=0.71% mem=92.38MiB / 125.7GiB
seisra-p-pick-1 cpu=0.33% mem=965.1MiB / 2GiB
seisra-p-pick-2 cpu=0.36% mem=946.2MiB / 2GiB
seisra-p-pick-3 cpu=0.31% mem=931.6MiB / 2GiB
seisra-p-pick-4 cpu=0.33% mem=960.2MiB / 2GiB
seisra-p-pick-consumer-1 cpu=0.89% mem=34.04MiB / 125.7GiB
seisra-p-pick-consumer-2 cpu=0.46% mem=27.99MiB / 125.7GiB
seisra-p-pick-consumer-3 cpu=0.47% mem=28.19MiB / 125.7GiB
seisra-p-pick-consumer-4 cpu=0.44% mem=30.94MiB / 125.7GiB
seisra-p-pick-lb-1 cpu=0.00% mem=2.484MiB / 125.7GiB
seisra-public-api-1 cpu=0.30% mem=80.8MiB / 125.7GiB
seisra-record-stream-1 cpu=0.21% mem=81.8MiB / 125.7GiB
seisra-redis-1 cpu=0.18% mem=222.1MiB / 125.7GiB
seisra-redis-ai-1 cpu=0.20% mem=10.12MiB / 125.7GiB
seisra-runner-1 cpu=0.44% mem=118.8MiB / 125.7GiB
seisra-seedlink-1 cpu=0.01% mem=5.824MiB / 125.7GiB
seisra-seedlink-2 cpu=0.01% mem=5.723MiB / 125.7GiB
seisra-web-1 cpu=0.00% mem=14.86MiB / 125.7GiB
seisra-ws-general-1 cpu=5.80% mem=840.4MiB / 125.7GiB
seisra-ws-waveform-1 cpu=11.65% mem=4.516GiB / 125.7GiB

## PT-03 WebSocket 100 clients (k6)

     ✗ first message status connected
      ↳  23% — ✓ 23 / ✗ 77

     checks.........................: 23.00% 23 out of 100
     data_received..................: 77 kB  1.3 kB/s
     data_sent......................: 48 kB  782 B/s
     http_req_blocked...............: avg=299.15µs min=299.15µs med=299.15µs p(90)=299.15µs p(95)=299.15µs max=299.15µs
     http_req_connecting............: avg=198.04µs min=198.04µs med=198.04µs p(90)=198.04µs p(95)=198.04µs max=198.04µs
     http_req_duration..............: avg=24.87ms  min=24.87ms  med=24.87ms  p(90)=24.87ms  p(95)=24.87ms  max=24.87ms 
       { expected_response:true }...: avg=24.87ms  min=24.87ms  med=24.87ms  p(90)=24.87ms  p(95)=24.87ms  max=24.87ms 
     http_req_failed................: 0.00%  0 out of 1
     http_req_receiving.............: avg=150.35µs min=150.35µs med=150.35µs p(90)=150.35µs p(95)=150.35µs max=150.35µs
     http_req_sending...............: avg=92.3µs   min=92.3µs   med=92.3µs   p(90)=92.3µs   p(95)=92.3µs   max=92.3µs  
     http_req_tls_handshaking.......: avg=0s       min=0s       med=0s       p(90)=0s       p(95)=0s       max=0s      
     http_req_waiting...............: avg=24.62ms  min=24.62ms  med=24.62ms  p(90)=24.62ms  p(95)=24.62ms  max=24.62ms 
     http_reqs......................: 1      0.016462/s
     iteration_duration.............: avg=25.14s   min=800.57ms med=30.93s   p(90)=1m0s     p(95)=1m0s     max=1m0s    
     iterations.....................: 100    1.646233/s
     vus............................: 23     min=23        max=89 
     vus_max........................: 100    min=100       max=100
     ws_closes......................: 100    1.646233/s
     ✗ { code:4401 }................: 77     1.2676/s
   ✗ ws_connected...................: 23.00% 23 out of 100
   ✓ ws_connecting..................: avg=496.01ms min=17.16ms  med=667.79ms p(90)=803.66ms p(95)=835.19ms max=858.61ms
     ws_msgs_received...............: 23     0.378634/s
     ws_session_duration............: avg=25.14s   min=800.21ms med=30.93s   p(90)=1m0s     p(95)=1m0s     max=1m0s    
     ws_sessions....................: 100    1.646233/s

time="2026-12-11T17:00:56Z" level=error msg="thresholds on metrics 'ws_closes{code:4401}, ws_connected' have been crossed"
FAILED: PT-03 (k6 run or threshold)

## PT-04/PT-05 Pipeline latency and Workbench duration
Live results since 2026-12-10 17:00 UTC (24 h)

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

### Sampel: akhir (17:00:58Z)
p-pick consumer lag total: 0 over 4 partitions
loadavg: 5.76 6.15 4.81 1/4453 69783
k8s_calico-node_calico-node-qgs22_kube-system_e4e9e5fa-7349-48c1-9f63-d3ef0029c3e2_34 cpu=15.19% mem=86.05MiB / 476.8MiB
k8s_kube-proxy_kube-proxy-kwqpx_kube-system_9ff69d50-18a2-42bd-8318-a76a77c81748_27 cpu=18.07% mem=18.59MiB / 125.7GiB
k8s_nginx-proxy_nginx-proxy-riset-01_kube-system_af7d95c8abacb332896a6ef113d30d0d_32 cpu=0.09% mem=17.7MiB / 125.7GiB
k8s_node-cache_nodelocaldns-qg5s2_kube-system_e1118f77-f53d-4091-9dbe-d3cf2d4ffa53_6 cpu=0.17% mem=8.223MiB / 170MiB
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
k8s_worker_nfd-worker-pwspc_node-feature-discovery_19b289cc-170d-4299-8065-6a9437b2452f_137 cpu=0.00% mem=5.27MiB / 125.7GiB
seisra-api-1 cpu=4.87% mem=1.524GiB / 125.7GiB
seisra-archiver-1 cpu=0.01% mem=8.145MiB / 125.7GiB
seisra-archiver-2 cpu=0.00% mem=7.602MiB / 125.7GiB
seisra-archiver-3 cpu=0.01% mem=7.875MiB / 125.7GiB
seisra-association-1 cpu=0.74% mem=83.18MiB / 125.7GiB
seisra-cloudflared cpu=0.29% mem=18.32MiB / 125.7GiB
seisra-fdsn-1 cpu=1.34% mem=132.2MiB / 125.7GiB
seisra-fdsn-api-1 cpu=0.18% mem=47.6MiB / 125.7GiB
seisra-flusher-1 cpu=0.79% mem=69.61MiB / 125.7GiB
seisra-jobs-1 cpu=0.04% mem=36.38MiB / 125.7GiB
seisra-kafka-1 cpu=259.87% mem=826.9MiB / 125.7GiB
seisra-locmag-1 cpu=0.64% mem=312.9MiB / 125.7GiB
seisra-mongodb-1 cpu=0.69% mem=127.3MiB / 125.7GiB
seisra-phase-arrival-1 cpu=0.62% mem=92.39MiB / 125.7GiB
seisra-p-pick-1 cpu=0.24% mem=965.1MiB / 2GiB
seisra-p-pick-2 cpu=0.33% mem=946.2MiB / 2GiB
seisra-p-pick-3 cpu=0.28% mem=931.6MiB / 2GiB
seisra-p-pick-4 cpu=0.26% mem=960.2MiB / 2GiB
seisra-p-pick-consumer-1 cpu=0.41% mem=34.04MiB / 125.7GiB
seisra-p-pick-consumer-2 cpu=0.68% mem=27.99MiB / 125.7GiB
seisra-p-pick-consumer-3 cpu=0.40% mem=28.19MiB / 125.7GiB
seisra-p-pick-consumer-4 cpu=4.44% mem=30.94MiB / 125.7GiB
seisra-p-pick-lb-1 cpu=0.00% mem=2.484MiB / 125.7GiB
seisra-public-api-1 cpu=0.25% mem=80.86MiB / 125.7GiB
seisra-record-stream-1 cpu=0.20% mem=81.8MiB / 125.7GiB
seisra-redis-1 cpu=0.17% mem=222.1MiB / 125.7GiB
seisra-redis-ai-1 cpu=0.16% mem=10.12MiB / 125.7GiB
seisra-runner-1 cpu=0.35% mem=118.8MiB / 125.7GiB
seisra-seedlink-1 cpu=0.01% mem=5.824MiB / 125.7GiB
seisra-seedlink-2 cpu=0.01% mem=5.723MiB / 125.7GiB
seisra-web-1 cpu=0.00% mem=13.94MiB / 125.7GiB
seisra-ws-general-1 cpu=7.12% mem=1.425GiB / 125.7GiB
seisra-ws-waveform-1 cpu=9.77% mem=4.516GiB / 125.7GiB

## Ringkasan
| Endpoint | avg ms | p90 ms | p95 ms | maks ms | gagal |
|---|---|---|---|---|---|
| billing/summary | 26 | 49 | 65 | 255 | 0.00% |
| event/getall | 18 | 32 | 43 | 170 | 0.00% |
| pipeline/catalog | 20 | 37 | 48 | 249 | 0.00% |
| station/org | 1190 | 3058 | 3534 | 17821 | 0.00% |
| user/me | 29 | 54 | 72 | 260 | 0.00% |
| web/index | 1 | 1 | 2 | 12 | 0.00% |
| semua (PT-02) | 223 | 276 | 1703 | 17821 | 0.00% |

vus_max API: 50
WebSocket terhubung: 23 dari 100 (rate 0.23), ws_connecting p95: 835 ms, ditutup 4401: 77
