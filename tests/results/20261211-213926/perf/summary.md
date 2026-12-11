# Seisra performance run 2026-12-11T21:39:27Z

## Host
CPU cores: 16
Mem:           125Gi        15Gi        92Gi        32Mi        17Gi       108Gi
      1 api Up 4 hours (healthy)
      3 archiver Up 11 hours
      1 association Up 11 hours
      1 fdsn-api Up 11 hours
      1 fdsn Up 11 hours
      1 flusher Up 11 hours
      1 jobs Up 4 hours (healthy)
      1 kafka Up 14 hours (healthy)
      1 locmag Up 11 hours
      1 mongodb Up 4 hours (healthy)
      1 phase-arrival Up 6 hours
      4 p-pick-consumer Up 11 hours
      1 p-pick-lb Up 11 hours
      4 p-pick Up 11 hours
      1 public-api Up 5 hours
      1 record-stream Up 11 hours
      1 redis-ai Up 14 hours (healthy)
      1 redis Up 14 hours (healthy)
      1 runner Up 11 hours
      2 seedlink Up 11 hours
      1 web Up 4 hours
      1 ws-general Up 4 hours
      1 ws-waveform Up 4 hours

## PT-06 Ingest backlog and resources

### Sampel: sebelum uji (21:39:27Z)
p-pick consumer lag total: 0 over 4 partitions
loadavg: 0.99 1.03 1.08 4/4239 1219696
k8s_calico-node_calico-node-qgs22_kube-system_e4e9e5fa-7349-48c1-9f63-d3ef0029c3e2_34 cpu=23.81% mem=96.34MiB / 476.8MiB
k8s_kube-proxy_kube-proxy-kwqpx_kube-system_9ff69d50-18a2-42bd-8318-a76a77c81748_27 cpu=0.02% mem=17.94MiB / 125.7GiB
k8s_nginx-proxy_nginx-proxy-riset-01_kube-system_af7d95c8abacb332896a6ef113d30d0d_32 cpu=0.02% mem=17.7MiB / 125.7GiB
k8s_node-cache_nodelocaldns-qg5s2_kube-system_e1118f77-f53d-4091-9dbe-d3cf2d4ffa53_6 cpu=0.30% mem=8.262MiB / 170MiB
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
k8s_worker_nfd-worker-pwspc_node-feature-discovery_19b289cc-170d-4299-8065-6a9437b2452f_137 cpu=0.00% mem=5.238MiB / 125.7GiB
multihazard-sso-db-1 cpu=0.00% mem=41.37MiB / 125.7GiB
multihazard-sso-keycloak-1 cpu=0.25% mem=872MiB / 125.7GiB
seisra-api-1 cpu=3.15% mem=1.39GiB / 125.7GiB
seisra-archiver-1 cpu=0.01% mem=8.145MiB / 125.7GiB
seisra-archiver-2 cpu=0.01% mem=7.602MiB / 125.7GiB
seisra-archiver-3 cpu=0.01% mem=7.875MiB / 125.7GiB
seisra-association-1 cpu=32.79% mem=83.18MiB / 125.7GiB
seisra-cloudflared cpu=0.29% mem=18.18MiB / 125.7GiB
seisra-fdsn-1 cpu=1.69% mem=156.6MiB / 125.7GiB
seisra-fdsn-api-1 cpu=0.26% mem=47.6MiB / 125.7GiB
seisra-flusher-1 cpu=0.95% mem=69.61MiB / 125.7GiB
seisra-jobs-1 cpu=0.04% mem=35.7MiB / 125.7GiB
seisra-kafka-1 cpu=1.96% mem=748.2MiB / 125.7GiB
seisra-locmag-1 cpu=0.77% mem=312.9MiB / 125.7GiB
seisra-mongodb-1 cpu=0.70% mem=167.5MiB / 125.7GiB
seisra-phase-arrival-1 cpu=0.58% mem=92.43MiB / 125.7GiB
seisra-p-pick-1 cpu=0.31% mem=965.1MiB / 2GiB
seisra-p-pick-2 cpu=0.33% mem=946.2MiB / 2GiB
seisra-p-pick-3 cpu=0.29% mem=931.6MiB / 2GiB
seisra-p-pick-4 cpu=0.31% mem=960.2MiB / 2GiB
seisra-p-pick-consumer-1 cpu=0.36% mem=34.04MiB / 125.7GiB
seisra-p-pick-consumer-2 cpu=0.54% mem=27.99MiB / 125.7GiB
seisra-p-pick-consumer-3 cpu=0.64% mem=28.19MiB / 125.7GiB
seisra-p-pick-consumer-4 cpu=1.99% mem=30.94MiB / 125.7GiB
seisra-p-pick-lb-1 cpu=0.00% mem=2.484MiB / 125.7GiB
seisra-public-api-1 cpu=0.27% mem=80.98MiB / 125.7GiB
seisra-record-stream-1 cpu=0.23% mem=81.8MiB / 125.7GiB
seisra-redis-1 cpu=0.17% mem=221.7MiB / 125.7GiB
seisra-redis-ai-1 cpu=0.19% mem=10.12MiB / 125.7GiB
seisra-runner-1 cpu=0.28% mem=118.9MiB / 125.7GiB
seisra-seedlink-1 cpu=0.01% mem=5.824MiB / 125.7GiB
seisra-seedlink-2 cpu=0.01% mem=5.723MiB / 125.7GiB
seisra-web-1 cpu=0.00% mem=13.7MiB / 125.7GiB
seisra-ws-general-1 cpu=7.24% mem=1.437GiB / 125.7GiB
seisra-ws-waveform-1 cpu=10.43% mem=4.436GiB / 125.7GiB

