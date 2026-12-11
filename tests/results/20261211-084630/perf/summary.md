# Seisra performance run 2026-12-11T08:46:47Z

## Host
CPU cores: 16
Mem:           125Gi        10Gi       108Gi       9,0Mi       7,5Gi       114Gi
      1 api Up 43 minutes (healthy)
      3 archiver Up About an hour
      1 association Up About an hour
      1 fdsn-api Up About an hour
      1 fdsn Up About an hour
      1 flusher Up About an hour
      1 jobs Up 43 minutes (healthy)
      1 kafka Up About an hour (healthy)
      1 locmag Up About an hour
      1 mongodb Up About an hour (healthy)
      1 phase-arrival Up About a minute
      4 p-pick-consumer Up About an hour
      1 p-pick-lb Up About an hour
      2 p-pick Up About an hour
      1 public-api Up About an hour
      1 record-stream Up About an hour
      1 redis-ai Up About an hour (healthy)
      1 redis Up About an hour (healthy)
      1 runner Up 43 minutes
      2 seedlink Up About an hour
      1 web Up 43 minutes
      1 ws-general Up 43 minutes
      1 ws-waveform Up 43 minutes

## PT-06 Ingest backlog and resources

### Sampel: sebelum uji (08:46:47Z)
p-pick consumer lag total: 11555 over 4 partitions
loadavg: 3.68 3.75 4.04 4/4214 2024720
k8s_calico-node_calico-node-qgs22_kube-system_e4e9e5fa-7349-48c1-9f63-d3ef0029c3e2_34 cpu=24.00% mem=85.41MiB / 476.8MiB
k8s_kube-proxy_kube-proxy-kwqpx_kube-system_9ff69d50-18a2-42bd-8318-a76a77c81748_27 cpu=0.01% mem=17.61MiB / 125.7GiB
k8s_nginx-proxy_nginx-proxy-riset-01_kube-system_af7d95c8abacb332896a6ef113d30d0d_32 cpu=0.00% mem=17.69MiB / 125.7GiB
k8s_node-cache_nodelocaldns-qg5s2_kube-system_e1118f77-f53d-4091-9dbe-d3cf2d4ffa53_6 cpu=0.29% mem=8.188MiB / 170MiB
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
k8s_worker_nfd-worker-pwspc_node-feature-discovery_19b289cc-170d-4299-8065-6a9437b2452f_137 cpu=0.00% mem=5.203MiB / 125.7GiB
seisra-api-1 cpu=2.27% mem=373.3MiB / 125.7GiB
seisra-archiver-1 cpu=0.01% mem=24.67MiB / 125.7GiB
seisra-archiver-2 cpu=0.01% mem=13.18MiB / 125.7GiB
seisra-archiver-3 cpu=0.01% mem=18.27MiB / 125.7GiB
seisra-association-1 cpu=1.15% mem=145.7MiB / 125.7GiB
seisra-fdsn-1 cpu=1.31% mem=138.2MiB / 125.7GiB
seisra-fdsn-api-1 cpu=0.20% mem=69.35MiB / 125.7GiB
seisra-flusher-1 cpu=0.94% mem=89.25MiB / 125.7GiB
seisra-jobs-1 cpu=0.04% mem=36.25MiB / 125.7GiB
seisra-kafka-1 cpu=2.15% mem=701.9MiB / 125.7GiB
seisra-locmag-1 cpu=0.53% mem=580.5MiB / 125.7GiB
seisra-mongodb-1 cpu=1.81% mem=199.2MiB / 125.7GiB
seisra-phase-arrival-1 cpu=2.09% mem=92.32MiB / 125.7GiB
seisra-p-pick-1 cpu=100.82% mem=532.1MiB / 2GiB
seisra-p-pick-2 cpu=100.41% mem=571.5MiB / 2GiB
seisra-p-pick-consumer-1 cpu=1.30% mem=27.98MiB / 125.7GiB
seisra-p-pick-consumer-2 cpu=1.74% mem=31.18MiB / 125.7GiB
seisra-p-pick-consumer-3 cpu=1.55% mem=34.18MiB / 125.7GiB
seisra-p-pick-consumer-4 cpu=1.41% mem=30.11MiB / 125.7GiB
seisra-p-pick-lb-1 cpu=0.77% mem=9.699MiB / 125.7GiB
seisra-public-api-1 cpu=0.39% mem=125MiB / 125.7GiB
seisra-record-stream-1 cpu=0.20% mem=109.4MiB / 125.7GiB
seisra-redis-1 cpu=5.52% mem=141.1MiB / 125.7GiB
seisra-redis-ai-1 cpu=6.87% mem=36.79MiB / 125.7GiB
seisra-runner-1 cpu=0.12% mem=55MiB / 125.7GiB
seisra-seedlink-1 cpu=7.22% mem=196.4MiB / 125.7GiB
seisra-seedlink-2 cpu=4.80% mem=208.2MiB / 125.7GiB
seisra-web-1 cpu=0.00% mem=13.3MiB / 125.7GiB
seisra-ws-general-1 cpu=4.95% mem=839.7MiB / 125.7GiB
seisra-ws-waveform-1 cpu=9.31% mem=4.436GiB / 125.7GiB

