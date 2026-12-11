# Seisra performance run 2026-12-11T15:56:54Z

## Host
CPU cores: 16
Mem:           125Gi        14Gi       101Gi       9,0Mi       9,6Gi       109Gi
      1 api Up 26 minutes (healthy)
      3 archiver Up 6 hours
      1 association Up 6 hours
      1 fdsn-api Up 6 hours
      1 fdsn Up 6 hours
      1 flusher Up 6 hours
      1 jobs Up 6 hours (healthy)
      1 kafka Up 8 hours (healthy)
      1 locmag Up 6 hours
      1 mongodb Up 8 hours (healthy)
      1 phase-arrival Up 7 minutes
      4 p-pick-consumer Up 6 hours
      1 p-pick-lb Up 6 hours
      4 p-pick Up 6 hours
      1 public-api Up 6 hours
      1 record-stream Up 6 hours
      1 redis-ai Up 8 hours (healthy)
      1 redis Up 8 hours (healthy)
      1 runner Up 6 hours
      2 seedlink Up 6 hours
      1 web Up 6 hours
      1 ws-general Up 6 hours
      1 ws-waveform Up 6 hours

## PT-06 Ingest backlog and resources

### Sampel: sebelum uji (15:56:54Z)
p-pick consumer lag total: 0 over 4 partitions
loadavg: 1.41 2.12 2.00 1/4219 3945068
k8s_calico-node_calico-node-qgs22_kube-system_e4e9e5fa-7349-48c1-9f63-d3ef0029c3e2_34 cpu=2.03% mem=85.89MiB / 476.8MiB
k8s_kube-proxy_kube-proxy-kwqpx_kube-system_9ff69d50-18a2-42bd-8318-a76a77c81748_27 cpu=0.00% mem=18MiB / 125.7GiB
k8s_nginx-proxy_nginx-proxy-riset-01_kube-system_af7d95c8abacb332896a6ef113d30d0d_32 cpu=0.00% mem=17.7MiB / 125.7GiB
k8s_node-cache_nodelocaldns-qg5s2_kube-system_e1118f77-f53d-4091-9dbe-d3cf2d4ffa53_6 cpu=0.14% mem=8.227MiB / 170MiB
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
seisra-api-1 cpu=6.03% mem=1.33GiB / 125.7GiB
seisra-archiver-1 cpu=0.00% mem=8.145MiB / 125.7GiB
seisra-archiver-2 cpu=0.01% mem=7.602MiB / 125.7GiB
seisra-archiver-3 cpu=0.01% mem=7.875MiB / 125.7GiB
seisra-association-1 cpu=0.56% mem=83.12MiB / 125.7GiB
seisra-fdsn-1 cpu=1.63% mem=126.4MiB / 125.7GiB
seisra-fdsn-api-1 cpu=0.19% mem=47.6MiB / 125.7GiB
seisra-flusher-1 cpu=0.99% mem=69.61MiB / 125.7GiB
seisra-jobs-1 cpu=0.05% mem=36.31MiB / 125.7GiB
seisra-kafka-1 cpu=81.42% mem=779.6MiB / 125.7GiB
seisra-locmag-1 cpu=0.79% mem=312.9MiB / 125.7GiB
seisra-mongodb-1 cpu=0.85% mem=237.2MiB / 125.7GiB
seisra-phase-arrival-1 cpu=9.38% mem=92.31MiB / 125.7GiB
seisra-p-pick-1 cpu=0.32% mem=965.1MiB / 2GiB
seisra-p-pick-2 cpu=0.44% mem=946.2MiB / 2GiB
seisra-p-pick-3 cpu=0.29% mem=931.6MiB / 2GiB
seisra-p-pick-4 cpu=0.31% mem=960.2MiB / 2GiB
seisra-p-pick-consumer-1 cpu=0.38% mem=34.01MiB / 125.7GiB
seisra-p-pick-consumer-2 cpu=0.41% mem=27.95MiB / 125.7GiB
seisra-p-pick-consumer-3 cpu=0.60% mem=28.16MiB / 125.7GiB
seisra-p-pick-consumer-4 cpu=0.66% mem=30.91MiB / 125.7GiB
seisra-p-pick-lb-1 cpu=0.00% mem=2.484MiB / 125.7GiB
seisra-public-api-1 cpu=0.37% mem=79.47MiB / 125.7GiB
seisra-record-stream-1 cpu=0.21% mem=81.8MiB / 125.7GiB
seisra-redis-1 cpu=0.17% mem=221.6MiB / 125.7GiB
seisra-redis-ai-1 cpu=0.27% mem=24.05MiB / 125.7GiB
seisra-runner-1 cpu=0.44% mem=118.7MiB / 125.7GiB
seisra-seedlink-1 cpu=0.01% mem=5.824MiB / 125.7GiB
seisra-seedlink-2 cpu=0.01% mem=5.723MiB / 125.7GiB
seisra-web-1 cpu=0.00% mem=13.73MiB / 125.7GiB
seisra-ws-general-1 cpu=6.72% mem=1.404GiB / 125.7GiB
seisra-ws-waveform-1 cpu=10.62% mem=4.487GiB / 125.7GiB

