# Seisra performance run 2026-12-11T14:37:55Z

## Host
CPU cores: 16
Mem:           125Gi        14Gi       101Gi       9,0Mi       9,5Gi       110Gi
      1 api Up 4 hours (healthy)
      3 archiver Up 4 hours
      1 association Up 4 hours
      1 fdsn-api Up 4 hours
      1 fdsn Up 4 hours
      1 flusher Up 4 hours
      1 jobs Up 4 hours (healthy)
      1 kafka Up 7 hours (healthy)
      1 locmag Up 4 hours
      1 mongodb Up 7 hours (healthy)
      1 phase-arrival Up 27 minutes
      4 p-pick-consumer Up 4 hours
      1 p-pick-lb Up 4 hours
      4 p-pick Up 4 hours
      1 public-api Up 4 hours
      1 record-stream Up 4 hours
      1 redis-ai Up 7 hours (healthy)
      1 redis Up 7 hours (healthy)
      1 runner Up 4 hours
      2 seedlink Up 4 hours
      1 web Up 4 hours
      1 ws-general Up 4 hours
      1 ws-waveform Up 4 hours

## PT-06 Ingest backlog and resources

### Sampel: sebelum uji (14:37:56Z)
p-pick consumer lag total: 0 over 4 partitions
loadavg: 1.81 2.85 3.31 5/4235 3600298
k8s_calico-node_calico-node-qgs22_kube-system_e4e9e5fa-7349-48c1-9f63-d3ef0029c3e2_34 cpu=2.67% mem=85.79MiB / 476.8MiB
k8s_kube-proxy_kube-proxy-kwqpx_kube-system_9ff69d50-18a2-42bd-8318-a76a77c81748_27 cpu=0.03% mem=18.5MiB / 125.7GiB
k8s_nginx-proxy_nginx-proxy-riset-01_kube-system_af7d95c8abacb332896a6ef113d30d0d_32 cpu=0.00% mem=17.7MiB / 125.7GiB
k8s_node-cache_nodelocaldns-qg5s2_kube-system_e1118f77-f53d-4091-9dbe-d3cf2d4ffa53_6 cpu=0.22% mem=8.219MiB / 170MiB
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
k8s_worker_nfd-worker-pwspc_node-feature-discovery_19b289cc-170d-4299-8065-6a9437b2452f_137 cpu=0.00% mem=5.285MiB / 125.7GiB
seisra-api-1 cpu=6.21% mem=1.436GiB / 125.7GiB
seisra-archiver-1 cpu=0.01% mem=8.145MiB / 125.7GiB
seisra-archiver-2 cpu=0.01% mem=7.602MiB / 125.7GiB
seisra-archiver-3 cpu=0.01% mem=7.875MiB / 125.7GiB
seisra-association-1 cpu=0.93% mem=83.12MiB / 125.7GiB
seisra-fdsn-1 cpu=1.54% mem=119.4MiB / 125.7GiB
seisra-fdsn-api-1 cpu=0.21% mem=47.6MiB / 125.7GiB
seisra-flusher-1 cpu=1.06% mem=69.61MiB / 125.7GiB
seisra-jobs-1 cpu=0.04% mem=36.3MiB / 125.7GiB
seisra-kafka-1 cpu=1.94% mem=742.2MiB / 125.7GiB
seisra-locmag-1 cpu=0.70% mem=303.6MiB / 125.7GiB
seisra-mongodb-1 cpu=0.96% mem=239.8MiB / 125.7GiB
seisra-phase-arrival-1 cpu=1.26% mem=92.5MiB / 125.7GiB
seisra-p-pick-1 cpu=0.30% mem=867.6MiB / 2GiB
seisra-p-pick-2 cpu=0.30% mem=847.1MiB / 2GiB
seisra-p-pick-3 cpu=0.32% mem=833.7MiB / 2GiB
seisra-p-pick-4 cpu=0.35% mem=860.6MiB / 2GiB
seisra-p-pick-consumer-1 cpu=0.45% mem=34.01MiB / 125.7GiB
seisra-p-pick-consumer-2 cpu=0.58% mem=28.08MiB / 125.7GiB
seisra-p-pick-consumer-3 cpu=0.66% mem=29.59MiB / 125.7GiB
seisra-p-pick-consumer-4 cpu=0.64% mem=30.2MiB / 125.7GiB
seisra-p-pick-lb-1 cpu=0.00% mem=2.484MiB / 125.7GiB
seisra-public-api-1 cpu=0.30% mem=79.47MiB / 125.7GiB
seisra-record-stream-1 cpu=0.23% mem=81.8MiB / 125.7GiB
seisra-redis-1 cpu=3.33% mem=225.7MiB / 125.7GiB
seisra-redis-ai-1 cpu=4.12% mem=32.75MiB / 125.7GiB
seisra-runner-1 cpu=0.47% mem=118.3MiB / 125.7GiB
seisra-seedlink-1 cpu=0.01% mem=5.824MiB / 125.7GiB
seisra-seedlink-2 cpu=0.01% mem=5.723MiB / 125.7GiB
seisra-web-1 cpu=0.00% mem=13.71MiB / 125.7GiB
seisra-ws-general-1 cpu=6.69% mem=1.397GiB / 125.7GiB
seisra-ws-waveform-1 cpu=11.51% mem=4.487GiB / 125.7GiB

