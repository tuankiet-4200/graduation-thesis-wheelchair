"""Reject isolation regressions, not just an updated profile count."""
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET
from check_isolation import validate_profiles

BASE=(Path(__file__).resolve().parents[2]/'firmware/stm32_controller/.cproject').read_bytes()

class IsolationTests(unittest.TestCase):
    def test_current_approved_27(self):self.assertEqual(validate_profiles(BASE,BASE),(27,8))
    def reject(self,change):
        root=ET.fromstring(BASE);change(root)
        with self.assertRaises(AssertionError):validate_profiles(ET.tostring(root),BASE)
    def test_new_or_removed_or_duplicate_profile(self):
        self.reject(lambda r:r.find('./storageModule').remove(r.find('./storageModule/cconfiguration')))
        self.reject(lambda r:r.find('./storageModule').append(r.find('./storageModule/cconfiguration')))
    def test_unauthorized_profile_change(self):
        self.reject(lambda r:r.find('./storageModule/cconfiguration/storageModule').set('name','Surprise'))
    def test_speedcontrol_in_debug_even_if_baseline_also_bad(self):
        root=ET.fromstring(BASE);c=root.find('./storageModule/cconfiguration')
        ET.SubElement(c.find('.//sourceEntries'),'entry',{'name':'SpeedControl'})
        bad=ET.tostring(root)
        with self.assertRaises(AssertionError):validate_profiles(bad,bad)
    def test_removing_approved_pi_source_even_if_baseline_also_bad(self):
        root=ET.fromstring(BASE)
        for c in root.findall('./storageModule/cconfiguration'):
            if c.find('storageModule').get('name')=='ICR_Motion_Powered':
                entries=c.find('.//sourceEntries');entries.remove(next(e for e in entries if e.get('name')=='SpeedControl'))
        bad=ET.tostring(root)
        with self.assertRaises(AssertionError):validate_profiles(bad,bad)

if __name__=='__main__':unittest.main()
