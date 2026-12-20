"""Observed host setup formats; no network/device/ASR execution."""
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from voice_control.network_preflight import inspect


class NetworkTests(unittest.TestCase):
    def receipt(self, profile='disable', runtime='Power save: off', ssid='wheelchair-b-lite',
                broken=False, mutate=False):
        self.calls=[]
        def run(a, **kw):
            self.calls.append(a)
            if broken:raise FileNotFoundError('iw')
            if a[0]=='ip':out=json.dumps([{'dev':'wlo9'}])
            elif 'GENERAL.CONNECTION' in a:out='profile with spaces'
            elif '802-11-wireless.ssid' in a:out=ssid
            elif a[-1]=='link':out='Connected\n\tSSID: '+ssid
            elif '802-11-wireless.powersave' in a:out=profile
            else:out=runtime
            return SimpleNamespace(returncode=0,stdout=out+'\n',stderr='')
        with patch('socket.socket',side_effect=AssertionError('No socket')):
            r=inspect(run)
        self.assertFalse(any(x in a for a in self.calls for x in ['modify','up','set','sudo']))
        return r

    def test_actual_disable_and_numeric_formats_pass_on_actual_route_interface(self):
        for value in ['disable','2','2 (disable)']:
            r=self.receipt(profile=value)
            self.assertEqual(r['status'],'PASS');self.assertEqual(r['interface'],'wlo9')
            self.assertIn(['iw','dev','wlo9','get','power_save'],self.calls)

    def test_runtime_on_never_admits_even_with_disabled_profile(self):
        r=self.receipt(runtime='Power save: on')
        self.assertEqual(r['status'],'BLOCKED');self.assertIn('must be off',r['error'])
        self.assertIn('Power save: on',r['commands'][-1]['stdout'])

    def test_default_enabled_or_contradictory_profile_does_not_pass(self):
        for value in ['default','enable','3','2 (enable)','']:
            self.assertEqual(self.receipt(profile=value)['status'],'BLOCKED')

    def test_observed_home_connection_cannot_stand_in_for_SoftAP(self):
        r=self.receipt(ssid='FPT Telecom',profile='default',runtime='Power save: on')
        self.assertEqual(r['status'],'BLOCKED');self.assertIn('Connect wheelchair-b-lite',r['error'])

    def test_unavailable_inspection_fails_closed(self):
        self.assertEqual(self.receipt(broken=True)['status'],'BLOCKED')


if __name__=='__main__':unittest.main(verbosity=2)