## PT-01/PT-02 API read (k6)

     ✓ web 200
     ✓ api status true

     checks.........................: 100.00% 33480 out of 33480
     data_received..................: 101 MB  272 kB/s
     data_sent......................: 11 MB   31 kB/s
     http_req_blocked...............: avg=20.27µs  min=1.45µs   med=6.68µs   p(90)=38.88µs  p(95)=84µs     max=9.33ms
     http_req_connecting............: avg=2.86µs   min=0s       med=0s       p(90)=0s       p(95)=0s       max=8.34ms
     http_req_duration..............: avg=392.68ms min=293.45µs med=21.24ms  p(90)=1.07s    p(95)=3.24s    max=12.96s
       { expected_response:true }...: avg=392.68ms min=293.45µs med=21.24ms  p(90)=1.07s    p(95)=3.24s    max=12.96s
     ✗ { name:billing/summary }.....: avg=276.51ms min=7.19ms   med=23.71ms  p(90)=134.41ms p(95)=2.93s    max=5.56s 
     ✗ { name:event/getall }........: avg=293.22ms min=4.99ms   med=16.12ms  p(90)=105.1ms  p(95)=3.2s     max=5.88s 
     ✗ { name:pipeline/catalog }....: avg=263.15ms min=5.99ms   med=18.36ms  p(90)=103.76ms p(95)=2.86s    max=5.52s 
     ✗ { name:station/org }.........: avg=1.21s    min=65.8ms   med=362.73ms p(90)=3.56s    p(95)=4.16s    max=12.96s
     ✗ { name:user/me }.............: avg=311.17ms min=8.52ms   med=26.42ms  p(90)=152.54ms p(95)=3.26s    max=5.96s 
     ✓ { name:web/index }...........: avg=837.77µs min=293.45µs med=732.41µs p(90)=1.29ms   p(95)=1.59ms   max=8.53ms
     ✗ { test:PT-02 }...............: avg=410.9ms  min=293.45µs med=21.39ms  p(90)=1.37s    p(95)=3.28s    max=12.96s
     http_req_failed................: 0.00%   0 out of 33481
     ✓ { name:billing/summary }.....: 0.00%   0 out of 5580
     ✓ { name:event/getall }........: 0.00%   0 out of 5580
     ✓ { name:pipeline/catalog }....: 0.00%   0 out of 5580
     ✓ { name:station/org }.........: 0.00%   0 out of 5580
     ✓ { name:user/me }.............: 0.00%   0 out of 5580
     ✓ { name:web/index }...........: 0.00%   0 out of 5580
     ✓ { test:PT-02 }...............: 0.00%   0 out of 31860
     http_req_receiving.............: avg=87.94µs  min=21.21µs  med=75.46µs  p(90)=132.16µs p(95)=156.45µs max=3.26ms
     http_req_sending...............: avg=19.97µs  min=5.38µs   med=15.93µs  p(90)=30.56µs  p(95)=35.31µs  max=3.93ms
     http_req_tls_handshaking.......: avg=0s       min=0s       med=0s       p(90)=0s       p(95)=0s       max=0s    
     http_req_waiting...............: avg=392.58ms min=227.64µs med=21.13ms  p(90)=1.07s    p(95)=3.24s    max=12.96s
     http_reqs......................: 33481   90.313826/s
     iteration_duration.............: avg=2.21s    min=1.06s    med=1.36s    p(90)=4.59s    p(95)=5.2s     max=13.97s
     iterations.....................: 5580    15.051855/s
     vus............................: 1       min=0              max=50
     vus_max........................: 50      min=50             max=50