## PT-01/PT-02 API read (k6)

     ✓ web 200
     ✓ api status true

     checks.........................: 100.00% 70776 out of 70776
     data_received..................: 213 MB  575 kB/s
     data_sent......................: 24 MB   65 kB/s
     http_req_blocked...............: avg=17.69µs min=2.28µs   med=9.09µs   p(90)=21.11µs  p(95)=65.7µs   max=8.03ms  
     http_req_connecting............: avg=1.6µs   min=0s       med=0s       p(90)=0s       p(95)=0s       max=7.21ms  
     http_req_duration..............: avg=28.95ms min=302.26µs med=22.57ms  p(90)=63.26ms  p(95)=79.11ms  max=305.09ms
       { expected_response:true }...: avg=28.95ms min=302.26µs med=22.57ms  p(90)=63.26ms  p(95)=79.11ms  max=305.09ms
     ✓ { name:billing/summary }.....: avg=38.42ms min=7.92ms   med=30.03ms  p(90)=75.1ms   p(95)=90.39ms  max=302.73ms
     ✓ { name:event/getall }........: avg=27.91ms min=5.01ms   med=20.13ms  p(90)=56.22ms  p(95)=69.88ms  max=290.55ms
     ✓ { name:pipeline/catalog }....: avg=31.44ms min=5.94ms   med=23.47ms  p(90)=63.03ms  p(95)=77.64ms  max=295.37ms
     ✓ { name:station/org }.........: avg=33.01ms min=8.12ms   med=26.64ms  p(90)=59.65ms  p(95)=72.11ms  max=287.76ms
     ✓ { name:user/me }.............: avg=41.73ms min=8.54ms   med=33.05ms  p(90)=80.22ms  p(95)=95.12ms  max=305.09ms
     ✓ { name:web/index }...........: avg=1.2ms   min=302.26µs med=881.34µs p(90)=1.81ms   p(95)=2.54ms   max=36.43ms 
     ✓ { test:PT-01 }...............: avg=16.24ms min=401.25µs med=16.7ms   p(90)=25.24ms  p(95)=30.35ms  max=70.35ms 
     ✓ { test:PT-02 }...............: avg=29.28ms min=302.26µs med=22.85ms  p(90)=63.89ms  p(95)=79.68ms  max=305.09ms
     http_req_failed................: 0.00%   0 out of 70777
     ✓ { name:billing/summary }.....: 0.00%   0 out of 11796
     ✓ { name:event/getall }........: 0.00%   0 out of 11796
     ✓ { name:pipeline/catalog }....: 0.00%   0 out of 11796
     ✓ { name:station/org }.........: 0.00%   0 out of 11796
     ✓ { name:user/me }.............: 0.00%   0 out of 11796
     ✓ { name:web/index }...........: 0.00%   0 out of 11796
     ✓ { test:PT-01 }...............: 0.00%   0 out of 1770
     ✓ { test:PT-02 }...............: 0.00%   0 out of 69006
     http_req_receiving.............: avg=96.16µs min=20.76µs  med=79.58µs  p(90)=149.13µs p(95)=172.95µs max=5.18ms  
     http_req_sending...............: avg=25.04µs min=6.3µs    med=22.61µs  p(90)=33.89µs  p(95)=39.45µs  max=11.32ms 
     http_req_tls_handshaking.......: avg=0s      min=0s       med=0s       p(90)=0s       p(95)=0s       max=0s      
     http_req_waiting...............: avg=28.83ms min=249.2µs  med=22.42ms  p(90)=63.17ms  p(95)=79.01ms  max=305.03ms
     http_reqs......................: 70777   191.205867/s
     ✓ { test:PT-01 }...............: 1770    4.7817/s
     ✓ { test:PT-02 }...............: 69006   186.421465/s
     iteration_duration.............: avg=1.04s   min=1s       med=1.03s    p(90)=1.08s    p(95)=1.1s     max=1.3s    
     iterations.....................: 11796   31.867194/s
     vus............................: 1       min=0              max=50
     vus_max........................: 50      min=50             max=50


