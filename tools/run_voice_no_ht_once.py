"""Glue only: existing host override,20s observer, RAM reader and offline calculator.
Operator presses Bridge EN once. No serial, automatic reset, START or firmware IO.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import time
import traceback
import run_voice_vmoff_boundary_once as boundary
from observe_hand_final_powered import Reader,off

R=boundary.R;d=boundary.d
ROOT=boundary.SESSION.with_name('voice_vmoff_no_ht_20261222_01')
HOST=R/'tools/voice/scripts/host_no_ht.py'
CALCULATOR=R/'docs/testing/evidence/M10_HAND_FINAL/voice_no_ht_preparation_20261222_01/compare_packets.py'
spec=importlib.util.spec_from_file_location('no_ht_calculator',CALCULATOR)
compare=importlib.util.module_from_spec(spec);spec.loader.exec_module(compare)


def safe(s,initial=None):
    d.need(off(s) and s['version']==0xB2000003 and s['profile']==2 and s['initialized']==s['feedback_valid']==1,
           'Central not healthy/output-off; keep VM disconnected')
    d.need(s['stationary_ms']>=200 and s['speed_right_millirpm']==s['speed_left_millirpm']==0,
           'Stationary encoder proof missing')
    if initial:
        d.need(0<=((s['tick']-initial['tick'])&0xffffffff)<300000,'STM32 clock reset/regressed')
        d.need(all(s[k]==initial[k] for k in ('starts','icr_starts','comm_hard')),
               'Unexpected START or new central communication error')


def hand_fresh(s,h):
    return (h['selected']==1 and h['accepted_live']==1 and h['flags']==1 and h['command']==0 and
        bool(h['packet_hand_hi']|h['packet_hand_lo'])) and (
        (h['packet_session_hi'],h['packet_session_lo'])==(s['session_hi'],s['session_lo']) and
        ((s['tick']-h['accepted_rx_at'])&0xffffffff)<200 and
        ((s['tick']-h['accepted_beacon'])&0xffffffff)<160)


class Hardware(boundary.Hardware):
    def __init__(self,p):super().__init__();self.p=p;self.sudo_ready=False
    def privileges(self):
        if not self.sudo_ready:super().privileges();self.sudo_ready=True
    def host(self,action):
        argv=['/usr/bin/sudo','-n','--','/usr/bin/python3','-B',str(HOST),action,
              '--receipt',str(self.p/'override.json'),'--interface','wlo1','--authorized-vm-off']
        text=self.command(argv,self.p,45)
        if action=='verify':
            result=json.loads(text);d.save(self.p/('link_'+str(time.monotonic_ns())+'.json'),result)
            return result
    def profile(self):
        # Wireless settings only: no secrets or volatile connection timestamps.
        from m10_rf5_nm_powersave import require_disabled
        require_disabled(self.command(['nmcli','-g','802-11-wireless.powersave','connection','show','id','wheelchair-b-lite'],self.p))
        return self.command(['nmcli','-g','802-11-wireless','connection','show','id','wheelchair-b-lite'],self.p)
    def power(self,mode=None):
        argv=['/usr/sbin/iw','dev','wlo1']
        if mode is None:return self.command([*argv,'get','power_save'],self.p)
        return self.command(['/usr/bin/sudo','-n','--',*argv,'set','power_save',mode],self.p)
    def connect(self):
        current=self.command(['nmcli','--escape','no','-g','GENERAL.CONNECTION','device','show','wlo1'],self.p)
        if current!='wheelchair-b-lite':
            self.command(['nmcli','--wait','20','connection','up','id','wheelchair-b-lite','ifname','wlo1'],self.p,25)
    def network(self,p):
        # Unlike the old standalone helper, never nmcli connection modify here.
        self.host('verify');net=boundary.inspect()
        d.save(p/('network_check_'+str(time.monotonic_ns())+'.json'),net)
        d.need(net['status']=='PASS' and net['interface']=='wlo1','Need actual SoftAP/route/profile+runtime powersave OFF')
        return 'wlo1'
    def central(self,name,build):
        out=self.p/name;out.mkdir()
        reader=Reader(out,build['snapshot'],build['hand_diagnostics'])
        s,h=reader.sample();d.save(out/'sample.json',dict(snapshot=s,hand=h));return s,h
    prompt=staticmethod(input)


def execute(p,hw,info,build,shim):
    failure=None;restoration=None;profile=None;original_power=None;initial=None;initial_hand=None;result={}
    try:
        hw.privileges();hw.preflight(p)
        d.need(hw.prompt('[1/4] VM RÚT/cutoff OFF; Hand thả/Neutral trên bàn; đóng Voice/console/debugger. Enter duyệt1 Bridge restart +HT tạm +1ARM→STOP +cleanup, KHÔNG START: ')== '', 'No operator authorization')
        d.once(p/'authorized.once',dict(utc=d.UTC(),VM='physically disconnected',Bridge_restart=1,ARM=1,STOP=1,START=0))
        profile=hw.profile();original_power=hw.power()
        d.need(original_power in ('Power save: on','Power save: off'),'Unknown original runtime powersave')
        d.save(p/'host_original.json',dict(wireless_profile=profile,runtime_power_save=original_power))
        initial,initial_hand=hw.central('initial',build);safe(initial)
        d.need(hw.prompt('[2/4] Nhấn/nhả EN của BRIDGE đúng1 lần; KHÔNG rút USB vì STM32 lấy5V từ Bridge. Không reset Hand/STM32. Đợi5s, Triple Click1 lần ở Neutral để đồng bộ mode sau boot, rồi thả. Enter khi xong: ')== '', 'Bridge-only restart attestation missing')
        d.save(p/'bridge_restart_operator.json',dict(utc=d.UTC(),scope='Operator reports one Bridge EN; not an instrumented reset-edge timestamp'))
        hw.connect();hw.power('off');hw.host('apply');hw.power('off');hw.network(p)
        s,h=hw.central('post_restart',build);safe(s,initial)
        result['restart_setup_deltas']={k:s[k]-initial[k] for k in
            ('comm_soft','comm_resyncs','comm_hard','uart_errors','parse_errors','overflows')}
        if h['selected']==1:
            d.need(hw.prompt('ACTION — central đang HAND. Triple Click1 lần để chọn VOICE; thả/Neutral, Enter khi xong: ')== '', 'No VOICE selection attestation')
            s,h=hw.central('voice_selection',build);safe(s,initial)
        d.need(h['selected']==4,'Need actual central VOICE selection; no automatic mode retry')
        print('VERIFIED — kernel20MHz(no HT), powersave OFF, central VOICE/output-off. [3/4] Đo1 lượt; không thao tác.',flush=True)
        measurement=p/'measurement';measurement.mkdir()
        d.save(measurement/'pins.json',dict(mock_only=hw.mock_only,manifest_SHA256=boundary.final.MANIFEST_SHA,
            helper_SHA256=d.sha(boundary.__file__),maximum_observation_s=20,ARM=1,STOP=1,START=0))
        code=boundary.run(measurement,hw,info,build,shim)
        d.need(code==0,'Measurement incomplete/ABORT; no repeat')
        hw.network(p)  # Override still effective; no hidden reassociation/profile change.
        b,c=compare.metrics(boundary.SESSION),compare.metrics(measurement)
        bb=d.load(measurement/'bridge_B.json');bd=d.load(measurement/'bridge_D.json');end=d.load(measurement/'result.json')
        d.need(c['missing_or_reordered']==0 and c['observer_packets']==bd['observer_seq']==bd['observer_ok'] and
               bd['observer_error']==0 and end['recorder']['classification']['capture_ok'],
               'Incomplete packet delivery/capture; no latency success claim')
        result['RF_UART']=dict(callbacks_delta=(bd['rf_callbacks']-bb['rf_callbacks'])&0xffffffff,
            send_errors_delta=(bd['rf_send_errors']-bb['rf_send_errors'])&0xffffffff,
            line_errors_delta=(bd['line_error']-bb['line_error'])&0xffffffff,
            parse_errors_delta=(bd['parse_error']-bb['parse_error'])&0xffffffff)
        d.need(0<result['RF_UART']['callbacks_delta']<0x80000000 and
               all(result['RF_UART'][k]==0 for k in ('send_errors_delta','line_errors_delta','parse_errors_delta')),
               'RF callback progression/new RF or UART error; no clean comparative claim')
        result['comparison']=dict(baseline=b,candidate=c,
            max_gap_change_ms=c['host_gap_ms']['max']-b['host_gap_ms']['max'],
            p95_gap_change_ms=c['host_gap_ms']['p95']-b['host_gap_ms']['p95'],
            gaps_ge148_frequency_change_per_minute=c['gaps_ge148_per_minute']-b['gaps_ge148_per_minute'],
            near_zero_pair_fraction_change=c['gaps_le5us']/(c['observer_packets']-1)-b['gaps_le5us']/(b['observer_packets']-1))
        d.save(p/'comparison.json',result['comparison'])
        print('[4/4] ACTION — VM vẫn RỜI. Triple Click1 lần sang HAND, rồi THẢ deadman/Neutral; không tilt. Tự kiểm proof, không cần gõ.',flush=True)
        measurement_end=d.load(measurement/'after/sample.json')['snapshot']
        deadline=hw.now()+25;previous=None;hand_ok=False
        while hw.now()<deadline:
            s,h=hw.central('hand_'+str(hw.now()).replace('.','_'),build);safe(s,initial)
            d.need(all(s[k]==measurement_end[k] for k in ('uart_errors','parse_errors','overflows','comm_hard')),
                   'New central communication error during HAND gate')
            if hand_fresh(s,h):
                if previous:
                    old_s,old_h=previous
                    if ((s['session_hi'],s['session_lo'])==(old_s['session_hi'],old_s['session_lo']) and
                        0<((h['accepted']-old_h['accepted'])&0xffffffff)<0x80000000 and
                        0<((h['seq']-old_h['seq'])&0xffffffff)<0x80000000):
                        hand_ok=True;break
                previous=(s,h)
            hw.sleep(.2)
        d.need(hand_ok,'HAND released/Neutral fresh-proof gate incomplete; no retry')
        old_hand=(initial_hand['packet_hand_hi'],initial_hand['packet_hand_lo'])
        initial_hand_live=bool(hand_fresh(initial,initial_hand))
        d.need(not initial_hand_live or old_hand==(h['packet_hand_hi'],h['packet_hand_lo']),'Live Hand boot identity changed unexpectedly')
        result['HAND']=dict(status='FRESH_RELEASED_HAND_PROOF_PASS',samples=2,START_delta=0,
            accepted_progress=(h['accepted']-previous[1]['accepted'])&0xffffffff,
            original_hand_id=old_hand,original_hand_proof_live=initial_hand_live,
            current_hand_id=[h['packet_hand_hi'],h['packet_hand_lo']],
            scope='Released bidirectional RF/UART/central proof only; no powered HAND acceptance')
        result['meaningful_improvement_candidate']=(c['span_s']>=10 and
            result['comparison']['max_gap_change_ms']<0 and result['comparison']['p95_gap_change_ms']<0 and
            result['comparison']['gaps_ge148_frequency_change_per_minute']<0 and
            result['comparison']['near_zero_pair_fraction_change']<0)
        hw.network(p)  # HAND gate was performed with the override still applied.
        print('VERIFIED — HAND fresh proof tiến, zero START/output. Hoàn nguyên HT trước khi review; KHÔNG nối VM.',flush=True)
    except BaseException as exc:
        failure=type(exc).__name__+': '+str(exc);d.latch(p,'host_no_HT',failure)
        (p/'failure_traceback.txt').write_text(traceback.format_exc())
    finally:
        if (p/'override.json').exists():
            try:
                hw.host('restore')
                d.need(d.load(p/'override.json')['status']=='RESTORED','Host HT restoration receipt not confirmed')
                restoration='RESTORED'
            except BaseException as exc:restoration='NOT_CONFIRMED: '+str(exc);failure=failure or restoration
        if original_power is not None:
            try:
                hw.power('off' if original_power.endswith('off') else 'on')
                d.need(hw.power()==original_power,'Runtime powersave restoration mismatch')
                d.need(hw.profile()==profile,'Wireless profile changed; preserve receipts')
            except BaseException as exc:failure=failure or 'Host restoration: '+str(exc)
        result.update(status='ABORT/INCOMPLETE' if failure else 'VM_OFF_COMPARISON_COMPLETE; REVIEW BEFORE POWERED',
            error=failure,host_HT_restoration=restoration,VM='Operator attested disconnected',mock_only=hw.mock_only)
        d.save(p/'result.json',result)
        if failure and not (p/'ABORT.json').exists():d.latch(p,'host_cleanup',failure)
    print(('ABORT — '+failure if failure else 'DONE — comparison +HAND gate; chưa powered validation.')+'\nEvidence: '+str(p),flush=True)
    if 'comparison' in result:
        a=result['comparison'];b,c=a['baseline'],a['candidate']
        print('Max/P95 ms: %.3f/%.3f → %.3f/%.3f; gaps≥148ms: %d → %d; cụm cùng timestamp: %d → %d; nhận %d/%d q.' %
            (b['host_gap_ms']['max'],b['host_gap_ms']['p95'],c['host_gap_ms']['max'],c['host_gap_ms']['p95'],
             b['gaps_ge148ms'],c['gaps_ge148ms'],b['same_timestamp_bursts'],c['same_timestamp_bursts'],
             c['observer_packets'],bd['observer_seq']),flush=True)
        print('HT cleanup:',restoration,'— giữ VM rời; gửi evidence để review, không chạy powered.',flush=True)
    child_inventory=p/'measurement/inventory.json'
    unfinalized=child_inventory.exists() and not d.load(child_inventory)['capture_finalized']
    excluded={'measurement/network/traffic.pcap','measurement/network/tcpdump.stderr.log'} if unfinalized else set()
    d.save(p/'inventory.json',dict(files={str(q.relative_to(p)):{'bytes':q.stat().st_size,'sha256':d.sha(q)}
        for q in p.rglob('*') if q.is_file() and str(q.relative_to(p)) not in excluded},
        excluded_unfinalized=sorted(excluded)))
    return 1 if failure else 0


def main(argv=None,root=ROOT,hw_factory=None):
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--check',action='store_true');args=ap.parse_args(argv)
    info,build,shim=boundary.checks()
    inventory=d.load(boundary.SESSION/'inventory.json')
    for name,item in inventory['files'].items():
        q=boundary.SESSION/name
        d.need(q.stat().st_size==item['bytes'] and d.sha(q)==item['sha256'],'Retained baseline changed: '+name)
    if args.check:print('OFFLINE PASS — retained artifacts/layout; no hardware or network change.');return 0
    p=Path(root);d.need(not p.exists(),'Experiment already exists; no repeat/reset')
    p.mkdir();d.save(p/'pins.json',dict(runner_SHA256=d.sha(__file__),host_helper_SHA256=d.sha(HOST),
        observer_helper_SHA256=d.sha(boundary.__file__),mock_only=hw_factory is not None,
        deployment_acceptance_SHA256=boundary.accepted.RECORD_SHA,manifest_SHA256=boundary.final.MANIFEST_SHA,
        baseline_inventory_SHA256=d.sha(boundary.SESSION/'inventory.json')))
    return execute(p,hw_factory(p) if hw_factory else Hardware(p),info,build,shim)


if __name__=='__main__':raise SystemExit(main())