time="2026-12-11T16:03:11Z" level=error msg="thresholds on metrics 'http_req_duration{name:billing/summary}, http_req_duration{name:event/getall}, http_req_duration{name:pipeline/catalog}, http_req_duration{name:station/org}, http_req_duration{name:user/me}, http_req_duration{test:PT-02}' have been crossed"
FAILED: PT-01/PT-02 (k6 run or threshold)

### Sampel: setelah PT-02 (16:03:12Z)
p-pick consumer lag total: 0 over 4 partitions
loadavg: 4.68 4.52 3.12 1/4362 3977678
k8s_calico-node_calico-node-qgs22_kube-system_e4e9e5fa-7349-48c1-9f63-d3ef0029c3e2_34 cpu=2.84% mem=85.9MiB / 476.8MiB
k8s_kube-proxy_kube-proxy-kwqpx_kube-system_9ff69d50-18a2-42bd-8318-a76a77c81748_27 cpu=27.13% mem=17.43MiB / 125.7GiB
k8s_nginx-proxy_nginx-proxy-riset-01_kube-system_af7d95c8abacb332896a6ef113d30d0d_32 cpu=0.04% mem=17.7MiB / 125.7GiB
k8s_node-cache_nodelocaldns-qg5s2_kube-system_e1118f77-f53d-4091-9dbe-d3cf2d4ffa53_6 cpu=0.26% mem=8.227MiB / 170MiB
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
seisra-api-1 cpu=5.88% mem=1.583GiB / 125.7GiB
seisra-archiver-1 cpu=0.01% mem=8.145MiB / 125.7GiB
seisra-archiver-2 cpu=0.01% mem=7.602MiB / 125.7GiB
seisra-archiver-3 cpu=0.01% mem=7.875MiB / 125.7GiB
seisra-association-1 cpu=1.02% mem=83.16MiB / 125.7GiB
seisra-cloudflared cpu=0.26% mem=19.77MiB / 125.7GiB
seisra-fdsn-1 cpu=1.60% mem=127.1MiB / 125.7GiB
seisra-fdsn-api-1 cpu=0.20% mem=47.6MiB / 125.7GiB
seisra-flusher-1 cpu=1.00% mem=69.61MiB / 125.7GiB
seisra-jobs-1 cpu=0.05% mem=36.36MiB / 125.7GiB
seisra-kafka-1 cpu=19.89% mem=745.7MiB / 125.7GiB
seisra-locmag-1 cpu=0.80% mem=312.9MiB / 125.7GiB
seisra-mongodb-1 cpu=0.79% mem=141.2MiB / 125.7GiB
seisra-phase-arrival-1 cpu=0.83% mem=92.36MiB / 125.7GiB
seisra-p-pick-1 cpu=0.31% mem=965.1MiB / 2GiB
seisra-p-pick-2 cpu=0.32% mem=946.2MiB / 2GiB
seisra-p-pick-3 cpu=0.36% mem=931.6MiB / 2GiB
seisra-p-pick-4 cpu=0.36% mem=960.2MiB / 2GiB
seisra-p-pick-consumer-1 cpu=4.81% mem=34.04MiB / 125.7GiB
seisra-p-pick-consumer-2 cpu=0.88% mem=27.99MiB / 125.7GiB
seisra-p-pick-consumer-3 cpu=0.63% mem=28.19MiB / 125.7GiB
seisra-p-pick-consumer-4 cpu=0.57% mem=30.94MiB / 125.7GiB
seisra-p-pick-lb-1 cpu=0.00% mem=2.484MiB / 125.7GiB
seisra-public-api-1 cpu=0.29% mem=79.65MiB / 125.7GiB
seisra-record-stream-1 cpu=0.23% mem=81.8MiB / 125.7GiB
seisra-redis-1 cpu=0.17% mem=222MiB / 125.7GiB
seisra-redis-ai-1 cpu=0.28% mem=19.38MiB / 125.7GiB
seisra-runner-1 cpu=0.31% mem=118.8MiB / 125.7GiB
seisra-seedlink-1 cpu=0.01% mem=5.824MiB / 125.7GiB
seisra-seedlink-2 cpu=0.01% mem=5.723MiB / 125.7GiB
seisra-web-1 cpu=0.00% mem=14.67MiB / 125.7GiB
seisra-ws-general-1 cpu=6.87% mem=1.404GiB / 125.7GiB
seisra-ws-waveform-1 cpu=11.43% mem=4.487GiB / 125.7GiB

