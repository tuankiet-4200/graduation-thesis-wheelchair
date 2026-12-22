"""Operator-only temporary supplicant disable_ht override; no board/control IO.

Uses installed system Python/Gio. Never changes a NetworkManager profile, saves
supplicant config, reloads a driver, issues an explicit scan, or touches a
controller. Applying/restoring explicitly reassociates once; supplicant may scan
as part of that association, before the measurement window.
"""
import argparse
import json
import os
from pathlib import Path
import re
import time

SERVICE='fi.w1.wpa_supplicant1'
ROOT='/fi/w1/wpa_supplicant1'
IFACE=SERVICE+'.Interface'
NETWORK=SERVICE+'.Network'


def need(ok,reason):
    if not ok:raise RuntimeError(reason)


class Bus:
    def __init__(self):
        from gi.repository import Gio,GLib
        self.Gio,self.GLib=Gio,GLib
        self.bus=Gio.bus_get_sync(Gio.BusType.SYSTEM,None)
        self.owner=self.call('org.freedesktop.DBus','/org/freedesktop/DBus',
            'org.freedesktop.DBus','GetNameOwner','(s)',(SERVICE,))[0]
    def call(self,destination,path,interface,method,signature=None,args=()):
        value=None if signature is None else self.GLib.Variant(signature,args)
        return self.bus.call_sync(destination,path,interface,method,value,None,
            self.Gio.DBusCallFlags.NONE,5000,None).unpack()
    def interface(self,name):
        return self.call(self.owner,ROOT,SERVICE,'GetInterface','(s)',(name,))[0]
    def get(self,path,interface,name):
        return self.call(self.owner,path,'org.freedesktop.DBus.Properties','Get',
                         '(ss)',(interface,name))[0]
    def properties(self,path):return self.get(path,NETWORK,'Properties')
    def set_ht(self,path,value):
        self.call(self.owner,path,'org.freedesktop.DBus.Properties','Set','(ssv)',
            (NETWORK,'Properties',self.GLib.Variant('a{sv}',{'disable_ht':self.GLib.Variant('i',value)})))
    def reassociate(self,path):self.call(self.owner,path,IFACE,'Reassociate')

    def watch_association(self,path):
        # Catch a fast disconnect/reassociate between polling samples. Only this
        # existing interface's future signals count, never a cached completed.
        self.states=[]
        def changed(_connection,_sender,_path,_interface,_signal,parameters,*_user_data):
            values=parameters.unpack()
            props=values[0] if len(values)==1 else values[1]
            if isinstance(props,dict) and 'State' in props:self.states.append(props['State'])
        self.subscription=self.bus.signal_subscribe(self.owner,None,'PropertiesChanged',path,None,
            self.Gio.DBusSignalFlags.NONE,changed)

    def association_states(self):
        context=self.GLib.MainContext.default()
        while context.pending():context.iteration(False)
        states=self.states;self.states=[];return states


def effective(value):
    if value is None:return 0  # Documented supplicant default; no profile write.
    need(str(value) in ('0','1'),'Unexpected prior disable_ht representation')
    return int(value)


def identity(bus,name,saved_network=None):
    need(re.fullmatch(r'[A-Za-z0-9_.:-]+',name),'Invalid Wi-Fi interface')
    interface=bus.interface(name)
    if saved_network is None:
        need(bus.get(interface,IFACE,'State')=='completed','Connect wheelchair-b-lite first')
    network=bus.get(interface,IFACE,'CurrentNetwork')
    if network=='/' and saved_network is not None:network=saved_network
    need(network.startswith(ROOT+'/Interfaces/') and '/Networks/' in network,'No current supplicant network')
    props=bus.properties(network)
    need(props.get('ssid') in ('wheelchair-b-lite','"wheelchair-b-lite"'),'Wrong SSID; no override')
    return interface,network,props


def save(path,state):path.write_text(json.dumps(state,indent=2)+'\n')