## PT-01/PT-02 API read (k6)

     ✓ web 200
     ✓ api status true

     checks.........................: 100.00% 33504 out of 33504
     data_received..................: 101 MB  272 kB/s
     data_sent......................: 11 MB   31 kB/s
     http_req_blocked...............: avg=20.1µs   min=2.28µs   med=8.42µs   p(90)=41.75µs  p(95)=76.68µs  max=11.87ms
     http_req_connecting............: avg=3.39µs   min=0s       med=0s       p(90)=0s       p(95)=0s       max=11.74ms
     http_req_duration..............: avg=886.21ms min=295.04µs med=21.89ms  p(90)=2.99s    p(95)=4.47s    max=22.28s 
       { expected_response:true }...: avg=886.21ms min=295.04µs med=21.89ms  p(90)=2.99s    p(95)=4.47s    max=22.28s 
     ✗ { name:billing/summary }.....: avg=1.02s    min=6.44ms   med=22.17ms  p(90)=3.18s    p(95)=5.48s    max=22.28s 
     ✗ { name:event/getall }........: avg=1.01s    min=4.4ms    med=17.94ms  p(90)=3.16s    p(95)=5.45s    max=22.21s 
     ✗ { name:pipeline/catalog }....: avg=1.03s    min=4.86ms   med=23.29ms  p(90)=3.2s     p(95)=5.56s    max=22.28s 
     ✗ { name:station/org }.........: avg=1.21s    min=58.45ms  med=148.73ms p(90)=3.33s    p(95)=5.75s    max=22.27s 
     ✗ { name:user/me }.............: avg=1.02s    min=7.4ms    med=23.18ms  p(90)=3.19s    p(95)=5.56s    max=22.18s 
     ✓ { name:web/index }...........: avg=708.06µs min=295.04µs med=659.02µs p(90)=1.07ms   p(95)=1.23ms   max=4.84ms 
     ✗ { test:PT-02 }...............: avg=928.73ms min=295.04µs med=22.66ms  p(90)=3.05s    p(95)=4.7s     max=22.28s 
     http_req_failed................: 0.00%   0 out of 33505
     ✓ { name:billing/summary }.....: 0.00%   0 out of 5584
     ✓ { name:event/getall }........: 0.00%   0 out of 5584
     ✓ { name:pipeline/catalog }....: 0.00%   0 out of 5584
     ✓ { name:station/org }.........: 0.00%   0 out of 5584
     ✓ { name:user/me }.............: 0.00%   0 out of 5584
     ✓ { name:web/index }...........: 0.00%   0 out of 5584
     ✓ { test:PT-02 }...............: 0.00%   0 out of 31890
     http_req_receiving.............: avg=86.6µs   min=24.59µs  med=76.86µs  p(90)=133.81µs p(95)=152.16µs max=3.53ms 
     http_req_sending...............: avg=21.7µs   min=6.36µs   med=18.67µs  p(90)=32.54µs  p(95)=37.5µs   max=2.03ms 
     http_req_tls_handshaking.......: avg=0s       min=0s       med=0s       p(90)=0s       p(95)=0s       max=0s     
     http_req_waiting...............: avg=886.1ms  min=219.78µs med=21.77ms  p(90)=2.99s    p(95)=4.47s    max=22.28s 
     http_reqs......................: 33505   90.443654/s
     iteration_duration.............: avg=2.22s    min=1.05s    med=1.15s    p(90)=4.35s    p(95)=6.76s    max=23.28s 
     iterations.....................: 5584    15.073492/s
     vus............................: 1       min=0              max=50
     vus_max........................: 50      min=50             max=50