### Sampel: setelah PT-02 (21:45:44Z)
p-pick consumer lag total: 0 over 4 partitions
loadavg: 4.69 3.38 2.07 1/4253 1245976
k8s_calico-node_calico-node-qgs22_kube-system_e4e9e5fa-7349-48c1-9f63-d3ef0029c3e2_34 cpu=14.69% mem=86.18MiB / 476.8MiB
k8s_kube-proxy_kube-proxy-kwqpx_kube-system_9ff69d50-18a2-42bd-8318-a76a77c81748_27 cpu=0.00% mem=18.11MiB / 125.7GiB
k8s_nginx-proxy_nginx-proxy-riset-01_kube-system_af7d95c8abacb332896a6ef113d30d0d_32 cpu=0.04% mem=17.7MiB / 125.7GiB
k8s_node-cache_nodelocaldns-qg5s2_kube-system_e1118f77-f53d-4091-9dbe-d3cf2d4ffa53_6 cpu=0.22% mem=8.27MiB / 170MiB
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
k8s_worker_nfd-worker-pwspc_node-feature-discovery_19b289cc-170d-4299-8065-6a9437b2452f_137 cpu=0.00% mem=5.242MiB / 125.7GiB
multihazard-sso-db-1 cpu=0.00% mem=41.38MiB / 125.7GiB
multihazard-sso-keycloak-1 cpu=0.31% mem=872.3MiB / 125.7GiB
seisra-api-1 cpu=3.27% mem=1.392GiB / 125.7GiB
seisra-archiver-1 cpu=0.01% mem=8.145MiB / 125.7GiB
seisra-archiver-2 cpu=0.01% mem=7.602MiB / 125.7GiB
seisra-archiver-3 cpu=0.01% mem=7.875MiB / 125.7GiB
seisra-association-1 cpu=0.63% mem=83.18MiB / 125.7GiB
seisra-cloudflared cpu=0.26% mem=18.18MiB / 125.7GiB
seisra-fdsn-1 cpu=1.60% mem=157.1MiB / 125.7GiB
seisra-fdsn-api-1 cpu=0.20% mem=47.6MiB / 125.7GiB
seisra-flusher-1 cpu=1.04% mem=69.61MiB / 125.7GiB
seisra-jobs-1 cpu=0.05% mem=35.7MiB / 125.7GiB
seisra-kafka-1 cpu=1.91% mem=748.4MiB / 125.7GiB
seisra-locmag-1 cpu=0.93% mem=312.9MiB / 125.7GiB
seisra-mongodb-1 cpu=0.81% mem=166.1MiB / 125.7GiB
seisra-phase-arrival-1 cpu=1.09% mem=92.43MiB / 125.7GiB
seisra-p-pick-1 cpu=0.35% mem=965.1MiB / 2GiB
seisra-p-pick-2 cpu=0.33% mem=946.2MiB / 2GiB
seisra-p-pick-3 cpu=0.33% mem=931.6MiB / 2GiB
seisra-p-pick-4 cpu=0.31% mem=960.2MiB / 2GiB
seisra-p-pick-consumer-1 cpu=0.45% mem=34.04MiB / 125.7GiB
seisra-p-pick-consumer-2 cpu=0.62% mem=27.99MiB / 125.7GiB
seisra-p-pick-consumer-3 cpu=0.66% mem=28.19MiB / 125.7GiB
seisra-p-pick-consumer-4 cpu=0.44% mem=30.94MiB / 125.7GiB
seisra-p-pick-lb-1 cpu=0.00% mem=2.484MiB / 125.7GiB
seisra-public-api-1 cpu=0.29% mem=80.98MiB / 125.7GiB
seisra-record-stream-1 cpu=0.23% mem=81.8MiB / 125.7GiB
seisra-redis-1 cpu=0.18% mem=221.7MiB / 125.7GiB
seisra-redis-ai-1 cpu=0.21% mem=10.12MiB / 125.7GiB
seisra-runner-1 cpu=0.32% mem=118.9MiB / 125.7GiB
seisra-seedlink-1 cpu=0.01% mem=5.824MiB / 125.7GiB
seisra-seedlink-2 cpu=0.01% mem=5.723MiB / 125.7GiB
seisra-web-1 cpu=0.00% mem=15.34MiB / 125.7GiB
seisra-ws-general-1 cpu=7.47% mem=1.437GiB / 125.7GiB
seisra-ws-waveform-1 cpu=11.77% mem=4.436GiB / 125.7GiB