def change(action,path,bus,interface='wlo1',clock=time.monotonic,sleep=time.sleep):
    path=Path(path)
    if action=='apply':need(not path.exists(),'Receipt already exists; do not repeat apply')
    else:
        state=json.loads(path.read_text())
        need(state['schema']==1 and state['status']!='RESTORED','Receipt invalid or already restored')
        interface=state['interface']
    ip,np,props=identity(bus,interface,None if action=='apply' else state['network_path'])
    if action=='apply':
        old=effective(props.get('disable_ht'))
        need(old==0,'HT already disabled; retained HT baseline is not comparable')
        state=dict(schema=1,interface=interface,owner=bus.owner,interface_path=ip,network_path=np,
            prior_disable_ht=props.get('disable_ht'),prior_effective=old,status='PREPARED',events=[])
        with path.open('x') as f:json.dump(state,f,indent=2)
        target=1
    else:
        need((bus.owner,ip,np)==(state['owner'],state['interface_path'],state['network_path']),
             'Supplicant/network object changed; do not write a different network. NM reactivation may have discarded the temporary override.')
        need(effective(props.get('disable_ht')) in (1,state['prior_effective']),
             'Override changed outside this tool; preserve receipt')
        target=state['prior_effective']
    state['events'].append(dict(action=action,target=target,at_monotonic_s=clock(),phase='SET_ATTEMPT'))
    save(path,state)  # Retain restoration information even if Set/reassociation fails.
    try:
        bus.set_ht(np,target)
        need(effective(bus.properties(np).get('disable_ht'))==target,'Supplicant rejected/lost disable_ht override')
        if hasattr(bus,'watch_association'):bus.watch_association(ip)
        bus.reassociate(ip)  # One explicit reassociation, no retry/network recreation.
        deadline=clock()+20;left_completed=False
        while True:
            need(clock()<deadline,'Association20s expired; no retry')
            current_network=bus.get(ip,IFACE,'CurrentNetwork')
            need(current_network in (np,'/'),'NetworkManager replaced current network; stop, no fallback')
            for observed in getattr(bus,'association_states',lambda:[])():
                if observed!='completed':left_completed=True
            current=bus.get(ip,IFACE,'State')
            if current!='completed':left_completed=True
            elif left_completed and current_network==np:break
            sleep(.2)
        need(effective(bus.properties(np).get('disable_ht'))==target,'Override lost during association')
        state['status']='APPLIED_PENDING_LINK_VERIFICATION' if action=='apply' else 'RESTORED'
        state['events'][-1].update(phase='COMPLETE',association_transition_observed=True)
    except BaseException as exc:
        state['status']='INCOMPLETE';state['events'][-1].update(phase='FAILED',error=type(exc).__name__+': '+str(exc))
        raise
    finally:save(path,state)
    return state


def verify_link(path,bus):
    """Require kernel-reported non-HT, not an inferred low or legacy TX rate."""
    state=json.loads(Path(path).read_text())
    need(state['status']=='APPLIED_PENDING_LINK_VERIFICATION','No successful applied association')
    ip,np,props=identity(bus,state['interface'])
    need((bus.owner,ip,np)==(state['owner'],state['interface_path'],state['network_path']),
         'Supplicant/network object changed after apply')
    need(effective(props.get('disable_ht'))==1,'No live disable_ht override')
    poll=bus.call(bus.owner,ip,IFACE,'SignalPoll')[0]
    need(poll.get('frequency')==2437,'Need original channel6/2437MHz')
    need(poll.get('width')=='20 MHz (no HT)',
         'Kernel did not report non-HT association: '+str(poll.get('width')))
    return dict(status='KERNEL_NON_HT_VERIFIED',interface=state['interface'],owner=bus.owner,
                network_path=np,disable_ht=1,signal_poll=poll)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action',choices=['apply','restore','verify']);ap.add_argument('--receipt',required=True,type=Path)
    ap.add_argument('--authorized-vm-off',action='store_true',help='Parent operator procedure already obtained explicit VM-OFF authorization')
    ap.add_argument('--interface',default='wlo1');args=ap.parse_args()
    need(os.geteuid()==0,'Run host-only helper with sudo and /usr/bin/python3')
    if args.action=='verify':
        print(json.dumps(verify_link(args.receipt,Bus()),indent=2));return
    if not args.authorized_vm_off:
        need(input('VM rời; Voice/console đã đóng. Enter cho phép đổi HT tạm +reassociate Wi-Fi, không START: ')== '',
             'No explicit authorization')
    state=change(args.action,args.receipt,Bus(),args.interface)
    print(state['status'],'—',args.receipt)
    if args.action=='apply':print('Override accepted; kernel link effect and timing remain UNVERIFIED. No motor admission.')


if __name__=='__main__':main()