time="2026-12-11T14:44:12Z" level=error msg="thresholds on metrics 'http_req_duration{name:billing/summary}, http_req_duration{name:event/getall}, http_req_duration{name:pipeline/catalog}, http_req_duration{name:station/org}, http_req_duration{name:user/me}, http_req_duration{test:PT-02}' have been crossed"
FAILED: PT-01/PT-02 (k6 run or threshold)

### Sampel: setelah PT-02 (14:44:13Z)
p-pick consumer lag total: 0 over 4 partitions
loadavg: 3.01 3.11 3.24 2/4233 3624644
k8s_calico-node_calico-node-qgs22_kube-system_e4e9e5fa-7349-48c1-9f63-d3ef0029c3e2_34 cpu=7.55% mem=85.85MiB / 476.8MiB
k8s_kube-proxy_kube-proxy-kwqpx_kube-system_9ff69d50-18a2-42bd-8318-a76a77c81748_27 cpu=0.01% mem=17.49MiB / 125.7GiB
k8s_nginx-proxy_nginx-proxy-riset-01_kube-system_af7d95c8abacb332896a6ef113d30d0d_32 cpu=0.00% mem=17.7MiB / 125.7GiB
k8s_node-cache_nodelocaldns-qg5s2_kube-system_e1118f77-f53d-4091-9dbe-d3cf2d4ffa53_6 cpu=0.24% mem=8.215MiB / 170MiB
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
k8s_worker_nfd-worker-pwspc_node-feature-discovery_19b289cc-170d-4299-8065-6a9437b2452f_137 cpu=0.00% mem=5.293MiB / 125.7GiB
seisra-api-1 cpu=6.11% mem=1.445GiB / 125.7GiB
seisra-archiver-1 cpu=0.01% mem=8.145MiB / 125.7GiB
seisra-archiver-2 cpu=0.01% mem=7.602MiB / 125.7GiB
seisra-archiver-3 cpu=0.01% mem=7.875MiB / 125.7GiB
seisra-association-1 cpu=0.81% mem=83.12MiB / 125.7GiB
seisra-fdsn-1 cpu=1.82% mem=120MiB / 125.7GiB
seisra-fdsn-api-1 cpu=0.22% mem=47.6MiB / 125.7GiB
seisra-flusher-1 cpu=1.11% mem=69.61MiB / 125.7GiB
seisra-jobs-1 cpu=0.04% mem=36.3MiB / 125.7GiB
seisra-kafka-1 cpu=1.82% mem=742.3MiB / 125.7GiB
seisra-locmag-1 cpu=0.57% mem=303.6MiB / 125.7GiB
seisra-mongodb-1 cpu=12.36% mem=239.2MiB / 125.7GiB
seisra-phase-arrival-1 cpu=1.23% mem=92.51MiB / 125.7GiB
seisra-p-pick-1 cpu=0.31% mem=867.6MiB / 2GiB
seisra-p-pick-2 cpu=0.32% mem=847.1MiB / 2GiB
seisra-p-pick-3 cpu=0.34% mem=833.7MiB / 2GiB
seisra-p-pick-4 cpu=0.31% mem=860.6MiB / 2GiB
seisra-p-pick-consumer-1 cpu=0.68% mem=34.01MiB / 125.7GiB
seisra-p-pick-consumer-2 cpu=0.45% mem=28.08MiB / 125.7GiB
seisra-p-pick-consumer-3 cpu=0.73% mem=29.59MiB / 125.7GiB
seisra-p-pick-consumer-4 cpu=1.69% mem=30.2MiB / 125.7GiB
seisra-p-pick-lb-1 cpu=0.01% mem=2.484MiB / 125.7GiB
seisra-public-api-1 cpu=0.42% mem=79.47MiB / 125.7GiB
seisra-record-stream-1 cpu=0.23% mem=81.8MiB / 125.7GiB
seisra-redis-1 cpu=0.18% mem=221.6MiB / 125.7GiB
seisra-redis-ai-1 cpu=0.24% mem=21.98MiB / 125.7GiB
seisra-runner-1 cpu=0.37% mem=118.3MiB / 125.7GiB
seisra-seedlink-1 cpu=0.01% mem=5.824MiB / 125.7GiB
seisra-seedlink-2 cpu=0.01% mem=5.723MiB / 125.7GiB
seisra-web-1 cpu=0.00% mem=14.56MiB / 125.7GiB
seisra-ws-general-1 cpu=8.07% mem=1.397GiB / 125.7GiB
seisra-ws-waveform-1 cpu=11.88% mem=4.487GiB / 125.7GiB