## PT-01/PT-02 API read (k6)

     ✓ web 200
     ✓ api status true

     checks.........................: 100.00% 26862 out of 26862
     data_received..................: 81 MB   218 kB/s
     data_sent......................: 9.1 MB  25 kB/s
     http_req_blocked...............: avg=22.59µs  min=2.08µs   med=8.43µs   p(90)=46.64µs  p(95)=80.31µs  max=14ms   
     http_req_connecting............: avg=5.02µs   min=0s       med=0s       p(90)=0s       p(95)=0s       max=13.91ms
     http_req_duration..............: avg=1.42s    min=288.75µs med=1.17s    p(90)=3.35s    p(95)=4.01s    max=6.3s   
       { expected_response:true }...: avg=1.42s    min=288.75µs med=1.17s    p(90)=3.35s    p(95)=4.01s    max=6.3s   
     ✗ { name:billing/summary }.....: avg=1.7s     min=7.93ms   med=1.56s    p(90)=3.54s    p(95)=4.14s    max=6.12s  
     ✗ { name:event/getall }........: avg=1.69s    min=5.41ms   med=1.56s    p(90)=3.53s    p(95)=4.12s    max=6.14s  
     ✗ { name:pipeline/catalog }....: avg=1.71s    min=5.95ms   med=1.57s    p(90)=3.52s    p(95)=4.15s    max=6.26s  
     ✗ { name:station/org }.........: avg=1.75s    min=68.74ms  med=1.61s    p(90)=3.59s    p(95)=4.19s    max=6.3s   
     ✗ { name:user/me }.............: avg=1.7s     min=8.92ms   med=1.57s    p(90)=3.53s    p(95)=4.13s    max=6.14s  
     ✓ { name:web/index }...........: avg=664.29µs min=288.75µs med=608.17µs p(90)=931.64µs p(95)=1.08ms   max=9.28ms 
     ✗ { test:PT-02 }...............: avg=1.51s    min=288.75µs med=1.32s    p(90)=3.42s    p(95)=4.05s    max=6.3s   
     http_req_failed................: 0.00%   0 out of 26863
     ✓ { name:billing/summary }.....: 0.00%   0 out of 4477
     ✓ { name:event/getall }........: 0.00%   0 out of 4477
     ✓ { name:pipeline/catalog }....: 0.00%   0 out of 4477
     ✓ { name:station/org }.........: 0.00%   0 out of 4477
     ✓ { name:user/me }.............: 0.00%   0 out of 4477
     ✓ { name:web/index }...........: 0.00%   0 out of 4477
     ✓ { test:PT-02 }...............: 0.00%   0 out of 25284
     http_req_receiving.............: avg=102.4µs  min=19.92µs  med=98.79µs  p(90)=146.79µs p(95)=160.93µs max=2.13ms 
     http_req_sending...............: avg=22.45µs  min=6.29µs   med=20.32µs  p(90)=32.05µs  p(95)=36.62µs  max=7.64ms 
     http_req_tls_handshaking.......: avg=0s       min=0s       med=0s       p(90)=0s       p(95)=0s       max=0s     
     http_req_waiting...............: avg=1.42s    min=233.31µs med=1.17s    p(90)=3.35s    p(95)=4.01s    max=6.3s   
     http_reqs......................: 26863   72.424898/s
     iteration_duration.............: avg=2.76s    min=1.07s    med=2.63s    p(90)=4.6s     p(95)=5.21s    max=7.3s   
     iterations.....................: 4477    12.070367/s
     vus............................: 1       min=0              max=50
     vus_max........................: 50      min=50             max=50