## PT-03 WebSocket 100 clients (k6)

     ✗ first message status connected
      ↳  51% — ✓ 51 / ✗ 49

     checks.........................: 51.00% 51 out of 100
     data_received..................: 78 kB  1.3 kB/s
     data_sent......................: 48 kB  798 B/s
     http_req_blocked...............: avg=369.74µs min=369.74µs med=369.74µs p(90)=369.74µs p(95)=369.74µs max=369.74µs
     http_req_connecting............: avg=235.54µs min=235.54µs med=235.54µs p(90)=235.54µs p(95)=235.54µs max=235.54µs
     http_req_duration..............: avg=28.77ms  min=28.77ms  med=28.77ms  p(90)=28.77ms  p(95)=28.77ms  max=28.77ms 
       { expected_response:true }...: avg=28.77ms  min=28.77ms  med=28.77ms  p(90)=28.77ms  p(95)=28.77ms  max=28.77ms 
     http_req_failed................: 0.00%  0 out of 1
     http_req_receiving.............: avg=207.23µs min=207.23µs med=207.23µs p(90)=207.23µs p(95)=207.23µs max=207.23µs
     http_req_sending...............: avg=100.47µs min=100.47µs med=100.47µs p(90)=100.47µs p(95)=100.47µs max=100.47µs
     http_req_tls_handshaking.......: avg=0s       min=0s       med=0s       p(90)=0s       p(95)=0s       max=0s      
     http_req_waiting...............: avg=28.47ms  min=28.47ms  med=28.47ms  p(90)=28.47ms  p(95)=28.47ms  max=28.47ms 
     http_reqs......................: 1      0.016648/s
     iteration_duration.............: avg=30.88s   min=103.57ms med=1m0s     p(90)=1m0s     p(95)=1m0s     max=1m0s    
     iterations.....................: 100    1.664755/s
     vus............................: 51     min=51        max=59 
     vus_max........................: 100    min=100       max=100
     ws_closes......................: 100    1.664755/s
     ✗ { code:4401 }................: 49     0.81573/s
   ✗ ws_connected...................: 51.00% 51 out of 100
   ✓ ws_connecting..................: avg=133.54ms min=3.34ms   med=13.66ms  p(90)=504.78ms p(95)=722.15ms max=1.06s   
     ws_msgs_received...............: 51     0.849025/s
     ws_session_duration............: avg=30.88s   min=103.22ms med=1m0s     p(90)=1m0s     p(95)=1m0s     max=1m0s    
     ws_sessions....................: 100    1.664755/s

time="2026-12-11T16:04:18Z" level=error msg="thresholds on metrics 'ws_closes{code:4401}, ws_connected' have been crossed"
FAILED: PT-03 (k6 run or threshold)

## PT-04/PT-05 Pipeline latency and Workbench duration
Live results since 2026-12-10 16:04 UTC (24 h)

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