## PT-03 WebSocket 100 clients (k6)

     ✓ first message status connected

     checks.........................: 100.00% 100 out of 100
     data_received..................: 80 kB   1.3 kB/s
     data_sent......................: 49 kB   821 B/s
     http_req_blocked...............: avg=431.89µs min=431.89µs med=431.89µs p(90)=431.89µs p(95)=431.89µs max=431.89µs
     http_req_connecting............: avg=281.06µs min=281.06µs med=281.06µs p(90)=281.06µs p(95)=281.06µs max=281.06µs
     http_req_duration..............: avg=25.38ms  min=25.38ms  med=25.38ms  p(90)=25.38ms  p(95)=25.38ms  max=25.38ms 
       { expected_response:true }...: avg=25.38ms  min=25.38ms  med=25.38ms  p(90)=25.38ms  p(95)=25.38ms  max=25.38ms 
     http_req_failed................: 0.00%   0 out of 1
     http_req_receiving.............: avg=223.62µs min=223.62µs med=223.62µs p(90)=223.62µs p(95)=223.62µs max=223.62µs
     http_req_sending...............: avg=81.8µs   min=81.8µs   med=81.8µs   p(90)=81.8µs   p(95)=81.8µs   max=81.8µs  
     http_req_tls_handshaking.......: avg=0s       min=0s       med=0s       p(90)=0s       p(95)=0s       max=0s      
     http_req_waiting...............: avg=25.08ms  min=25.08ms  med=25.08ms  p(90)=25.08ms  p(95)=25.08ms  max=25.08ms 
     http_reqs......................: 1       0.016644/s
     iteration_duration.............: avg=1m0s     min=1m0s     med=1m0s     p(90)=1m0s     p(95)=1m0s     max=1m0s    
     iterations.....................: 100     1.664434/s
     vus............................: 100     min=100        max=100
     vus_max........................: 100     min=100        max=100
     ws_closes......................: 100     1.664434/s
     ✓ { code:4401 }................: 0       0/s
   ✓ ws_connected...................: 100.00% 100 out of 100
   ✓ ws_connecting..................: avg=24.18ms  min=7.43ms   med=24.06ms  p(90)=39.82ms  p(95)=44.38ms  max=49.62ms 
     ws_msgs_received...............: 100     1.664434/s
     ws_session_duration............: avg=1m0s     min=1m0s     med=1m0s     p(90)=1m0s     p(95)=1m0s     max=1m0s    
     ws_sessions....................: 100     1.664434/s


## PT-04/PT-05 Pipeline latency and Workbench duration
Live results since 2026-12-10 14:45 UTC (24 h)

| Tahap | n | p50 | p95 | maks |
|---|---|---|---|---|
| p_pick | 916 | 37 ms | 99 ms | 136 ms |
| phase_arrival | 1385 | 0 ms | 3 ms | 84 ms |
| association | 0 | – | – | – |
| locmag | 0 | – | – | – |
| end-to-end origin -> event (live) | 0 | – | – | – |
| baseline (event lama) | 0 | – | – | – |
| durasi run Workbench | 39 | 212 s | 1029 s | 1029 s |

Pick live per jam: 38.2