time="2026-12-11T08:53:06Z" level=error msg="thresholds on metrics 'http_req_duration{name:billing/summary}, http_req_duration{name:event/getall}, http_req_duration{name:pipeline/catalog}, http_req_duration{name:station/org}, http_req_duration{name:user/me}, http_req_duration{test:PT-02}' have been crossed"
FAILED: PT-01/PT-02 (k6 run or threshold)

### Sampel: setelah PT-02 (08:53:06Z)
p-pick consumer lag total: 11819 over 4 partitions
loadavg: 5.08 4.66 4.35 3/4223 2051759
k8s_calico-node_calico-node-qgs22_kube-system_e4e9e5fa-7349-48c1-9f63-d3ef0029c3e2_34 cpu=2.82% mem=85.42MiB / 476.8MiB
k8s_kube-proxy_kube-proxy-kwqpx_kube-system_9ff69d50-18a2-42bd-8318-a76a77c81748_27 cpu=0.02% mem=18.04MiB / 125.7GiB
k8s_nginx-proxy_nginx-proxy-riset-01_kube-system_af7d95c8abacb332896a6ef113d30d0d_32 cpu=0.00% mem=17.69MiB / 125.7GiB
k8s_node-cache_nodelocaldns-qg5s2_kube-system_e1118f77-f53d-4091-9dbe-d3cf2d4ffa53_6 cpu=0.14% mem=8.188MiB / 170MiB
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
k8s_worker_nfd-worker-pwspc_node-feature-discovery_19b289cc-170d-4299-8065-6a9437b2452f_137 cpu=0.00% mem=5.207MiB / 125.7GiB
seisra-api-1 cpu=2.07% mem=396.5MiB / 125.7GiB
seisra-archiver-1 cpu=0.00% mem=24.67MiB / 125.7GiB
seisra-archiver-2 cpu=0.01% mem=13.18MiB / 125.7GiB
seisra-archiver-3 cpu=0.01% mem=18.27MiB / 125.7GiB
seisra-association-1 cpu=0.60% mem=145.7MiB / 125.7GiB
seisra-fdsn-1 cpu=1.53% mem=138.8MiB / 125.7GiB
seisra-fdsn-api-1 cpu=0.18% mem=69.35MiB / 125.7GiB
seisra-flusher-1 cpu=0.87% mem=89.98MiB / 125.7GiB
seisra-jobs-1 cpu=0.04% mem=36.25MiB / 125.7GiB
seisra-kafka-1 cpu=75.05% mem=738.2MiB / 125.7GiB
seisra-locmag-1 cpu=0.59% mem=580.5MiB / 125.7GiB
seisra-mongodb-1 cpu=1.84% mem=196.3MiB / 125.7GiB
seisra-phase-arrival-1 cpu=1.50% mem=92.34MiB / 125.7GiB
seisra-p-pick-1 cpu=99.35% mem=544.1MiB / 2GiB
seisra-p-pick-2 cpu=101.03% mem=588.6MiB / 2GiB
seisra-p-pick-consumer-1 cpu=1.03% mem=27.98MiB / 125.7GiB
seisra-p-pick-consumer-2 cpu=1.23% mem=31.16MiB / 125.7GiB
seisra-p-pick-consumer-3 cpu=1.24% mem=33.31MiB / 125.7GiB
seisra-p-pick-consumer-4 cpu=1.66% mem=34.03MiB / 125.7GiB
seisra-p-pick-lb-1 cpu=0.72% mem=9.715MiB / 125.7GiB
seisra-public-api-1 cpu=0.25% mem=125MiB / 125.7GiB
seisra-record-stream-1 cpu=0.23% mem=109.4MiB / 125.7GiB
seisra-redis-1 cpu=0.80% mem=146.9MiB / 125.7GiB
seisra-redis-ai-1 cpu=2.27% mem=36.39MiB / 125.7GiB
seisra-runner-1 cpu=0.04% mem=55MiB / 125.7GiB
seisra-seedlink-1 cpu=7.97% mem=196.7MiB / 125.7GiB
seisra-seedlink-2 cpu=10.38% mem=207.6MiB / 125.7GiB
seisra-web-1 cpu=0.00% mem=14.55MiB / 125.7GiB
seisra-ws-general-1 cpu=4.69% mem=839.8MiB / 125.7GiB
seisra-ws-waveform-1 cpu=9.73% mem=4.436GiB / 125.7GiB