### Sampel: akhir (16:04:32Z)
p-pick consumer lag total: 0 over 4 partitions
loadavg: 2.12 3.70 2.94 1/3958 3983886
k8s_calico-node_calico-node-qgs22_kube-system_e4e9e5fa-7349-48c1-9f63-d3ef0029c3e2_34 cpu=2.13% mem=85.9MiB / 476.8MiB
k8s_kube-proxy_kube-proxy-kwqpx_kube-system_9ff69d50-18a2-42bd-8318-a76a77c81748_27 cpu=0.00% mem=17.67MiB / 125.7GiB
k8s_nginx-proxy_nginx-proxy-riset-01_kube-system_af7d95c8abacb332896a6ef113d30d0d_32 cpu=0.00% mem=17.7MiB / 125.7GiB
k8s_node-cache_nodelocaldns-qg5s2_kube-system_e1118f77-f53d-4091-9dbe-d3cf2d4ffa53_6 cpu=0.41% mem=8.223MiB / 170MiB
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
seisra-api-1 cpu=5.55% mem=1.578GiB / 125.7GiB
seisra-archiver-1 cpu=0.01% mem=8.145MiB / 125.7GiB
seisra-archiver-2 cpu=0.01% mem=7.602MiB / 125.7GiB
seisra-archiver-3 cpu=0.01% mem=7.875MiB / 125.7GiB
seisra-association-1 cpu=0.92% mem=83.17MiB / 125.7GiB
seisra-cloudflared cpu=0.25% mem=19.92MiB / 125.7GiB
seisra-fdsn-1 cpu=1.64% mem=127.3MiB / 125.7GiB
seisra-fdsn-api-1 cpu=0.19% mem=47.6MiB / 125.7GiB
seisra-flusher-1 cpu=1.06% mem=69.61MiB / 125.7GiB
seisra-jobs-1 cpu=0.04% mem=36.37MiB / 125.7GiB
seisra-kafka-1 cpu=1.81% mem=743.3MiB / 125.7GiB
seisra-locmag-1 cpu=0.83% mem=312.9MiB / 125.7GiB
seisra-mongodb-1 cpu=1.37% mem=83.23MiB / 125.7GiB
seisra-phase-arrival-1 cpu=0.77% mem=92.36MiB / 125.7GiB
seisra-p-pick-1 cpu=0.32% mem=965.1MiB / 2GiB
seisra-p-pick-2 cpu=0.30% mem=946.2MiB / 2GiB
seisra-p-pick-3 cpu=0.31% mem=931.6MiB / 2GiB
seisra-p-pick-4 cpu=0.31% mem=960.2MiB / 2GiB
seisra-p-pick-consumer-1 cpu=0.55% mem=34.04MiB / 125.7GiB
seisra-p-pick-consumer-2 cpu=0.65% mem=27.99MiB / 125.7GiB
seisra-p-pick-consumer-3 cpu=0.57% mem=28.18MiB / 125.7GiB
seisra-p-pick-consumer-4 cpu=1.14% mem=30.94MiB / 125.7GiB
seisra-p-pick-lb-1 cpu=0.00% mem=2.484MiB / 125.7GiB
seisra-public-api-1 cpu=0.27% mem=79.66MiB / 125.7GiB
seisra-record-stream-1 cpu=0.22% mem=81.8MiB / 125.7GiB
seisra-redis-1 cpu=5.11% mem=222MiB / 125.7GiB
seisra-redis-ai-1 cpu=5.56% mem=16.55MiB / 125.7GiB
seisra-runner-1 cpu=0.40% mem=118.8MiB / 125.7GiB
seisra-seedlink-1 cpu=0.01% mem=5.824MiB / 125.7GiB
seisra-seedlink-2 cpu=0.01% mem=5.723MiB / 125.7GiB
seisra-web-1 cpu=0.00% mem=13.8MiB / 125.7GiB
seisra-ws-general-1 cpu=6.79% mem=1.407GiB / 125.7GiB
seisra-ws-waveform-1 cpu=11.64% mem=4.487GiB / 125.7GiB

## Ringkasan
| Endpoint | avg ms | p90 ms | p95 ms | maks ms | gagal |
|---|---|---|---|---|---|
| billing/summary | 277 | 134 | 2939 | 5564 | 0.00% |
| event/getall | 293 | 105 | 3204 | 5884 | 0.00% |
| pipeline/catalog | 263 | 104 | 2868 | 5522 | 0.00% |
| station/org | 1211 | 3568 | 4165 | 12970 | 0.00% |
| user/me | 311 | 153 | 3269 | 5965 | 0.00% |
| web/index | 1 | 1 | 2 | 9 | 0.00% |
| semua (PT-02) | 411 | 1373 | 3288 | 12970 | 0.00% |

vus_max API: 50
WebSocket terhubung: 51 dari 100 (rate 0.51), ws_connecting p95: 722 ms, ditutup 4401: 49