### Sampel: akhir (14:45:21Z)
p-pick consumer lag total: 0 over 4 partitions
loadavg: 2.58 3.10 3.24 1/4235 3629751
k8s_calico-node_calico-node-qgs22_kube-system_e4e9e5fa-7349-48c1-9f63-d3ef0029c3e2_34 cpu=4.28% mem=85.83MiB / 476.8MiB
k8s_kube-proxy_kube-proxy-kwqpx_kube-system_9ff69d50-18a2-42bd-8318-a76a77c81748_27 cpu=0.02% mem=18.49MiB / 125.7GiB
k8s_nginx-proxy_nginx-proxy-riset-01_kube-system_af7d95c8abacb332896a6ef113d30d0d_32 cpu=0.05% mem=17.7MiB / 125.7GiB
k8s_node-cache_nodelocaldns-qg5s2_kube-system_e1118f77-f53d-4091-9dbe-d3cf2d4ffa53_6 cpu=0.19% mem=8.219MiB / 170MiB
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
k8s_worker_nfd-worker-pwspc_node-feature-discovery_19b289cc-170d-4299-8065-6a9437b2452f_137 cpu=0.00% mem=5.293MiB / 125.7GiB
seisra-api-1 cpu=10.19% mem=1.441GiB / 125.7GiB
seisra-archiver-1 cpu=0.01% mem=8.145MiB / 125.7GiB
seisra-archiver-2 cpu=0.01% mem=7.602MiB / 125.7GiB
seisra-archiver-3 cpu=0.01% mem=7.875MiB / 125.7GiB
seisra-association-1 cpu=0.96% mem=83.12MiB / 125.7GiB
seisra-fdsn-1 cpu=1.66% mem=120.1MiB / 125.7GiB
seisra-fdsn-api-1 cpu=0.20% mem=47.6MiB / 125.7GiB
seisra-flusher-1 cpu=1.08% mem=69.61MiB / 125.7GiB
seisra-jobs-1 cpu=0.11% mem=36.3MiB / 125.7GiB
seisra-kafka-1 cpu=1.77% mem=742.3MiB / 125.7GiB
seisra-locmag-1 cpu=0.67% mem=303.6MiB / 125.7GiB
seisra-mongodb-1 cpu=2.70% mem=239.5MiB / 125.7GiB
seisra-phase-arrival-1 cpu=0.78% mem=92.51MiB / 125.7GiB
seisra-p-pick-1 cpu=0.32% mem=867.6MiB / 2GiB
seisra-p-pick-2 cpu=0.31% mem=847.1MiB / 2GiB
seisra-p-pick-3 cpu=0.33% mem=833.7MiB / 2GiB
seisra-p-pick-4 cpu=0.33% mem=860.6MiB / 2GiB
seisra-p-pick-consumer-1 cpu=0.67% mem=34.01MiB / 125.7GiB
seisra-p-pick-consumer-2 cpu=0.64% mem=28.08MiB / 125.7GiB
seisra-p-pick-consumer-3 cpu=0.68% mem=29.59MiB / 125.7GiB
seisra-p-pick-consumer-4 cpu=0.41% mem=30.2MiB / 125.7GiB
seisra-p-pick-lb-1 cpu=0.00% mem=2.484MiB / 125.7GiB
seisra-public-api-1 cpu=0.34% mem=79.47MiB / 125.7GiB
seisra-record-stream-1 cpu=0.23% mem=81.8MiB / 125.7GiB
seisra-redis-1 cpu=0.18% mem=221.6MiB / 125.7GiB
seisra-redis-ai-1 cpu=0.23% mem=17.98MiB / 125.7GiB
seisra-runner-1 cpu=0.32% mem=118.3MiB / 125.7GiB
seisra-seedlink-1 cpu=0.01% mem=5.824MiB / 125.7GiB
seisra-seedlink-2 cpu=0.01% mem=5.723MiB / 125.7GiB
seisra-web-1 cpu=0.00% mem=13.72MiB / 125.7GiB
seisra-ws-general-1 cpu=7.50% mem=1.401GiB / 125.7GiB
seisra-ws-waveform-1 cpu=12.08% mem=4.487GiB / 125.7GiB

## Ringkasan
| Endpoint | avg ms | p90 ms | p95 ms | maks ms | gagal |
|---|---|---|---|---|---|
| billing/summary | 1028 | 3186 | 5480 | 22282 | 0.00% |
| event/getall | 1015 | 3165 | 5453 | 22211 | 0.00% |
| pipeline/catalog | 1040 | 3210 | 5569 | 22287 | 0.00% |
| station/org | 1210 | 3331 | 5758 | 22275 | 0.00% |
| user/me | 1024 | 3194 | 5569 | 22189 | 0.00% |
| web/index | 1 | 1 | 1 | 5 | 0.00% |
| semua (PT-02) | 929 | 3054 | 4709 | 22287 | 0.00% |

vus_max API: 50
WebSocket terhubung: 100 dari 100 (rate 1), ws_connecting p95: 44 ms, ditutup 4401: 0