## PT-03 WebSocket 100 clients (k6)

     ✓ first message status connected

     checks.........................: 100.00% 100 out of 100
     data_received..................: 80 kB   1.3 kB/s
     data_sent......................: 49 kB   822 B/s
     http_req_blocked...............: avg=367.16µs min=367.16µs med=367.16µs p(90)=367.16µs p(95)=367.16µs max=367.16µs
     http_req_connecting............: avg=220.89µs min=220.89µs med=220.89µs p(90)=220.89µs p(95)=220.89µs max=220.89µs
     http_req_duration..............: avg=24.08ms  min=24.08ms  med=24.08ms  p(90)=24.08ms  p(95)=24.08ms  max=24.08ms 
       { expected_response:true }...: avg=24.08ms  min=24.08ms  med=24.08ms  p(90)=24.08ms  p(95)=24.08ms  max=24.08ms 
     http_req_failed................: 0.00%   0 out of 1
     http_req_receiving.............: avg=198.03µs min=198.03µs med=198.03µs p(90)=198.03µs p(95)=198.03µs max=198.03µs
     http_req_sending...............: avg=99.16µs  min=99.16µs  med=99.16µs  p(90)=99.16µs  p(95)=99.16µs  max=99.16µs 
     http_req_tls_handshaking.......: avg=0s       min=0s       med=0s       p(90)=0s       p(95)=0s       max=0s      
     http_req_waiting...............: avg=23.78ms  min=23.78ms  med=23.78ms  p(90)=23.78ms  p(95)=23.78ms  max=23.78ms 
     http_reqs......................: 1       0.016644/s
     iteration_duration.............: avg=1m0s     min=1m0s     med=1m0s     p(90)=1m0s     p(95)=1m0s     max=1m0s    
     iterations.....................: 100     1.664401/s
     vus............................: 100     min=100        max=100
     vus_max........................: 100     min=100        max=100
     ws_closes......................: 100     1.664401/s
     ✓ { code:4401 }................: 0       0/s
   ✓ ws_connected...................: 100.00% 100 out of 100
   ✓ ws_connecting..................: avg=20.65ms  min=4.22ms   med=22.17ms  p(90)=30.25ms  p(95)=35.61ms  max=41.1ms  
     ws_msgs_received...............: 100     1.664401/s
     ws_session_duration............: avg=1m0s     min=1m0s     med=1m0s     p(90)=1m0s     p(95)=1m0s     max=1m0s    
     ws_sessions....................: 100     1.664401/s


## PT-04/PT-05 Pipeline latency and Workbench duration
Live results since 2026-12-10 21:46 UTC (24 h)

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