## PT-03 WebSocket 100 clients (k6)

     ✓ first message status connected

     checks.........................: 100.00% 100 out of 100
     data_received..................: 80 kB   1.3 kB/s
     data_sent......................: 49 kB   790 B/s
     http_req_blocked...............: avg=697.31µs min=697.31µs med=697.31µs p(90)=697.31µs p(95)=697.31µs max=697.31µs
     http_req_connecting............: avg=556.42µs min=556.42µs med=556.42µs p(90)=556.42µs p(95)=556.42µs max=556.42µs
     http_req_duration..............: avg=24.36ms  min=24.36ms  med=24.36ms  p(90)=24.36ms  p(95)=24.36ms  max=24.36ms 
       { expected_response:true }...: avg=24.36ms  min=24.36ms  med=24.36ms  p(90)=24.36ms  p(95)=24.36ms  max=24.36ms 
     http_req_failed................: 0.00%   0 out of 1
     http_req_receiving.............: avg=242.52µs min=242.52µs med=242.52µs p(90)=242.52µs p(95)=242.52µs max=242.52µs
     http_req_sending...............: avg=86.58µs  min=86.58µs  med=86.58µs  p(90)=86.58µs  p(95)=86.58µs  max=86.58µs 
     http_req_tls_handshaking.......: avg=0s       min=0s       med=0s       p(90)=0s       p(95)=0s       max=0s      
     http_req_waiting...............: avg=24.03ms  min=24.03ms  med=24.03ms  p(90)=24.03ms  p(95)=24.03ms  max=24.03ms 
     http_reqs......................: 1       0.01608/s
     iteration_duration.............: avg=1m1s     min=1m0s     med=1m2s     p(90)=1m2s     p(95)=1m2s     max=1m2s    
     iterations.....................: 100     1.60797/s
     vus............................: 68      min=68         max=100
     vus_max........................: 100     min=100        max=100
     ws_closes......................: 100     1.60797/s
     ✓ { code:4401 }................: 0       0/s
   ✓ ws_connected...................: 100.00% 100 out of 100
   ✗ ws_connecting..................: avg=1.44s    min=19.14ms  med=2.09s    p(90)=2.13s    p(95)=2.14s    max=2.16s   
     ws_msgs_received...............: 100     1.60797/s
     ws_session_duration............: avg=1m1s     min=1m0s     med=1m2s     p(90)=1m2s     p(95)=1m2s     max=1m2s    
     ws_sessions....................: 100     1.60797/s

time="2026-12-11T08:54:15Z" level=error msg="thresholds on metrics 'ws_connecting' have been crossed"
FAILED: PT-03 (k6 run or threshold)

## PT-04/PT-05 Pipeline latency and Workbench duration
Live results since 2026-12-10 08:54 UTC (24 h)

| Tahap | n | p50 | p95 | maks |
|---|---|---|---|---|
| p_pick | 209 | 26 ms | 87 ms | 112 ms |
| phase_arrival | 442 | 0 ms | 3 ms | 84 ms |
| association | 0 | – | – | – |
| locmag | 0 | – | – | – |
| end-to-end origin -> event (live) | 0 | – | – | – |
| baseline (event lama) | 0 | – | – | – |
| durasi run Workbench | 5 | 159 s | 279 s | 279 s |

Pick live per jam: 8.7

