"""Characterize proposed classifier on retained logs; not a runtime recovery patch."""
import copy
import importlib.util
from pathlib import Path
import unittest
O=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('normal_review',O/'review.py');r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)


class Tests(unittest.TestCase):
    def test_real_intentional_rejection_has_no_START(self):
        e=next(e for e in r.events('voice_normal_W4g3kf') if e['event']=='TRANSPORT_END' and e['state']=='REJECTED')
        self.assertTrue(r.no_START_mode_rejection(e));self.assertEqual([x['type'] for x in e['request_trace']],['ARM'])
    def test_real_active_silence_never_matches_mode_rejection(self):
        e=next(e for e in r.events('voice_normal_OaBNA3') if e['event']=='TRANSPORT_END' and e['state']=='UNCERTAIN')
        self.assertFalse(r.no_START_mode_rejection(e))
    def test_START_or_ambiguous_token_authority_not_a_safe_mode_mismatch(self):
        e=next(e for e in r.events('voice_normal_W4g3kf') if e['event']=='TRANSPORT_END' and e['state']=='REJECTED')
        mutations=[lambda v:v['request_trace'].append({'type':'START','request':2}),lambda v:v['last_response'].update(token='old-token'),lambda v:v['last_response'].update(active=2),lambda v:v.update(state='UNCERTAIN'),lambda v:v['last_response'].update(reason='STALE_TOKEN'),lambda v:v['last_response'].update(mode='VOICE'),lambda v:v['last_response'].update(request=2)]
        for mutate in mutations:
            v=copy.deepcopy(e);mutate(v)
            with self.subTest(v=v['last_response']):self.assertFalse(r.no_START_mode_rejection(v))


if __name__=='__main__':unittest.main(verbosity=2)