### Sampel: akhir (21:46:52Z)
p-pick consumer lag total: 0 over 4 partitions
loadavg: 2.06 2.88 1.99 2/4250 1251405
k8s_calico-node_calico-node-qgs22_kube-system_e4e9e5fa-7349-48c1-9f63-d3ef0029c3e2_34 cpu=2.06% mem=86.19MiB / 476.8MiB
k8s_kube-proxy_kube-proxy-kwqpx_kube-system_9ff69d50-18a2-42bd-8318-a76a77c81748_27 cpu=0.02% mem=17.63MiB / 125.7GiB
k8s_nginx-proxy_nginx-proxy-riset-01_kube-system_af7d95c8abacb332896a6ef113d30d0d_32 cpu=0.00% mem=17.7MiB / 125.7GiB
k8s_node-cache_nodelocaldns-qg5s2_kube-system_e1118f77-f53d-4091-9dbe-d3cf2d4ffa53_6 cpu=0.23% mem=8.27MiB / 170MiB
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
k8s_worker_nfd-worker-pwspc_node-feature-discovery_19b289cc-170d-4299-8065-6a9437b2452f_137 cpu=0.00% mem=5.246MiB / 125.7GiB
multihazard-sso-db-1 cpu=6.03% mem=41.45MiB / 125.7GiB
multihazard-sso-keycloak-1 cpu=0.25% mem=872.3MiB / 125.7GiB
seisra-api-1 cpu=3.18% mem=1.392GiB / 125.7GiB
seisra-archiver-1 cpu=0.01% mem=8.145MiB / 125.7GiB
seisra-archiver-2 cpu=0.01% mem=7.602MiB / 125.7GiB
seisra-archiver-3 cpu=0.01% mem=7.875MiB / 125.7GiB
seisra-association-1 cpu=0.88% mem=83.18MiB / 125.7GiB
seisra-cloudflared cpu=0.24% mem=18.18MiB / 125.7GiB
seisra-fdsn-1 cpu=1.79% mem=157.2MiB / 125.7GiB
seisra-fdsn-api-1 cpu=0.19% mem=47.6MiB / 125.7GiB
seisra-flusher-1 cpu=0.94% mem=69.61MiB / 125.7GiB
seisra-jobs-1 cpu=0.04% mem=35.7MiB / 125.7GiB
seisra-kafka-1 cpu=1.63% mem=748.4MiB / 125.7GiB
seisra-locmag-1 cpu=0.57% mem=312.9MiB / 125.7GiB
seisra-mongodb-1 cpu=1.10% mem=166.6MiB / 125.7GiB
seisra-phase-arrival-1 cpu=0.58% mem=92.43MiB / 125.7GiB
seisra-p-pick-1 cpu=0.35% mem=965.1MiB / 2GiB
seisra-p-pick-2 cpu=0.29% mem=946.2MiB / 2GiB
seisra-p-pick-3 cpu=0.29% mem=931.6MiB / 2GiB
seisra-p-pick-4 cpu=0.32% mem=960.2MiB / 2GiB
seisra-p-pick-consumer-1 cpu=40.35% mem=34.04MiB / 125.7GiB
seisra-p-pick-consumer-2 cpu=0.52% mem=27.99MiB / 125.7GiB
seisra-p-pick-consumer-3 cpu=0.37% mem=28.19MiB / 125.7GiB
seisra-p-pick-consumer-4 cpu=0.50% mem=30.94MiB / 125.7GiB
seisra-p-pick-lb-1 cpu=0.00% mem=2.484MiB / 125.7GiB
seisra-public-api-1 cpu=0.34% mem=80.98MiB / 125.7GiB
seisra-record-stream-1 cpu=0.19% mem=81.8MiB / 125.7GiB
seisra-redis-1 cpu=5.60% mem=221.7MiB / 125.7GiB
seisra-redis-ai-1 cpu=5.56% mem=10.13MiB / 125.7GiB
seisra-runner-1 cpu=0.40% mem=118.9MiB / 125.7GiB
seisra-seedlink-1 cpu=0.01% mem=5.824MiB / 125.7GiB
seisra-seedlink-2 cpu=0.01% mem=5.723MiB / 125.7GiB
seisra-web-1 cpu=0.00% mem=13.71MiB / 125.7GiB
seisra-ws-general-1 cpu=6.84% mem=1.441GiB / 125.7GiB
seisra-ws-waveform-1 cpu=9.90% mem=4.436GiB / 125.7GiB

## Ringkasan
| Endpoint | avg ms | p90 ms | p95 ms | maks ms | gagal |
|---|---|---|---|---|---|
| billing/summary | 38 | 75 | 90 | 303 | 0.00% |
| event/getall | 28 | 56 | 70 | 291 | 0.00% |
| pipeline/catalog | 31 | 63 | 78 | 295 | 0.00% |
| station/org | 33 | 60 | 72 | 288 | 0.00% |
| user/me | 42 | 80 | 95 | 305 | 0.00% |
| web/index | 1 | 2 | 3 | 36 | 0.00% |
| semua (PT-02) | 29 | 64 | 80 | 305 | 0.00% |

vus_max API: 50
WebSocket terhubung: 100 dari 100 (rate 1), ws_connecting p95: 36 ms, ditutup 4401: 0