### Sampel: akhir (08:54:17Z)
p-pick consumer lag total: 11455 over 4 partitions
loadavg: 4.18 4.50 4.32 3/4547 2057185
k8s_calico-node_calico-node-qgs22_kube-system_e4e9e5fa-7349-48c1-9f63-d3ef0029c3e2_34 cpu=13.73% mem=104.1MiB / 476.8MiB
k8s_kube-proxy_kube-proxy-kwqpx_kube-system_9ff69d50-18a2-42bd-8318-a76a77c81748_27 cpu=0.00% mem=18.53MiB / 125.7GiB
k8s_nginx-proxy_nginx-proxy-riset-01_kube-system_af7d95c8abacb332896a6ef113d30d0d_32 cpu=0.02% mem=17.69MiB / 125.7GiB
k8s_node-cache_nodelocaldns-qg5s2_kube-system_e1118f77-f53d-4091-9dbe-d3cf2d4ffa53_6 cpu=0.29% mem=8.184MiB / 170MiB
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
k8s_worker_nfd-worker-pwspc_node-feature-discovery_19b289cc-170d-4299-8065-6a9437b2452f_137 cpu=0.00% mem=5.219MiB / 125.7GiB
seisra-api-1 cpu=2.65% mem=392.4MiB / 125.7GiB
seisra-archiver-1 cpu=0.01% mem=24.67MiB / 125.7GiB
seisra-archiver-2 cpu=0.01% mem=13.18MiB / 125.7GiB
seisra-archiver-3 cpu=0.01% mem=18.27MiB / 125.7GiB
seisra-association-1 cpu=0.65% mem=145.7MiB / 125.7GiB
seisra-fdsn-1 cpu=1.67% mem=138.9MiB / 125.7GiB
seisra-fdsn-api-1 cpu=0.18% mem=69.35MiB / 125.7GiB
seisra-flusher-1 cpu=0.90% mem=89.98MiB / 125.7GiB
seisra-jobs-1 cpu=0.04% mem=36.25MiB / 125.7GiB
seisra-kafka-1 cpu=18.99% mem=707MiB / 125.7GiB
seisra-locmag-1 cpu=0.60% mem=580.5MiB / 125.7GiB
seisra-mongodb-1 cpu=2.17% mem=203.8MiB / 125.7GiB
seisra-phase-arrival-1 cpu=1.53% mem=92.34MiB / 125.7GiB
seisra-p-pick-1 cpu=101.10% mem=544.1MiB / 2GiB
seisra-p-pick-2 cpu=101.18% mem=588.6MiB / 2GiB
seisra-p-pick-consumer-1 cpu=1.88% mem=27.98MiB / 125.7GiB
seisra-p-pick-consumer-2 cpu=1.85% mem=31.17MiB / 125.7GiB
seisra-p-pick-consumer-3 cpu=2.23% mem=33MiB / 125.7GiB
seisra-p-pick-consumer-4 cpu=1.71% mem=30.11MiB / 125.7GiB
seisra-p-pick-lb-1 cpu=0.98% mem=9.723MiB / 125.7GiB
seisra-public-api-1 cpu=0.27% mem=125MiB / 125.7GiB
seisra-record-stream-1 cpu=0.19% mem=109.4MiB / 125.7GiB
seisra-redis-1 cpu=0.60% mem=149.2MiB / 125.7GiB
seisra-redis-ai-1 cpu=2.30% mem=36.31MiB / 125.7GiB
seisra-runner-1 cpu=0.04% mem=55MiB / 125.7GiB
seisra-seedlink-1 cpu=4.57% mem=196.4MiB / 125.7GiB
seisra-seedlink-2 cpu=7.64% mem=207.6MiB / 125.7GiB
seisra-web-1 cpu=0.00% mem=13.72MiB / 125.7GiB
seisra-ws-general-1 cpu=5.90% mem=1.437GiB / 125.7GiB
seisra-ws-waveform-1 cpu=9.82% mem=4.436GiB / 125.7GiB

## Ringkasan
| Endpoint | avg ms | p90 ms | p95 ms | maks ms | gagal |
|---|---|---|---|---|---|
| billing/summary | 1706 | 3541 | 4142 | 6127 | 0.00% |
| event/getall | 1699 | 3539 | 4126 | 6144 | 0.00% |
| pipeline/catalog | 1712 | 3529 | 4158 | 6268 | 0.00% |
| station/org | 1752 | 3591 | 4198 | 6306 | 0.00% |
| user/me | 1705 | 3535 | 4130 | 6144 | 0.00% |
| web/index | 1 | 1 | 1 | 9 | 0.00% |
| semua (PT-02) | 1513 | 3422 | 4058 | 6306 | 0.00% |

vus_max API: 50
WebSocket terhubung: 100 dari 100 (rate 1), ws_connecting p95: 2147 ms, ditutup 4401: 0
